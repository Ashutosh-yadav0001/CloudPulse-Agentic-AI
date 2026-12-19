import os
import re
import json
import math
import hashlib
import logging
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)

GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
GEMINI_EMBEDDING_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_EMBEDDING_MODEL}:embedContent"

class EmbeddingService:
    """
    Enterprise Embedding Service using Google Gemini gemini-embedding-001 (768 dims).
    Provides dense neural vector representation, semantic caching, and cosine similarity.
    If no GEMINI_API_KEY is configured, gracefully returns None to allow pure lexical search.
    """
    _cache: Dict[str, List[float]] = {}
    _article_vectors: Dict[str, List[float]] = {}

    @classmethod
    def get_api_key(cls, explicit_key: Optional[str] = None) -> str:
        if explicit_key:
            return explicit_key.strip()
        try:
            from app.agents.provider_manager import ProviderManager
            if ProviderManager._provider_name == 'gemini' and ProviderManager._api_key:
                return ProviderManager._api_key
        except Exception:
            pass
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            key = os.getenv("GEMINI_API_KEY_FALLBACK", "").strip()
        return key

    @classmethod
    def get_embedding(cls, text: str, api_key: Optional[str] = None) -> Optional[List[float]]:
        """
        Generate real dense embedding vector using Google Gemini gemini-embedding-001 (768 dims).
        Returns 768-dimensional float vector, or None if no API key / error.
        """
        if not text or not text.strip():
            return None

        # Clean text
        clean_text = " ".join(text.strip().split())[:8000]
        cache_key = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()

        if cache_key in cls._cache:
            return cls._cache[cache_key]

        key = cls.get_api_key(api_key)
        if not key:
            logger.debug("[EmbeddingService] No GEMINI_API_KEY configured; skipping vector generation.")
            return None

        try:
            url = f"{GEMINI_EMBEDDING_URL}?key={key}"
            headers = {"Content-Type": "application/json"}
            payload = {
                "model": f"models/{GEMINI_EMBEDDING_MODEL}",
                "content": {
                    "parts": [{"text": clean_text}]
                },
                "outputDimensionality": 768
            }
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    values = data.get("embedding", {}).get("values", [])
                    if values and len(values) == 768:
                        cls._cache[cache_key] = values
                        return values
                    else:
                        logger.warning(f"[EmbeddingService] Unexpected Gemini embedding format: {data}")
                        return None
                else:
                    logger.warning(f"[EmbeddingService] Gemini embedding API returned {resp.status_code}: {resp.text}")
                    return None
        except Exception as e:
            logger.warning(f"[EmbeddingService] Failed to compute Gemini embedding: {e}")
            return None

    @classmethod
    def cosine_similarity(cls, vec_a: List[float], vec_b: List[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0

        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    @classmethod
    def precompute_article_embeddings(cls, articles: List[Dict[str, Any]], api_key: Optional[str] = None):
        """
        Precompute embeddings for approved knowledge articles using Gemini gemini-embedding-001.
        Checks in-memory cache first to avoid redundant database round-trips.
        """
        if cls._article_vectors:
            missing = [a for a in articles if a.get("article_id") and a.get("article_id") not in cls._article_vectors]
            if not missing:
                return  # All vectors cached in-memory!

        key = cls.get_api_key(api_key)

        # 1. Fast batch hydration from Neon PostgreSQL pgvector (single round-trip)
        try:
            from app.postgres_manager import PostgresDatabaseManager
            if PostgresDatabaseManager.get_engine():
                all_embs = PostgresDatabaseManager.get_all_article_embeddings()
                for art_id, vec in all_embs.items():
                    if art_id not in cls._article_vectors:
                        cls._article_vectors[art_id] = vec
        except Exception as e:
            logger.debug(f"[EmbeddingService] Note checking PostgreSQL for vectors: {e}")

        if not key:
            return

        # 2. Compute missing vectors via Gemini API and persist to PostgreSQL in batch
        newly_computed: Dict[str, List[float]] = {}
        for a in articles:
            art_id = a.get("article_id")
            if not art_id or art_id in cls._article_vectors:
                continue

            symptoms_str = " ".join(a.get("symptoms", [])) if isinstance(a.get("symptoms"), list) else str(a.get("symptoms", ""))
            tags_str = " ".join(a.get("tags", [])) if isinstance(a.get("tags"), list) else str(a.get("tags", ""))
            doc_text = f"{a.get('title', '')}. Product: {a.get('product', '')}. Symptoms: {symptoms_str}. Tags: {tags_str}. Procedure: {a.get('procedure', '')}"

            vec = cls.get_embedding(doc_text, api_key=key)
            if vec:
                cls._article_vectors[art_id] = vec
                newly_computed[art_id] = vec
                logger.info(f"[EmbeddingService] Pre-embedded {art_id} with Gemini text-embedding-004 (768 dims)")

        if newly_computed:
            try:
                from app.postgres_manager import PostgresDatabaseManager
                if PostgresDatabaseManager.get_engine():
                    PostgresDatabaseManager.update_article_embeddings_batch(newly_computed)
                    logger.info(f"[EmbeddingService] Persisted {len(newly_computed)} vectors to Neon PostgreSQL pgvector in batch")
            except Exception as ex:
                logger.warning(f"[EmbeddingService] Could not persist vectors to PostgreSQL: {ex}")

    @classmethod
    def get_article_vector(cls, article_id: str) -> Optional[List[float]]:
        return cls._article_vectors.get(article_id)

    @classmethod
    def set_article_vector(cls, article_id: str, vector: List[float], persist_db: bool = True):
        cls._article_vectors[article_id] = vector
        if persist_db:
            try:
                from app.postgres_manager import PostgresDatabaseManager
                if PostgresDatabaseManager.get_engine():
                    PostgresDatabaseManager.update_article_embedding(article_id, vector)
            except Exception:
                pass
