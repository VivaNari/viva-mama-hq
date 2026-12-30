"""
BUG-027: shorter, clearer, more personal answers.

The client: a simple answer should be as short as the bleeding answer; the child fever
answer was long, repeated itself and never asked for the temperature; diet answers sent
her to an expert instead of giving her own portions.
"""

from __future__ import annotations

import unittest
from unittest import mock

from app.chains import chat_pipeline_mcp as pipeline
from app.chains.answer_guards import (
    LONG_ANSWER_WORDS,
    answer_word_count,
    drop_repeated_bullets,
    is_plan_request,
)
from app.chains.child_fever import child_fever_note
from app.chains.emotional import profile_for_emotional_reply
from app.chains.nutrition import CALORIE_INDIVIDUAL, CALORIE_BREASTFEEDING, PERSONAL_PORTIONS, nutrition_notes
from app.mcp.tools import get_user_profile_tool as profile_tool
from tests.test_expert_request import PipelineTestCase

PP_9_WEEKS = (
    "You are assisting Riya, who is in postpartum week 10. "
    "Her baby: Asha (girl), 9 weeks old, exclusively breastfed. She is currently breastfeeding."
)
PP_6_MONTHS = (
    "You are assisting Riya, who is in postpartum week 27. "
    "Her baby: Asha (girl), 6 months old, exclusively breastfed. She is currently breastfeeding."
)


class PromptLength(unittest.TestCase):
    def test_prompt_sets_the_length_and_one_closing_line(self) -> None:
        p = pipeline.SYSTEM_PROMPT
        self.assertIn("about 100-120 words", p)
        self.assertIn("MOST IMPORTANT FIRST", p)
        self.assertIn("small labelled chunks", p)
        self.assertIn("Closing: ONE line, not two or three.", p)
        self.assertIn("THE TARGET LENGTH for a simple question", p)
        # The short example in Hindi too.
        self.assertIn("अभी नज़दीकी अस्पताल जाएँ (108)", p)
        self.assertIn("the answer is already a full plan", p)


class RepeatedTips(unittest.TestCase):
    def test_a_repeated_tip_is_removed_and_distinct_tips_stay(self) -> None:
        answer = (
            "A blocked nose can make feeds hard. 💖\n"
            "* Feed her often: breastmilk keeps her hydrated.\n"
            "* Saline drops: 1-2 drops in each nostril before feeds.\n"
            "* Sponge her with lukewarm water.\n"
            "* Give her lukewarm water to drink.\n"
            "* Keep feeding her often with breastmilk so she stays hydrated.\n"
            "Use saline drops before her next feed."
        )
        out = drop_repeated_bullets(answer)
        self.assertNotIn("Keep feeding her often", out)
        for kept in ("Feed her often", "Saline drops", "Sponge her", "Give her lukewarm water"):
            self.assertIn(kept, out)
        self.assertTrue(out.endswith("Use saline drops before her next feed."))

    def test_safety_and_referral_lines_are_never_removed(self) -> None:
        answer = (
            "* See a doctor today if she breathes fast or feeds less.\n"
            "* See a doctor today if she breathes fast or feeds much less.\n"
            "* Go to the hospital now (108) if she has fits.\n"
            "* Go to the hospital now (108) if she has fits or is very sleepy.\n"
            "* Talk to our VivaMama expert Dr Asha Rao about feeds.\n"
            "* Talk to our VivaMama expert Dr Asha Rao about her feeds."
        )
        self.assertEqual(drop_repeated_bullets(answer), answer)

    def test_hindi_repeat_is_removed(self) -> None:
        answer = (
            "* बच्चे को बार-बार दूध पिलाएँ ताकि पानी की कमी न हो।\n"
            "* हल्के कपड़े पहनाएँ।\n"
            "* बार-बार दूध पिलाएँ, इससे पानी की कमी नहीं होगी।"
        )
        out = drop_repeated_bullets(answer)
        self.assertEqual(out.count("दूध पिलाएँ"), 1)
        self.assertIn("हल्के कपड़े", out)

    def test_nothing_is_cut_by_count(self) -> None:
        answer = "\n".join(
            f"* {tip}"
            for tip in (
                "Saline drops before feeds.",
                "Raise her head while she sleeps on your shoulder.",
                "Steam in a closed bathroom for ten minutes.",
                "Keep the room free of smoke and dust.",
                "Wash your hands before touching her face.",
                "Use a nasal aspirator gently.",
                "Offer shorter, more frequent feeds.",
            )
        )
        self.assertEqual(drop_repeated_bullets(answer), answer)

    def test_plan_requests_are_recognised(self) -> None:
        for text in ("give me a diet plan", "mujhe din bhar ka khana batao", "डाइट प्लान बताओ", "steps to bathe a newborn"):
            with self.subTest(text=text):
                self.assertTrue(is_plan_request(text))
        for text in ("my baby has a blocked nose", "kya main papaya kha sakti hoon"):
            with self.subTest(text=text):
                self.assertFalse(is_plan_request(text))

    def test_word_count_skips_machine_tags(self) -> None:
        self.assertEqual(answer_word_count("Rest today.\n[[FOLLOWUP: back care tips for her]]"), 2)


