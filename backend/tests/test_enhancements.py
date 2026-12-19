import asyncio
import unittest
from unittest.mock import patch, AsyncMock
import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.cache.redis_client import cache_manager
from app.agents.provider_manager import ProviderManager
from app.agents.supervisor import SupervisorAgent
from app.models.case import SupportCase, CaseStatusEnum, ProductEnum, CategoryEnum
from app.main import trigger_handoff, HandoffRequest


class TestEnhancements(unittest.IsolatedAsyncioTestCase):

    def test_faq_cache_helpers(self):
        """Test set_faq_response and get_faq_response with case-insensitivity and trim."""
        query = "How do I request a ChatGPT Enterprise license?"
        answer = "Submit an access request via the CloudPulse IT Service Desk portal."

        cache_manager.set_faq_response(query, answer, ttl=300)

        # Exact match
        self.assertEqual(cache_manager.get_faq_response(query), answer)
        # Case variation + whitespace
        self.assertEqual(cache_manager.get_faq_response("  HOW DO I REQUEST A CHATGPT ENTERPRISE LICENSE?  "), answer)
        # Non-cached query returns None
        self.assertIsNone(cache_manager.get_faq_response("completely unknown query 12345"))

    async def test_supervisor_faq_cache_hit(self):
        """Test that SupervisorAgent returns cached response directly on FAQ cache hit."""
        query = "What is the token limit for Codex in CloudPulse?"
        answer = "Codex context limit is governed by the enterprise license quota."

        cache_manager.set_faq_response(query, answer, ttl=300)

        response = await SupervisorAgent.process_turn(
            message=query,
            case_id="TEST-CASE-FAQ-1",
            user_id="EMP-TEST",
            user_email="test@enterprise.com",
            has_chatgpt_seat=True
        )

        self.assertEqual(response.reply, answer)
        # Verify trace has FAQ cache hit step
        trace_actions = [step.action for step in response.trace_steps]
        self.assertTrue(any("FAQ Cache Hit" in action for action in trace_actions))

    def test_admin_settings_webhook_config(self):
        """Test that escalation_webhook_url is saved and retrieved in ProviderManager."""
        test_url = "https://teams.office.com/webhook/test-escalation"
        config = ProviderManager.reconfigure(
            provider_name="ollama",
            model="qwen2.5:1.5b",
            escalation_webhook_url=test_url
        )
        self.assertTrue(config.get("success"))
        self.assertEqual(config.get("escalation_webhook_url"), test_url)

        full_config = ProviderManager.get_full_config()
        self.assertEqual(full_config.get("escalation_webhook_url"), test_url)

    async def test_trigger_handoff_posts_webhook(self):
        """Test that trigger_handoff POSTs payload to escalation_webhook_url."""
        test_url = "https://example.com/api/escalate-webhook"
        ProviderManager._webhook_url = test_url

        mock_post = AsyncMock()
        with patch("httpx.AsyncClient.post", mock_post):
            req = HandoffRequest(resolver_name="Sarah Jenkins", message="Urgent Sev1 issue")
            res = await trigger_handoff("CASE-WEBHOOK-99", req)

            self.assertEqual(res["status"], "success")
            self.assertEqual(res["case"].status, CaseStatusEnum.HUMAN_HANDLING)

            # Assert webhook POST was invoked with correct payload
            mock_post.assert_called_once()
            call_args, call_kwargs = mock_post.call_args
            self.assertEqual(call_args[0], test_url)
            self.assertEqual(call_kwargs["json"]["case_id"], "CASE-WEBHOOK-99")
            self.assertEqual(call_kwargs["json"]["resolver"], "Sarah Jenkins")

    async def test_stream_chat_turn_events(self):
        """Test that stream_chat_turn yields SSE events properly."""
        from app.agents.langchain_agent import ModernLangChainAgentOrchestrator

        events = []
        async for chunk in ModernLangChainAgentOrchestrator.stream_chat_turn(
            message="How do I get access to ChatGPT Enterprise?",
            user_id="EMP-12345",
            user_email="arun.kumar@enterprise.com",
            has_chatgpt_seat=False
        ):
            events.append(chunk)

        # Ensure we received case_init, trace, and done events
        event_types = [line.split("\n")[0] for line in events if line.startswith("event:")]
        self.assertIn("event: case_init", event_types)
        self.assertIn("event: trace", event_types)
        self.assertIn("event: done", event_types)


if __name__ == "__main__":
    unittest.main()

