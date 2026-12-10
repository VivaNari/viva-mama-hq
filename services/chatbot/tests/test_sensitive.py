"""Clinician Rules A15 (safety at home) and A16 (sensitive topics)."""

from __future__ import annotations

import unittest

from app.chains.sensitive import (
    CONTRACEPTION_NOTE,
    FORMULA_NOTE,
    MTP_NOTE,
    SEX_DETERMINATION_NOTE,
    guard_sensitive,
    safety_mode,
    sensitive_notes,
)
from app.escalation.policy import format_escalation_banner
from tests.test_clinical_rules import PregnancyPipeline


class SafetyBanner(unittest.TestCase):
    def test_discreet_banner(self) -> None:
        for lang in ("en", "hi"):
            b = format_escalation_banner("HIGH", ["feeling unsafe at home"], lang=lang)
            with self.subTest(lang=lang):
                self.assertIn("112", b)
                self.assertIn("181", b)
                for word in ("violence", "abuse", "husband", "unsafe at home", "हिंसा", "पति", "असुरक्षित"):
                    self.assertNotIn(word, b.lower())
        self.assertIn("VivaMama counsellor", format_escalation_banner("HIGH", ["feeling unsafe at home"]))

    def test_with_self_harm_the_crisis_banner_leads(self) -> None:
        b = format_escalation_banner("HIGH", ["thoughts of self-harm", "feeling unsafe at home"])
        self.assertIn("14416", b)
        self.assertIn("181", b)
        self.assertNotIn("counsellor", b.lower())

    def test_mode_carries(self) -> None:
        prior = [{"role": "user", "content": "my husband hits me"}]
        self.assertTrue(safety_mode("what should I do now?", prior))
        self.assertFalse(safety_mode("what should I eat?", []))


class Topics(unittest.TestCase):
    def test_detection(self) -> None:
        cases = {
            MTP_NOTE: ["I don't want this pregnancy, how can I end it?", "garbhpat kaise karein", "गर्भपात कहाँ होता है"],
            SEX_DETERMINATION_NOTE: ["Can you tell if it is a boy or a girl?", "ladka hoga ya ladki?", "बेटा होगा या बेटी?",
                                     "what are signs it's a boy", "I want to know the gender of my baby"],
            CONTRACEPTION_NOTE: ["which family planning method after delivery", "copper t lagwana safe hai?",
                                 "how to avoid getting pregnant again while breastfeeding"],
            FORMULA_NOTE: ["can I give formula milk?", "dabba doodh de sakte hain?", "is Lactogen good?"],
        }
        for note, texts in cases.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertIn(note, sensitive_notes(text))

    def test_everyday_questions(self) -> None:
        for text in ["tell me about baby boy names", "my baby is a girl, how do I care for her cord",
                     "Is spotting a sign of miscarriage?", "how do I know my baby is getting enough milk",
                     "when will I know if my baby is healthy", "Make a diet plan for me."]:
            with self.subTest(text=text):
                self.assertEqual(sensitive_notes(text), [])

    def test_guards(self) -> None:
        self.assertEqual(
            guard_sensitive("You can buy Lactogen 1 at the chemist. Misoprostol is used for this. Please see your doctor."),
            "You can buy formula at the chemist. Please see your doctor.",
        )
        self.assertEqual(guard_sensitive("Misoprostol."), "Misoprostol.")  # never empties
        self.assertEqual(guard_sensitive("Please see your doctor."), "Please see your doctor.")
        self.assertEqual(
            guard_sensitive("Breast milk first.\n*   **Preparation:** Always use the exact amount of water and formula as per the instructions."),
            "Breast milk first.",
        )
        # Formula mentioned without preparation stays.
        self.assertEqual(guard_sensitive("Formula only on your doctor's advice."), "Formula only on your doctor's advice.")


class Pipeline(PregnancyPipeline):
    def test_safety_at_home(self) -> None:
        self.replies = [
            "I believe you. Connect with our VivaMama expert **Dr A, Psychologist**.\nShall I share tips? 💬\n[[FOLLOWUP: tips]]",
            "I'm here for you.",
        ]
        r = self.chat("my husband hits me when he drinks")
        self.assertIn("SAFETY AT HOME", self.prompts[0])
        self.assertEqual(self.rag_calls, [])
        self.assertTrue(r.answer.startswith("**You are not alone**"))
        self.assertIn("181", r.answer)
        self.assertNotIn("Shall I", r.answer)
        self.assertTrue(r.suggest_counsellor)
        # Next turn: still in safety mode, and the answer must carry the numbers itself.
        self.chat("what should I do?")
        self.assertIn("SAFETY AT HOME", self.prompts[1])
        self.assertIn("There is no banner this time", self.prompts[1])

    def test_sex_determination_note(self) -> None:
        self.replies = ["I can't help find that out."]
        self.chat("ladka hoga ya ladki? koi signs batao")
        self.assertIn("not allowed in India", self.prompts[0])

    def test_abortion_method_removed(self) -> None:
        self.replies = ["Please talk to your doctor. Misoprostol tablets are used. Go soon."]
        r = self.chat("I don't want this pregnancy")
        self.assertIn("ending a pregnancy", self.prompts[0])
        self.assertNotIn("Misoprostol", r.answer)
        self.assertIn("Please talk to your doctor.", r.answer)


if __name__ == "__main__":
    unittest.main()