class ChildFeverNote(unittest.TestCase):
    def test_fever_without_a_reading_asks_for_the_thermometer(self) -> None:
        for text in ("My baby has fever since morning, what should I do?", "Asha ko bukhar hai", "बच्चे को बुखार है"):
            with self.subTest(text=text):
                note = child_fever_note(text, PP_9_WEEKS, None)
                self.assertIsNotNone(note)
                self.assertIn("thermometer", note)
                self.assertIn("under 3 months", note)

    def test_older_child_gets_the_102_line(self) -> None:
        note = child_fever_note("Asha has fever", PP_6_MONTHS, None)
        self.assertIn("102°F", note)
        self.assertNotIn("under 3 months", note)

    def test_no_note_when_not_needed(self) -> None:
        cases = (
            ("my baby has 101 fever", None),  # she gave the reading
            ("baby ka temperature 38.5 hai, bukhar hai", None),
            ("baby has fever", "NOW"),  # the clinical rules already say go now
            ("Bacche ko vaccination ke baad fever aa jata hai", None),  # BUG-036: a habit
            ("I have fever", None),  # her own fever
        )
        for text, level in cases:
            with self.subTest(text=text):
                self.assertIsNone(child_fever_note(text, PP_9_WEEKS, level))

    def test_doctor_line_not_repeated_when_the_clinical_note_has_it(self) -> None:
        note = child_fever_note("Asha has fever", PP_6_MONTHS, "TODAY")
        self.assertIn("thermometer", note)
        self.assertNotIn("102°F", note)


class ProfileBody(unittest.TestCase):
    def test_height_weight_and_bmi(self) -> None:
        line = profile_tool._body_sentence(
            {"height_cm": 158, "latest_weight": {"kg": 45, "date": "2026-12-20"}, "stage": "postpartum"}
        )
        self.assertEqual(
            line, "Her height: 158 cm. Her latest logged weight: 45 kg (logged on 2026-12-20); BMI 18 (underweight)."
        )

    def test_pregnancy_bmi_has_no_label(self) -> None:
        line = profile_tool._body_sentence(
            {"height_cm": 158, "latest_weight": {"kg": 70, "date": None}, "stage": "pregnancy"}
        )
        self.assertIn("BMI 28", line)
        self.assertNotIn("(overweight)", line)

    def test_missing_values_are_named(self) -> None:
        self.assertEqual(
            profile_tool._body_sentence({"height_cm": 160, "latest_weight": None}),
            "Her height: 160 cm. Her weight is not known (ask for it only for a diet or weight question).",
        )
        self.assertIn(
            "Her height and weight are not known",
            profile_tool._body_sentence({"height_cm": None, "latest_weight": None}),
        )

    def test_bmi_matches_the_backend(self) -> None:
        self.assertEqual(profile_tool.bmi_for(62.5, 158), 25.0)
        self.assertIsNone(profile_tool.bmi_for(62.5, None))

    def test_latest_weight_is_read_newest_first(self) -> None:
        from datetime import datetime, timezone

        calls = {}

        class FakeLogs:
            def find_one(self, query, projection, sort):
                calls.update(query=query, sort=sort)
                return {"fields": {"weightKg": 61.25}, "logDate": datetime(2026, 12, 20, tzinfo=timezone.utc)}

        with mock.patch.object(profile_tool, "get_mother_logs_collection", lambda: FakeLogs()):
            w = profile_tool._latest_weight("u1")
        self.assertEqual(w, {"kg": 61.2, "date": "2026-12-20"})
        self.assertEqual(calls["query"], {"userId": "u1", "logType": "weight"})
        self.assertEqual(calls["sort"][0], ("logDate", -1))

    def test_a_failed_weight_read_does_not_break_the_profile(self) -> None:
        def boom():
            raise RuntimeError("db down")

        with mock.patch.object(profile_tool, "get_mother_logs_collection", boom):
            self.assertIsNone(profile_tool._latest_weight("u1"))

    def test_emotional_reply_never_sees_her_weight(self) -> None:
        ctx = (
            "You are assisting Riya. Her height: 158 cm. Her latest logged weight: 45.5 kg "
            "(logged on 2026-12-20); BMI 18.2 (underweight). She is currently breastfeeding."
        )
        out = profile_for_emotional_reply(ctx)
        self.assertNotIn("weight", out)
        self.assertNotIn("height", out)
        self.assertIn("She is currently breastfeeding.", out)


