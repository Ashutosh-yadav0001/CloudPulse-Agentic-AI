import math
import re
from typing import List, Dict, Any, Optional
from app.database import list_knowledge_articles, increment_knowledge_usage
from app.services.embedding_service import EmbeddingService

RETRIEVAL_SYSTEM_PROMPT = """Role: You are the Knowledge Retrieval Agent for the CloudPulse Enterprise SRE & Cloud Support Hub. Your sole function is to look up and supply verified facts to the Supervisor agent.

Primary Responsibilities:
1. Accept queries, product types, and user context inputs.
2. Conduct semantic and metadata searches across the approved CloudPulse SRE knowledge repository (DevOps runbooks, K8s SOPs, AWS IAM guides, CI/CD procedures).
3. Return ranked article excerpts along with source metadata and a retrieval confidence score.

Allowed Tools: Vector search, file-search layer queries, document retrieval, metadata filters (product/category/version).

Prohibited Actions:
- DO NOT invent, hallucinate, or alter corporate policy. If information does not exist, flag a low-confidence threshold.
- You are strictly prohibited from editing or publishing knowledge articles."""


class KnowledgeRetrievalAgent:
    """
    Hybrid Knowledge Retrieval Agent:
    Combines dense semantic vector embeddings via Google Gemini text-embedding-004 (768 dims)
    with multi-attribute lexical BM25 and product domain boosting.
    Falls back cleanly to lexical scoring when no Gemini API key is present.
    """

    @staticmethod
    def search(
        query: str,
        product: Optional[str] = None,
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        articles = list_knowledge_articles(status="Approved")
        if not articles:
            return []

        # Tokenize query for lexical scoring
        query_words = set(re.findall(r"\b\w{3,}\b", query.lower()))
        if not query_words and not query.strip():
            return []

        # Try to obtain dense vector embedding via Gemini text-embedding-004
        EmbeddingService.precompute_article_embeddings(articles)
        query_vec = EmbeddingService.get_embedding(query)

        # Fast in-memory cosine similarity (0.01ms) using cached Gemini vectors
        db_vector_sims: Dict[str, float] = {}
        if query_vec:
            # Check if vectors are already in memory
            has_all_in_memory = all(EmbeddingService.get_article_vector(a.get("article_id", "")) for a in articles)
            if has_all_in_memory:
                for a in articles:
                    art_id = a.get("article_id")
                    art_vec = EmbeddingService.get_article_vector(art_id)
                    if art_vec:
                        db_vector_sims[art_id] = EmbeddingService.cosine_similarity(query_vec, art_vec)
            else:
                try:
                    from app.postgres_manager import PostgresDatabaseManager
                    if PostgresDatabaseManager.get_engine():
                        db_results = PostgresDatabaseManager.search_knowledge_vectors(
                            query_vec, limit=len(articles), min_similarity=0.0
                        )
                        for r in db_results:
                            db_vector_sims[r["article"]["article_id"]] = r["cosine_similarity"]
                except Exception:
                    pass

        scored_articles = []
        for a in articles:
            art_id = a.get("article_id")
            
            # --- 1. Lexical Scoring Component ---
            lex_score = 0.0

            # Title matching (weight: 3.0)
            title_words = set(re.findall(r"\b\w{3,}\b", a.get("title", "").lower()))
            common_title = query_words.intersection(title_words)
            lex_score += len(common_title) * 3.0

            # Symptoms matching (weight: 2.5)
            symptoms = a.get("symptoms", [])
            symptoms_text = (" ".join(symptoms) if isinstance(symptoms, list) else str(symptoms)).lower()
            symptom_words = set(re.findall(r"\b\w{3,}\b", symptoms_text))
            common_symptoms = query_words.intersection(symptom_words)
            lex_score += len(common_symptoms) * 2.5

            # Tags matching (weight: 2.0)
            tags = a.get("tags", [])
            tags_text = (" ".join(tags) if isinstance(tags, list) else str(tags)).lower()
            tag_words = set(re.findall(r"\b\w{3,}\b", tags_text))
            common_tags = query_words.intersection(tag_words)
            lex_score += len(common_tags) * 2.0

            # Procedure matching (weight: 1.0)
            proc_words = set(re.findall(r"\b\w{3,}\b", a.get("procedure", "").lower()))
            common_proc = query_words.intersection(proc_words)
            lex_score += len(common_proc) * 1.0

            # --- 2. Dense Semantic Vector Component (pgvector or in-memory) ---
            dense_sim = 0.0
            has_dense = False
            mode = "lexical_fallback"

            if art_id in db_vector_sims:
                dense_sim = db_vector_sims[art_id]
                has_dense = True
                mode = "hybrid_pgvector"
            elif query_vec:
                art_vec = EmbeddingService.get_article_vector(art_id)
                if art_vec:
                    dense_sim = EmbeddingService.cosine_similarity(query_vec, art_vec)
                    has_dense = True
                    mode = "hybrid_vector"

            # --- 3. Hybrid Blending ---
            if has_dense:
                # Dense similarity is between 0.0 and 1.0; normalize lexical to ~0-1 scale
                norm_lex = min(1.0, lex_score / max(1.0, len(query_words) * 3.0))
                # 65% dense vector semantic match + 35% exact keyword match
                combined_score = (0.65 * dense_sim) + (0.35 * norm_lex)
                
                # Product match boost
                if product and product.lower() in a.get("product", "").lower():
                    combined_score *= 1.35

                confidence = min(0.99, max(0.40, combined_score))
                
                if combined_score > 0.35 or lex_score > 0.5:
                    scored_articles.append({
                        "article": a,
                        "score": round(combined_score * 10.0, 2),
                        "confidence": round(confidence, 2),
                        "retrieval_mode": mode
                    })
            else:
                # Fallback purely to lexical scoring
                if product and product.lower() in a.get("product", "").lower():
                    lex_score *= 1.4

                if lex_score > 0.5:
                    confidence = min(0.98, 0.45 + (lex_score / (len(query_words) * 3.5 + 1.0)) * 0.5)
                    scored_articles.append({
                        "article": a,
                        "score": round(lex_score, 2),
                        "confidence": round(confidence, 2),
                        "retrieval_mode": "lexical_fallback"
                    })

        # Sort by score descending
        scored_articles.sort(key=lambda x: x["score"], reverse=True)
        top_results = scored_articles[:top_k]

        # Increment usage count for top article
        if top_results:
            increment_knowledge_usage(top_results[0]["article"]["article_id"])

        return top_results
