"""
Unit tests: the baby (users.childs[]) reaches the chatbot's user profile.

Without it, postpartum answers could not mention the baby's age or how she feeds,
which is most of what makes a feeding / sleep / recovery answer personal.
"""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from app.mcp.tools.get_user_profile_tool import (
    _format_children_sentence,
    format_profile_for_prompt,
    summarize_children,
)

NOW = datetime(2026, 10, 17, 6, 0, tzinfo=timezone.utc)


class TestSummarizeChildren(unittest.TestCase):
    def test_age_in_weeks_then_months(self) -> None:
        kids = summarize_children(
            [
                {"name": "Asha", "sex": "Female", "date_of_birth": datetime(2026, 9, 1),
                 "feeding_method": "only_breastmilk"},
                {"name": "Kabir", "sex": "Male", "date_of_birth": datetime(2026, 3, 1),
                 "feeding_method": "mixed"},
                {"name": "Tiny", "date_of_birth": datetime(2026, 10, 15)},
            ],
            NOW,
        )
        self.assertEqual([k["age_text"] for k in kids], ["6 weeks old", "7 months old", "2 days old"])
        self.assertEqual(kids[0]["sex"], "female")

    def test_bad_or_missing_dob_has_no_age(self) -> None:
        kids = summarize_children(
            [{"name": "X", "date_of_birth": None}, {"name": "Y", "date_of_birth": datetime(2027, 1, 1)}],
            NOW,
        )
        self.assertEqual([k["age_text"] for k in kids], ["", ""])

    def test_sentence(self) -> None:
        kids = summarize_children(
            [{"name": "Asha", "sex": "Female", "date_of_birth": datetime(2026, 9, 1),
              "feeding_method": "only_breastmilk"}],
            NOW,
        )
        self.assertEqual(
            _format_children_sentence(kids),
            "Her baby: Asha (girl), 6 weeks old, exclusively breastfed.",
        )
        self.assertEqual(_format_children_sentence([]), "")

    def test_profile_prompt_includes_baby(self) -> None:
        kids = summarize_children(
            [{"name": "Asha", "sex": "Female", "date_of_birth": datetime(2026, 9, 1),
              "feeding_method": "not_breastfeeding"}],
            NOW,
        )
        text = format_profile_for_prompt(
            {"found": True, "preferred_name": "Sumi", "stage": "postpartum", "week": 7,
             "days": 2, "children": kids, "is_breastfeeding": False}
        )
        self.assertIn("Her baby: Asha (girl), 6 weeks old, formula-fed (not breastfed).", text)
        self.assertIn("She is not currently breastfeeding.", text)


class TestOnboardingAnswersInPrompt(unittest.TestCase):
    """BUG-015: onboarding answers that did not reach the chatbot before."""

    BASE = {
        "found": True, "preferred_name": "Sumi", "user_category": "PP", "stage": "postpartum",
        "stage_known": True, "week": 3, "days": 2, "delivery_date": "2026-11-25", "children": [],
    }

    def text(self, **extra) -> str:
        from app.mcp.tools.get_user_profile_tool import format_profile_for_prompt

        return format_profile_for_prompt({**self.BASE, **extra})

    def test_health_history_conception_age_living_children(self) -> None:
        t = self.text(
            health_history=["prior_gdm", "chronic_or_past_high_bp", "none"],
            conception_method="ivf", age_years=36, living_children_count=2,
        )
        self.assertIn(
            "Health history (she has been told she has or had): diabetes in an earlier "
            "pregnancy; high blood pressure, now or in the past.", t)
        self.assertIn("She conceived through IVF.", t)
        self.assertIn("Her age: 36 years.", t)
        self.assertIn("Living children: 2.", t)

    def test_none_and_missing_answers_add_nothing(self) -> None:
        t = self.text(health_history=["none"], conception_method="", age_years=None)
        for absent in ("Health history", "conceived", "Her age", "Living children"):
            self.assertNotIn(absent, t)

    def test_pregnancy_count_is_never_passed(self) -> None:
        # A past loss is never passed to the chatbot (backend deriveRiskFlags).
        with_count = self.text(pregnancies_count=3, living_children_count=1)
        self.assertEqual(with_count, self.text(living_children_count=1))
        self.assertNotIn("pregnancies", with_count.lower())

    def test_onboarding_feeding_only_when_no_child_feeding(self) -> None:
        t = self.text(onboarding_feeding_method="only_breastmilk")
        self.assertIn("Her baby is exclusively breastfed (her onboarding answer).", t)
        own = self.text(
            onboarding_feeding_method="only_breastmilk",
            children=[{"name": "Betu", "sex": "male", "age_text": "3 weeks old", "age_days": 21,
                       "feeding_method": "mixed"}],
        )
        self.assertNotIn("her onboarding answer", own)

    def test_age_from_date_of_birth(self) -> None:
        from app.mcp.tools.get_user_profile_tool import _age_years

        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        self.assertEqual(_age_years(datetime(1990, 12, 18), now), 35)
        self.assertEqual(_age_years("1990-12-17", now), 36)
        self.assertIsNone(_age_years("not a date", now))
        self.assertIsNone(_age_years("2020-01-01", now))

    def test_emotional_reply_profile_drops_health_history(self) -> None:
        from app.chains.emotional import profile_for_emotional_reply

        t = profile_for_emotional_reply(self.text(health_history=["pre_eclampsia"]))
        self.assertNotIn("pre-eclampsia", t)


if __name__ == "__main__":
    unittest.main()
