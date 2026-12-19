import os
import logging
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)

JINA_RERANK_URL = "https://api.jina.ai/v1/rerank"
DEFAULT_MODEL = "jina-reranker-v2-base-multilingual"


class JinaRerankerService:
    """
    Enterprise Neural Cross-Encoder Reranker using Jina AI Reranker API.
    Re-scores and re-ranks retrieved candidate articles to distinguish True Data from Noisy Data.
    Falls back gracefully to pre-computed hybrid ranking if JINA_API_KEY is not configured or offline.
    """

    @classmethod
    def get_api_key(cls, explicit_key: Optional[str] = None) -> str:
        if explicit_key and explicit_key.strip():
            return explicit_key.strip()
        return os.getenv("JINA_API_KEY", "").strip()

    @classmethod
    def get_model(cls) -> str:
        return os.getenv("JINA_RERANKER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    @classmethod
    async def arerank(
        cls,
        query: str,
        candidates: List[Dict[str, Any]],
        top_n: int = 3,
        api_key: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Asynchronously rerank candidate articles using Jina AI Cross-Encoder API.
        """
        if not candidates:
            return []

        key = cls.get_api_key(api_key)
        if not key:
            logger.debug("[JinaReranker] JINA_API_KEY not configured. Using hybrid scoring fallback.")
            for c in candidates:
                c["rerank_mode"] = "hybrid_fallback"
            return candidates[:top_n]

        # Extract text representations for the cross-encoder
        doc_texts = []
        for c in candidates:
            article = c.get("article", c)
            title = article.get("title", "")
            product = article.get("product", "")
            symptoms = article.get("symptoms", [])
            symptoms_str = " ".join(symptoms) if isinstance(symptoms, list) else str(symptoms)
            procedure = article.get("procedure", "")[:1000]
            doc_texts.append(f"Title: {title} | Product: {product} | Symptoms: {symptoms_str} | Procedure: {procedure}")

        try:
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": cls.get_model(),
                "query": query,
                "documents": doc_texts,
                "top_n": min(top_n, len(candidates))
            }

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(JINA_RERANK_URL, headers=headers, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    reranked: List[Dict[str, Any]] = []
                    for r in results:
                        idx = r.get("index", 0)
                        score = r.get("relevance_score", 0.0)
                        if 0 <= idx < len(candidates):
                            item = dict(candidates[idx])
                            item["jina_relevance_score"] = round(score, 4)
                            item["rerank_mode"] = "jina_neural"
                            item["confidence"] = round(max(item.get("confidence", 0.0), score), 2)
                            reranked.append(item)
                    logger.info(f"[JinaReranker] Successfully reranked {len(reranked)} articles via Jina AI API")
                    return reranked
                else:
                    logger.warning(f"[JinaReranker] API error {resp.status_code}: {resp.text}. Falling back.")
        except Exception as e:
            logger.warning(f"[JinaReranker] Request failed ({e}). Falling back to hybrid scores.")

        # Fallback
        for c in candidates:
            c["rerank_mode"] = "hybrid_fallback"
        return candidates[:top_n]

    @classmethod
    def rerank(
        cls,
        query: str,
        candidates: List[Dict[str, Any]],
        top_n: int = 3,
        api_key: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Synchronous rerank wrapper for standard synchronous pipelines.
        """
        if not candidates:
            return []

        key = cls.get_api_key(api_key)
        if not key:
            for c in candidates:
                c["rerank_mode"] = "hybrid_fallback"
            return candidates[:top_n]

        doc_texts = []
        for c in candidates:
            article = c.get("article", c)
            title = article.get("title", "")
            product = article.get("product", "")
            symptoms = article.get("symptoms", [])
            symptoms_str = " ".join(symptoms) if isinstance(symptoms, list) else str(symptoms)
            procedure = article.get("procedure", "")[:1000]
            doc_texts.append(f"Title: {title} | Product: {product} | Symptoms: {symptoms_str} | Procedure: {procedure}")

        try:
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": cls.get_model(),
                "query": query,
                "documents": doc_texts,
                "top_n": min(top_n, len(candidates))
            }
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(JINA_RERANK_URL, headers=headers, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    reranked = []
                    for r in results:
                        idx = r.get("index", 0)
                        score = r.get("relevance_score", 0.0)
                        if 0 <= idx < len(candidates):
                            item = dict(candidates[idx])
                            item["jina_relevance_score"] = round(score, 4)
                            item["rerank_mode"] = "jina_neural"
                            item["confidence"] = round(max(item.get("confidence", 0.0), score), 2)
                            reranked.append(item)
                    return reranked
        except Exception as e:
            logger.warning(f"[JinaReranker] Sync request error: {e}")

        for c in candidates:
            c["rerank_mode"] = "hybrid_fallback"
        return candidates[:top_n]
