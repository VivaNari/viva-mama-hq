"""BUG-028: Viva knows the mood check questions and her latest result."""

import unittest
from datetime import date, datetime

from app.mcp.tools.get_user_profile_tool import format_profile_for_prompt
from app.screening.context import asks_about_check, latest_result, result_line
from app.screening.flow import checked_recently
from tests.test_expert_request import PipelineTestCase

SCREENINGS = [
    {"tool": "PHQ-2", "score": 1, "outcome": "support", "completed_at": datetime(2026, 11, 1)},
    {"tool": "EPDS", "score": 14, "outcome": "refer", "phq2_score": 4,
     "completed_at": datetime(2026, 12, 20, 10, 0)},
]


class LatestResult(unittest.TestCase):
    def test_picks_the_newest(self):
        r = latest_result(SCREENINGS)
        self.assertEqual(r["tool"], "EPDS")
        self.assertEqual(r["date"], "2026-12-20")

    def test_line_has_score_meaning_and_date(self):
        line = result_line(latest_result(SCREENINGS))
        self.assertIn("last completed on 2026-12-20", line)
        self.assertIn("EPDS, score 14 of 30", line)
        self.assertIn("talk to someone today", line)
        self.assertIn("PHQ-2 score 4 of 6", line)
        self.assertIn("never call it a diagnosis", line)

    def test_two_week_wait_still_reads_the_date(self):
        line = result_line(latest_result(SCREENINGS))
        self.assertTrue(checked_recently(line, today=date(2026, 12, 25)))
        self.assertFalse(checked_recently(line, today=date(2027, 1, 10)))

    def test_no_screenings(self):
        self.assertIsNone(latest_result([]))
        self.assertEqual(result_line(None), "")


class AsksAboutCheck(unittest.TestCase):
    def test_questions_about_the_check(self):
        for t in (
            "what was my mood check result?",
            "what does question 3 mean?",
            "meri mood check ka result kya tha",
            "why did you ask about harming myself in the EPDS",
            "मेरा मूड चेक का स्कोर क्या था",
        ):
            self.assertTrue(asks_about_check(t), t)

    def test_ordinary_messages(self):
        for t in ("I feel low today", "how much water should I drink", "my bp is 120/80"):
            self.assertFalse(asks_about_check(t), t)


class Pipeline(PipelineTestCase):
    def test_questions_added_when_she_asks(self):
        self.replies = ["The mood check has two short parts."]
        self.chat("What questions are in the mood check?")
        self.assertIn("MOOD CHECK KNOWLEDGE", self.prompts[0])
        self.assertIn("The thought of harming myself has occurred to me", self.prompts[0])

    def test_not_added_otherwise(self):
        self.replies = ["Drink 8 to 10 glasses a day."]
        self.chat("How much water should I drink in pregnancy?")
        self.assertNotIn("MOOD CHECK KNOWLEDGE", self.prompts[0])


class ProfileLine(unittest.TestCase):
    def test_profile_carries_the_result(self):
        text = format_profile_for_prompt({
            "found": True,
            "name": "Sumi",
            "last_mood_check": "2026-12-20",
            "last_mood_result": latest_result(SCREENINGS),
        })
        self.assertIn("EPDS, score 14 of 30", text)


if __name__ == "__main__":
    unittest.main()