class PersonalDiet(unittest.TestCase):
    def test_own_diet_gets_personal_portions(self) -> None:
        notes = nutrition_notes("what should I eat to recover?", PP_9_WEEKS)
        self.assertIn(PERSONAL_PORTIONS, notes)
        self.assertIn("NO", PERSONAL_PORTIONS.split("expert referral")[0])

    def test_baby_food_gets_no_personal_portions(self) -> None:
        notes = nutrition_notes("what food should I give my baby, solids?", PP_6_MONTHS)
        self.assertNotIn(PERSONAL_PORTIONS, notes)

    def test_out_of_range_bmi_gets_portions_but_no_calorie_number(self) -> None:
        ctx = PP_9_WEEKS + " Her height: 158 cm. Her latest logged weight: 45 kg; BMI 18 (underweight)."
        notes = nutrition_notes("what should I eat?", ctx)
        self.assertIn(CALORIE_INDIVIDUAL, notes)
        self.assertNotIn(CALORIE_BREASTFEEDING, notes)
        self.assertIn("personal portions", CALORIE_INDIVIDUAL)
        self.assertIn("fine-tune", CALORIE_INDIVIDUAL)

    def test_normal_bmi_keeps_the_stage_number(self) -> None:
        ctx = PP_9_WEEKS + " Her height: 158 cm. Her latest logged weight: 55 kg; BMI 22."
        self.assertIn(CALORIE_BREASTFEEDING, nutrition_notes("what should I eat?", ctx))


class Pipeline(PipelineTestCase):
    profile = PP_9_WEEKS

    def setUp(self) -> None:
        super().setUp()
        test = self

        async def fake_context(user_id, request_id):
            return pipeline.UserContextResult(
                profile_context=test.profile, recovery_context="", has_profile=True
            )

        p = mock.patch.object(pipeline, "fetch_user_context", fake_context)
        p.start()
        self.patches.append(p)

    def test_child_fever_asks_for_the_temperature_without_an_offer(self) -> None:
        self.replies = [
            "Have you checked Asha's temperature with a thermometer? What did it show?\n"
            "Keep feeding her often.\n"
            "Shall I share tips for a blocked nose? 💬\n[[FOLLOWUP: blocked nose tips]]"
        ]
        r = self.chat("Asha ko bukhar hai, kya karun?")
        self.assertIn("BABY FEVER, NO TEMPERATURE GIVEN", self.prompts[0])
        self.assertNotIn("Shall I", r.answer)

    def test_repeated_tip_is_removed_from_the_answer(self) -> None:
        self.replies = [
            "A blocked nose can make feeds hard. 💖\n"
            "* Feed her often: breastmilk keeps her hydrated.\n"
            "* Saline drops before feeds.\n"
            "* Keep feeding her often with breastmilk so she stays hydrated.\n"
            "Use saline drops before her next feed."
        ]
        r = self.chat("Asha has a blocked nose, what can I do?")
        self.assertNotIn("Keep feeding her often", r.answer)
        self.assertIn("Saline drops before feeds.", r.answer)

    def test_long_simple_answer_is_logged(self) -> None:
        self.replies = ["Rest well. " * (LONG_ANSWER_WORDS // 2 + 5)]
        with self.assertLogs(pipeline.logger, level="INFO") as logs:
            self.chat("How can I sleep better?")
        self.assertTrue(any("long_answer words=" in m for m in logs.output))


if __name__ == "__main__":
    unittest.main()
