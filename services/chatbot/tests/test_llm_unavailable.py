"""
BUG-017 / BUG-032: when the model cannot answer in time (a 429 or a slow reply from the
shared Vertex quota), she gets a short message in her language and the turn is not
counted against her daily questions.
"""

import unittest
from unittest import mock

import app.chains.chat_pipeline_mcp as pipeline
from tests.test_expert_request import PipelineTestCase


class _QuotaExhausted(Exception):
    pass


class LlmUnavailable(PipelineTestCase):
    def setUp(self) -> None:
        super().setUp()

        class FailingLLM:
            def invoke(self, prompt):
                raise _QuotaExhausted("429 Resource exhausted")

        p = mock.patch.object(pipeline, "get_llm", lambda model=None: FailingLLM())
        p.start()
        self.patches.append(p)

    def test_english(self):
        r = self.chat("How much water should I drink in pregnancy?")
        self.assertEqual(r.answer, pipeline.LLM_UNAVAILABLE["en"])
        self.assertTrue(r.quota_refund)

    def test_hinglish_gets_hindi(self):
        r = self.chat("pregnancy mein kitna paani peena chahiye?")
        self.assertEqual(r.answer, pipeline.LLM_UNAVAILABLE["hi"])
        self.assertTrue(r.quota_refund)

    def test_safety_banner_still_shows(self):
        r = self.chat("I am bleeding heavily, what should I do?")
        self.assertIn("108", r.answer)
        self.assertIn(pipeline.LLM_UNAVAILABLE["en"], r.answer)


class SlowLlm(PipelineTestCase):
    """BUG-032: a model that hangs ends the turn in time with the busy message."""

    def setUp(self) -> None:
        super().setUp()
        import time as _time

        class SlowLLM:
            def invoke(self, prompt):
                _time.sleep(1.5)
                return mock.Mock(content="too late")

        for p in (
            mock.patch.object(pipeline, "get_llm", lambda model=None: SlowLLM()),
            mock.patch.object(pipeline.settings, "chat_turn_budget_s", 0.3),
            mock.patch.object(pipeline, "_MIN_ANSWER_WINDOW_S", 0.3),
        ):
            p.start()
            self.patches.append(p)

    def test_busy_message_and_refund(self):
        r = self.chat("How much water should I drink in pregnancy?")
        self.assertEqual(r.answer, pipeline.LLM_UNAVAILABLE["en"])
        self.assertTrue(r.quota_refund)

    def test_message_matches_client_wording(self):
        self.assertIn("extreme traffic", pipeline.LLM_UNAVAILABLE["en"])
        self.assertIn("few minutes", pipeline.LLM_UNAVAILABLE["en"])


class SlowTranslation(unittest.TestCase):
    def test_translation_is_skipped_when_time_is_short(self):
        # Almost no time left: the translation window is below 1 s, so it never runs.
        with mock.patch.object(pipeline.settings, "chat_turn_budget_s", 10.0):
            import time as _time

            left = pipeline._turn_time_left(_time.time())
            window = min(
                pipeline.settings.translation_timeout_s,
                left - pipeline._MAIN_ANSWER_RESERVE_S,
            )
            self.assertLess(window, 1)


class ChatRoleLimits(unittest.TestCase):
    def test_chat_roles_get_timeout_and_few_retries(self):
        import langchain_google_vertexai as lgv
        from app.llm import factory

        captured = {}

        def fake(**kwargs):
            captured.update(kwargs)
            return object()

        with mock.patch.object(lgv, "ChatVertexAI", fake):
            factory._build_vertex("gemini-2.5-flash", 0.2, "main")
            self.assertEqual(captured["timeout"], factory.settings.llm_request_timeout_s)
            self.assertEqual(captured["max_retries"], factory.settings.llm_max_retries)
            captured.clear()
            factory._build_vertex("gemini-2.5-flash", 0.2, "analyzer")
            self.assertNotIn("timeout", captured)
            self.assertEqual(captured["max_retries"], 2)


class LlmAnswers(PipelineTestCase):
    def test_a_real_answer_is_counted(self):
        self.replies = ["Drink about 8 to 10 glasses of water a day."]
        r = self.chat("How much water should I drink in pregnancy?")
        self.assertFalse(r.quota_refund)


if __name__ == "__main__":
    unittest.main()
