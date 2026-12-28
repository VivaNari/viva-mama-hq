"""BUG-024: the "Add your health details" button under an answer."""

import asyncio
import unittest

import app.chains.chat_pipeline_mcp as pipeline
from app.chains.history_button import history_note, take_history_tag
from tests.test_expert_request import USER_ID, PipelineTestCase


class Helpers(unittest.TestCase):
    def test_note_lists_missing_parts(self):
        note = history_note(["medical", "habits"])
        self.assertIn("medical history", note)
        self.assertIn("tobacco", note)
        self.assertIn("[[HISTORY]]", note)

    def test_no_note_when_nothing_missing(self):
        self.assertEqual(history_note([]), "")
        self.assertEqual(history_note(["unknown"]), "")

    def test_tag_is_removed(self):
        text, found = take_history_tag("Eat dal and greens.\n\n[[HISTORY]]")
        self.assertEqual(text, "Eat dal and greens.")
        self.assertTrue(found)
        self.assertEqual(take_history_tag("Plain.")[1], False)


class Pipeline(PipelineTestCase):
    def ask(self, text, missing, session="s1"):
        return asyncio.run(
            pipeline.chat_once(text, user_id=USER_ID, session_id=session, history_missing=missing)
        )

    def test_button_when_model_tags(self):
        self.replies = ["Eat dal, greens and curd every day.\n[[HISTORY]]"]
        r = self.ask("What should I eat this week?", ["medical"])
        self.assertTrue(r.suggest_history)
        self.assertNotIn("[[", r.answer)
        self.assertIn("HEALTH HISTORY", self.prompts[0])

    def test_once_per_chat(self):
        self.replies = ["Eat dal.\n[[HISTORY]]", "Drink water.\n[[HISTORY]]"]
        self.assertTrue(self.ask("What should I eat?", ["medical"]).suggest_history)
        second = self.ask("How much water should I drink?", ["medical"])
        self.assertFalse(second.suggest_history)
        self.assertNotIn("[[", second.answer)
        self.assertNotIn("HEALTH HISTORY", self.prompts[1])

    def test_no_note_when_history_complete(self):
        self.replies = ["Eat dal.\n[[HISTORY]]"]
        r = self.ask("What should I eat?", [])
        self.assertFalse(r.suggest_history)
        self.assertNotIn("HEALTH HISTORY", self.prompts[0])
        self.assertNotIn("[[", r.answer)

    def test_never_in_an_emergency(self):
        self.replies = ["Please go to hospital now.\n[[HISTORY]]"]
        r = self.ask("I am bleeding heavily and feel dizzy", ["medical"])
        self.assertFalse(r.suggest_history)
        self.assertNotIn("[[", r.answer)


if __name__ == "__main__":
    unittest.main()
