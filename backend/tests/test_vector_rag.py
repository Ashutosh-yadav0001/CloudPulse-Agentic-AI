import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.embedding_service import EmbeddingService
from app.agents.retrieval import KnowledgeRetrievalAgent

def test_cosine_similarity_computation():
    # 1. Identical vectors
    v1 = [1.0, 2.0, 3.0]
    v2 = [1.0, 2.0, 3.0]
    sim = EmbeddingService.cosine_similarity(v1, v2)
    assert abs(sim - 1.0) < 1e-5, f"Expected 1.0, got {sim}"

    # 2. Orthogonal vectors
    v_ortho_1 = [1.0, 0.0, 0.0]
    v_ortho_2 = [0.0, 1.0, 0.0]
    sim_ortho = EmbeddingService.cosine_similarity(v_ortho_1, v_ortho_2)
    assert abs(sim_ortho - 0.0) < 1e-5, f"Expected 0.0, got {sim_ortho}"

    # 3. Empty / mismatch vectors
    assert EmbeddingService.cosine_similarity([], [1.0]) == 0.0
    assert EmbeddingService.cosine_similarity([1.0], [1.0, 2.0]) == 0.0
    print("[PASS] test_cosine_similarity_computation passed")

def test_lexical_fallback_when_no_api_key():
    results = KnowledgeRetrievalAgent.search(
        query="How do I request a ChatGPT Enterprise license?",
        product="ChatGPT Enterprise",
        top_k=3
    )
    assert len(results) > 0
    top_article = results[0]["article"]
    assert "KB-CHATGPT-ACCESS-001" in top_article["article_id"]
    assert results[0]["score"] > 0
    print("[PASS] test_lexical_fallback_when_no_api_key passed")

def test_hybrid_vector_retrieval_simulation():
    dim = 1536
    mock_doc_vec = [0.01] * dim
    mock_query_vec = [0.01] * dim

    art_id = "KB-CHATGPT-ACCESS-001"
    EmbeddingService.set_article_vector(art_id, mock_doc_vec)

    original_get_embedding = EmbeddingService.get_embedding
    EmbeddingService.get_embedding = classmethod(lambda cls, text, api_key=None: mock_query_vec)

    try:
        results = KnowledgeRetrievalAgent.search(
            query="procuring an enterprise AI seat for development",
            product="ChatGPT Enterprise",
            top_k=3
        )
        assert len(results) > 0
        top_result = results[0]
        assert top_result["article"]["article_id"] == art_id
        assert top_result.get("retrieval_mode") in ["hybrid_vector", "hybrid_pgvector"]
        assert top_result["confidence"] >= 0.80
        print(f"[PASS] test_hybrid_vector_retrieval_simulation passed (retrieval_mode: {top_result.get('retrieval_mode')})")
    finally:
        EmbeddingService.get_embedding = original_get_embedding

def test_paraphrase_retrieval():
    results = KnowledgeRetrievalAgent.search(
        query="ECONNREFUSED proxy failure when using codex terminal command",
        product="Codex",
        top_k=2
    )
    assert len(results) > 0
    ids = [r["article"]["article_id"] for r in results]
    assert any("004" in aid for aid in ids)
    print("[PASS] test_paraphrase_retrieval passed")

if __name__ == "__main__":
    test_cosine_similarity_computation()
    test_lexical_fallback_when_no_api_key()
    test_hybrid_vector_retrieval_simulation()
    test_paraphrase_retrieval()
    print("All text-embedding-3-small vector RAG tests passed successfully!")
