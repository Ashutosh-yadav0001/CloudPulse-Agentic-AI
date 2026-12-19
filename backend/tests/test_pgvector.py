import os
import sys
import unittest
from typing import List

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.postgres_manager import PostgresDatabaseManager
from app.services.embedding_service import EmbeddingService
from app.agents.retrieval import KnowledgeRetrievalAgent
from sqlalchemy import text


class TestNeonPgvector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        PostgresDatabaseManager.init_schema()
        cls.engine = PostgresDatabaseManager.get_engine()
        if cls.engine is None:
            raise unittest.SkipTest("PostgreSQL engine not configured or Neon database unreachable.")

    def test_01_pgvector_extension_active(self):
        """Verify pgvector extension exists and is active in Neon PostgreSQL."""
        with self.engine.connect() as conn:
            row = conn.execute(text("SELECT typname FROM pg_type WHERE typname = 'vector';")).first()
            self.assertIsNotNone(row, "Vector data type should exist in pg_type")
            self.assertEqual(row[0], "vector")
        print("[PASS] test_01_pgvector_extension_active passed")

    def test_02_embedding_column_exists(self):
        """Verify knowledge_articles table has embedding vector(1536) column."""
        with self.engine.connect() as conn:
            row = conn.execute(text("""
                SELECT column_name, udt_name 
                FROM information_schema.columns 
                WHERE table_name = 'knowledge_articles' AND column_name = 'embedding';
            """)).first()
            self.assertIsNotNone(row, "embedding column must exist on knowledge_articles")
            self.assertEqual(row[1], "vector")
        print("[PASS] test_02_embedding_column_exists passed")

    def test_03_persist_and_retrieve_vector(self):
        """Verify updating and retrieving 768-dim vector embedding from Neon PostgreSQL."""
        test_art_id = "KB-CHATGPT-ACCESS-001"
        # Create a unit test vector of 768 dimensions (Gemini text-embedding-004 standard)
        mock_vec: List[float] = [0.0] * 768
        mock_vec[0] = 0.85
        mock_vec[1] = 0.52
        mock_vec[767] = -0.15

        # Persist to database
        PostgresDatabaseManager.update_article_embedding(test_art_id, mock_vec)

        # Retrieve back
        retrieved = PostgresDatabaseManager.get_article_embedding(test_art_id)
        self.assertIsNotNone(retrieved, "Should retrieve stored embedding")
        self.assertEqual(len(retrieved), 768, "Embedding dimension should be 768")
        self.assertAlmostEqual(retrieved[0], 0.85, places=4)
        self.assertAlmostEqual(retrieved[1], 0.52, places=4)
        self.assertAlmostEqual(retrieved[767], -0.15, places=4)
        print("[PASS] test_03_persist_and_retrieve_vector passed")

    def test_04_native_sql_cosine_similarity_search(self):
        """Verify search_knowledge_vectors executes native <=> cosine distance query."""
        # Query vector aligned with mock_vec
        query_vec: List[float] = [0.0] * 768
        query_vec[0] = 0.85
        query_vec[1] = 0.52
        query_vec[767] = -0.15

        results = PostgresDatabaseManager.search_knowledge_vectors(query_vec, limit=3, min_similarity=0.5)
        self.assertTrue(len(results) > 0, "Native SQL vector search should return matches")
        top = results[0]
        self.assertEqual(top["article"]["article_id"], "KB-CHATGPT-ACCESS-001")
        self.assertGreaterEqual(top["cosine_similarity"], 0.99, "Identical vector cosine similarity should be ~1.0")
        print(f"[PASS] test_04_native_sql_cosine_similarity_search passed (similarity: {top['cosine_similarity']:.4f})")

    def test_05_retrieval_agent_hybrid_pgvector(self):
        """Verify KnowledgeRetrievalAgent executes in hybrid_pgvector mode."""
        # Inject mock query vector in EmbeddingService
        test_query = "how to request chatgpt access"
        mock_vec: List[float] = [0.0] * 768
        mock_vec[0] = 0.85
        mock_vec[1] = 0.52
        mock_vec[767] = -0.15

        # Monkeypatch get_embedding to return our mock vector for this test
        orig_get_emb = EmbeddingService.get_embedding
        try:
            EmbeddingService.get_embedding = classmethod(lambda cls, text, api_key=None: mock_vec)
            results = KnowledgeRetrievalAgent.search(test_query, product="ChatGPT Enterprise", top_k=2)
            self.assertTrue(len(results) > 0, "Knowledge search should return results")
            top_result = results[0]
            self.assertEqual(top_result["retrieval_mode"], "hybrid_pgvector", "Retrieval mode must be hybrid_pgvector")
            self.assertIn("article", top_result)
            self.assertGreaterEqual(top_result["confidence"], 0.70)
            print(f"[PASS] test_05_retrieval_agent_hybrid_pgvector passed (mode: {top_result['retrieval_mode']}, confidence: {top_result['confidence']})")
        finally:
            EmbeddingService.get_embedding = orig_get_emb

    @classmethod
    def tearDownClass(cls):
        """Clean up test vector so database remains pristine."""
        try:
            with PostgresDatabaseManager.get_engine().connect() as conn:
                conn.execute(text("UPDATE knowledge_articles SET embedding = NULL WHERE article_id = 'KB-CHATGPT-ACCESS-001';"))
                conn.commit()
        except Exception:
            pass


if __name__ == "__main__":
    unittest.main()
