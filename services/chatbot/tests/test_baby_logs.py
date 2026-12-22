"""BUG-016: her baby's nappies, feeds, vaccines and growth logged from chat."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app.actions.pipeline import run_log_actions
from app.actions.prefilter import may_contain_log
from app.actions.schemas import ExtractedLog, ExtractionResult, to_proposals, vaccine_families
from app.memory.redis_memory import RedisSessionMemory, _InProcessStore

ONE_CHILD = (
    "You are assisting Meera, who is in postpartum week 4. "
    "Her baby: Riya (girl), 3 weeks old, exclusively breastfed."
)
TWO_CHILDREN = (
    "You are assisting Meera, who is in postpartum week 4. "
    "Her babies: Riya (girl), 3 weeks old; Aarav (boy), 3 years old."
)
PREGNANT = "You are assisting Priya, who is in pregnancy week 28."


def run(coro):
    return asyncio.run(coro)


def proposals(*logs: ExtractedLog):
    return to_proposals(ExtractionResult(logs=list(logs)))


class Prefilter(unittest.TestCase):
    def test_baby_messages_reach_the_extractor(self):
        for text in [
            "baby ki potty log kar lo",
            "baby ki potty lock kar lo",  # voice typing
            "Riya ne susu kiya",
            "60 ml formula diya",
            "aaj 6 hafte wale teeke lag gaye",
            "BCG lag gaya",
            "बच्चे ने पॉटी की",
            "Riya ki lambai 52 cm",
        ]:
            self.assertTrue(may_contain_log(text), text)


class Proposals(unittest.TestCase):
    def test_diaper(self):
        p = proposals(ExtractedLog(kind="diaper", diaper_kind="dirty", diaper_count=2, child_name="Riya"))
        self.assertEqual(p.logs, [{"logType": "diaper", "fields": {"kind": "dirty", "count": 2}, "childName": "Riya"}])

    def test_diaper_without_kind_asks(self):
        self.assertEqual(proposals(ExtractedLog(kind="diaper")).missing, [("diaper", "kind")])

    def test_breastfeed_needs_minutes(self):
        self.assertEqual(proposals(ExtractedLog(kind="baby_feed")).missing, [("baby_feed", "minutes")])
        p = proposals(ExtractedLog(kind="baby_feed", minutes=15, side="left"))
        self.assertEqual(
            p.logs[0]["fields"],
            {"milkSource": "breastmilk", "deliveryMethod": "direct", "side": "left", "minutes": 15},
        )

    def test_formula_needs_ml(self):
        self.assertEqual(
            proposals(ExtractedLog(kind="baby_feed", milk_source="formula")).missing, [("baby_feed", "ml")]
        )
        p = proposals(ExtractedLog(kind="baby_feed", milk_source="formula", ml=60, delivery_method="bottle"))
        self.assertEqual(p.logs[0]["fields"], {"milkSource": "formula", "ml": 60, "deliveryMethod": "bottle"})

    def test_vaccine_by_visit_or_name(self):
        self.assertEqual(
            proposals(ExtractedLog(kind="vaccine", visit_weeks=6)).logs[0]["fields"],
            {"visit": {"unit": "week", "n": 6}},
        )
        self.assertEqual(
            proposals(ExtractedLog(kind="vaccine", vaccine_names=["penta"], vaccine_dose=2)).logs[0]["fields"],
            {"vaccines": [{"family": "pentavalent", "dose": 2}]},
        )
        self.assertEqual(proposals(ExtractedLog(kind="vaccine")).missing, [("vaccine", "which")])

    def test_vaccine_names(self):
        self.assertEqual(
            vaccine_families(["polio drops", "BCG", "MMR", "measles", "rota", "unknown"]),
            ["opv", "bcg", "mmr", "mr", "rotavirus"],
        )

    def test_growth_and_its_ranges(self):
        p = proposals(ExtractedLog(kind="baby_growth", weight_kg=4.25, length_cm=52))
        self.assertEqual(p.logs[0]["fields"], {"weight_kg": 4.2, "length_cm": 52})
        self.assertEqual(proposals(ExtractedLog(kind="baby_growth", weight_kg=45)).out_of_range, ["baby_growth"])


class Turns(unittest.TestCase):
    def setUp(self):
        self.memory = RedisSessionMemory(window_size=4)
        self.memory._is_fallback = True
        self.memory._r = _InProcessStore(window_size=4)

    def turn(self, text, profile, *logs):
        async def loader():
            return profile

        with patch(
            "app.actions.pipeline.extract_logs", new=AsyncMock(return_value=ExtractionResult(logs=list(logs)))
        ):
            return run(run_log_actions(text, "s1", self.memory, "test", profile_loader=loader))

    def test_named_baby_potty_is_proposed_for_her(self):
        out = self.turn("Riya ne potty ki", ONE_CHILD, ExtractedLog(kind="diaper", diaper_kind="dirty", child_name="Riya"))
        self.assertTrue(out.handled_fully)
        self.assertEqual(out.proposals[0]["childName"], "Riya")

    def test_only_child_is_used_without_a_name(self):
        out = self.turn("baby ki potty log kar lo", ONE_CHILD, ExtractedLog(kind="diaper", diaper_kind="dirty"))
        self.assertEqual(out.proposals[0]["childName"], "Riya")

    def test_two_children_and_no_name_asks_which(self):
        out = self.turn("baby ki potty log kar lo", TWO_CHILDREN, ExtractedLog(kind="diaper", diaper_kind="dirty"))
        self.assertEqual(out.proposals, [])
        self.assertIn("**Riya**", out.reply)
        self.assertIn("**Aarav**", out.reply)
        # Her answer is read together with the first message.
        out = self.turn("Aarav", TWO_CHILDREN, ExtractedLog(kind="diaper", diaper_kind="dirty", child_name="Aarav"))
        self.assertEqual(out.proposals[0]["childName"], "Aarav")

    def test_no_baby_yet(self):
        out = self.turn("baby ki potty log kar lo", PREGNANT, ExtractedLog(kind="diaper", diaper_kind="dirty"))
        self.assertTrue(out.handled_fully)
        self.assertEqual(out.proposals, [])
        self.assertIn("प्रोफ़ाइल से बच्चे को जोड़", out.reply)  # Hinglish gets Hindi (BUG-009)

    def test_baby_weight_is_not_her_weight(self):
        out = self.turn(
            "Riya ka weight 4.2 kg hai",
            ONE_CHILD,
            ExtractedLog(kind="weight", weight_kg=4.2),
            ExtractedLog(kind="baby_growth", weight_kg=4.2, child_name="Riya"),
        )
        self.assertEqual([p["logType"] for p in out.proposals], ["baby_growth"])

    def test_baby_fever_still_not_saved(self):
        out = self.turn("Riya has a fever of 100.5", ONE_CHILD, ExtractedLog(kind="temperature", temperature=100.5))
        self.assertEqual(out.proposals, [])


if __name__ == "__main__":
    unittest.main()
