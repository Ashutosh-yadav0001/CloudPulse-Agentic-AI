import os
import unittest
import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.agents.rag_graph import rag_pipeline, planner_node, should_retrieve
from app.services.reranker_service import JinaRerankerService


class TestEnterpriseRAGGraph(unittest.TestCase):
    """
    Comprehensive test suite verifying:
    1. LangGraph Planner Node intent classification
    2. Jina AI Reranker service & graceful fallback
    3. MemorySaver thread persistence
    4. Synchronous /query API endpoint
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_planner_conversational_routing(self):
        """Conversational query must be routed to responder without retrieval."""
        state = {"question": "Hello Emma!", "thought_process": []}
        out = asyncio.run(planner_node(state))
        self.assertEqual(out["classification"], "conversational")
        self.assertEqual(should_retrieve(out), "responder")
        self.assertEqual(out["sources"], [])
        print("[PASS] test_01_planner_conversational_routing passed")

    def test_02_planner_technical_routing(self):
        """Technical support query must be routed to retriever."""
        state = {"question": "How do I request ChatGPT Enterprise access?", "thought_process": []}
        out = asyncio.run(planner_node(state))
        self.assertEqual(out["classification"], "technical")
        self.assertEqual(should_retrieve(out), "retriever")
        print("[PASS] test_02_planner_technical_routing passed")

    def test_03_jina_reranker_fallback(self):
        """Reranker must gracefully fallback when JINA_API_KEY is not set."""
        docs = [
            {"article": {"article_id": "KB-1", "title": "Access Doc"}, "score": 8.5},
            {"article": {"article_id": "KB-2", "title": "Other Doc"}, "score": 6.2}
        ]
        res = asyncio.run(JinaRerankerService.arerank("how to access", docs, top_n=2))
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]["rerank_mode"], "hybrid_fallback")
        print("[PASS] test_03_jina_reranker_fallback passed")

    def test_04_langgraph_pipeline_execution_and_memory(self):
        """Execute multi-turn LangGraph pipeline and verify state tracking."""
        thread_id = "test-unit-thread-42"
        config = {"configurable": {"thread_id": thread_id}}

        # Turn 1: Conversational
        out1 = asyncio.run(rag_pipeline.ainvoke({"question": "Hi there!", "thought_process": []}, config=config))
        self.assertEqual(out1.get("status"), "success")
        self.assertTrue(len(out1.get("thought_process", [])) >= 2)

        # Turn 2: Technical
        out2 = asyncio.run(rag_pipeline.ainvoke(
            {"question": "How do I request ChatGPT Enterprise access?"},
            config=config
        ))
        self.assertEqual(out2.get("status"), "success")
        self.assertTrue(len(out2.get("sources", [])) > 0)
        self.assertIn("KB-CHATGPT-ACCESS-001", out2.get("sources", []))
        print(f"[PASS] test_04_langgraph_pipeline_execution_and_memory passed (sources: {out2.get('sources')})")

    def test_05_query_fastapi_endpoint(self):
        """Test synchronous /query endpoint returns required enterprise payload."""
        payload = {
            "q": "What is the policy for work document upload size?",
            "thread_id": "test-client-99"
        }
        resp = self.client.post("/query", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["question"], payload["q"])
        self.assertEqual(data["status"], "success")
        self.assertIn("answer", data)
        self.assertTrue(len(data["answer"]) > 20)
        self.assertTrue(len(data["thought_process"]) > 0)
        print(f"[PASS] test_05_query_fastapi_endpoint passed (thoughts: {len(data['thought_process'])}, sources: {data['sources']})")


if __name__ == "__main__":
    unittest.main()
