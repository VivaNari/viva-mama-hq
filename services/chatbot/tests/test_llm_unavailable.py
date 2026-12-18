"""
BUG-017: when the model cannot answer (a 429 from the shared Vertex quota), she gets a
short message in her language and the turn is not counted against her daily questions.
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


class LlmAnswers(PipelineTestCase):
    def test_a_real_answer_is_counted(self):
        self.replies = ["Drink about 8 to 10 glasses of water a day."]
        r = self.chat("How much water should I drink in pregnancy?")
        self.assertFalse(r.quota_refund)


if __name__ == "__main__":
    unittest.main()
