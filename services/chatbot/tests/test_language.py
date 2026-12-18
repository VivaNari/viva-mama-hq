"""
BUG-009: a Hinglish answer came with an English banner and disclaimer, because the
fixed texts were chosen by script only. Hinglish now gets the Hindi texts.
"""

import unittest

from app.actions import replies
from app.escalation.policy import BANNER_TAILS, banner_language, format_escalation_banner
from app.language import template_language


class TemplateLanguage(unittest.TestCase):
    def test_hindi_in_either_script(self):
        self.assertEqual(template_language("पानी निकल रहा है"), "hi")
        self.assertEqual(template_language("mera pani nikal raha hai kya karu"), "hi")

    def test_english_stays_english(self):
        self.assertEqual(template_language("My water is leaking, what should I do?"), "en")
        self.assertEqual(template_language(""), "en")

    def test_only_her_words_count(self):
        # The pipeline's own English notes after her words do not decide.
        self.assertEqual(template_language("kya ye normal hai\n(Note: answer briefly)"), "hi")
        self.assertEqual(template_language("is this normal\n(the user said: haan)"), "en")


class HinglishGetsHindiTexts(unittest.TestCase):
    def test_emergency_banner(self):
        lang = banner_language("mera pani nikal raha hai, kya karu?")
        banner = format_escalation_banner("HIGH", ["water breaking"], lang=lang)
        self.assertIn(BANNER_TAILS["hi"], banner)
        self.assertNotIn(BANNER_TAILS["en"], banner)
        self.assertIn("108", banner)

    def test_english_question_keeps_english_banner(self):
        lang = banner_language("My water is leaking, what should I do?")
        banner = format_escalation_banner("HIGH", ["water breaking"], lang=lang)
        self.assertIn(BANNER_TAILS["en"], banner)

    def test_log_replies(self):
        self.assertEqual(replies._lang("aaj mera bp 120/80 hai"), "hi")
        self.assertEqual(replies._lang("my bp today is 120/80"), "en")


class FallbackInHerLanguage(unittest.TestCase):
    def test_fallback(self):
        from app.chains.chat_pipeline_mcp import (
            NO_CONTEXT_FALLBACK,
            NO_CONTEXT_FALLBACK_HI,
            no_context_fallback,
        )

        self.assertEqual(no_context_fallback("iske baare mein batao na"), NO_CONTEXT_FALLBACK_HI)
        self.assertEqual(no_context_fallback("tell me about this"), NO_CONTEXT_FALLBACK)


if __name__ == "__main__":
    unittest.main()
