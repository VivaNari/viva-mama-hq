"""Content cards in chat: the gate, the offered cards, the model's pick and its caps."""

from __future__ import annotations

import asyncio
import types
import unittest
from unittest import mock

import app.chains.chat_pipeline_mcp as pipeline
import app.contents.search as search_mod
from app.contents.search import Candidate
from app.contents.suggest import (
    extract_picks,
    plan_cards,
    prompt_block,
    skip_reason,
    to_response,
)

from tests.test_content_search import (
    MILK,
    STITCH,
    built,
    embed,
    library,
)
from tests.test_expert_request import USER_ID, PipelineTestCase


def cand(cid: str, locked: bool = False, exact: bool = False, score: float = 0.7) -> Candidate:
    return Candidate(cid, f"Title {cid}", score, exact, locked, "profile", "t", f"About {cid}")


GO = dict(mode="live", allowed_count=3, expert_mode=False, lactmed=False, red_flag_level="NONE")


class Gate(unittest.TestCase):
    def test_reasons(self):
        self.assertIsNone(skip_reason("my stitches hurt", **GO))
        self.assertEqual(skip_reason("my stitches hurt", **{**GO, "mode": "off"}), "mode_off")
        self.assertEqual(skip_reason("x y", **{**GO, "allowed_count": 0}), "nothing_allowed")
        self.assertEqual(skip_reason("x", **{**GO, "expert_mode": True}), "expert_request")
        self.assertEqual(skip_reason("x", **{**GO, "lactmed": True}), "lactmed")
        self.assertEqual(skip_reason("x", **{**GO, "red_flag_level": "HIGH"}), "emergency")

    def test_crisis_messages_get_no_cards(self):
        for text in [
            "I want to kill myself",
            "I am going to suicide",
            "mujhe marna chahti hoon",
            "मैं आत्महत्या करना चाहती हूँ",
            "I am having large clots have I lost my baby?",
            "bleeding heavily since morning",
            "baby is not breathing properly",
            "baccha behosh ho gaya",
        ]:
            with self.subTest(text=text):
                self.assertEqual(skip_reason(text, **GO), "emergency")
        for text in [
            "Delivery ke baad bleeding kab tak hoti hai",
            "I am feeling very low",
            "benefits of breastfeeding",
            "how should I spend my maternity leave",
        ]:
            with self.subTest(text=text):
                self.assertIsNone(skip_reason(text, **GO))

    def test_small_talk(self):
        for text in ["ok thanks", "Thank you!", "hi", "Good morning", "haan ji", "theek hai", "👍"]:
            with self.subTest(text=text):
                self.assertEqual(skip_reason(text, **GO), "small_talk")
        for text in ["jukham hai", "M DHOODH KAISE PILAYU", "I am feeling very low"]:
            with self.subTest(text=text):
                self.assertIsNone(skip_reason(text, **GO))


class Plan(unittest.TestCase):
    def test_exact_matches_are_taken_and_the_rest_offered(self):
        plan = plan_cards([cand("a", exact=True), cand("b"), cand("c")])
        self.assertEqual([c.content_id for c in plan.exact], ["a"])
        self.assertEqual({k: c.content_id for k, c in plan.options.items()}, {"C1": "b", "C2": "c"})

    def test_two_exact_matches_leave_nothing_to_choose(self):
        plan = plan_cards([cand("a", exact=True), cand("b", exact=True), cand("c")])
        self.assertEqual(plan.options, {})
        self.assertEqual(prompt_block(plan), "")

    def test_prompt_block_lists_aliases_not_ids(self):
        block = prompt_block(plan_cards([cand("aaa"), cand("bbb", locked=True)]))
        self.assertIn("C1: Title aaa — About aaa", block)
        self.assertIn("C2: Title bbb [premium] — About bbb", block)
        self.assertIn("[[SUGGEST: none]]", block)


class Picks(unittest.TestCase):
    def test_tag_is_removed_and_aliases_resolved(self):
        plan = plan_cards([cand("a"), cand("b"), cand("c")])
        text, picks = extract_picks("Answer.\n\n[[SUGGEST: C2, c3]]", plan)
        self.assertEqual(text, "Answer.")
        self.assertEqual([p.content_id for p in picks], ["b", "c"])

    def test_none_and_unknown_aliases(self):
        plan = plan_cards([cand("a")])
        self.assertEqual(extract_picks("A\n[[SUGGEST: none]]", plan)[1], [])
        self.assertEqual(extract_picks("A\n[[SUGGEST: C7]]", plan)[1], [])

    def test_stray_tag_is_stripped_even_with_nothing_offered(self):
        text, picks = extract_picks("Answer [[suggest:C1]] more", plan_cards([]))
        self.assertEqual((text, picks), ("Answer  more", []))

    def test_at_most_two_cards_and_one_locked(self):
        plan = plan_cards([cand("a", locked=True), cand("b", locked=True), cand("c")])
        _, picks = extract_picks("[[SUGGEST: C1, C2, C3]]", plan)
        self.assertEqual([p.content_id for p in picks], ["a", "c"])

    def test_exact_match_comes_first_without_a_tag(self):
        plan = plan_cards([cand("x", exact=True), cand("b"), cand("c")])
        _, picks = extract_picks("Answer.", plan)
        self.assertEqual([p.content_id for p in picks], ["x"])
        _, picks = extract_picks("Answer.\n[[SUGGEST: C2, C1]]", plan)
        self.assertEqual([p.content_id for p in picks], ["x", "c"])

    def test_response_shape(self):
        self.assertEqual(
            to_response([cand("a", locked=True, score=0.71234)]),
            [{"id": "a", "locked": True, "exact": False, "score": 0.7123}],
        )


ALLOWED = [{"id": STITCH, "locked": True}, {"id": MILK, "locked": False}]


class PipelineCards(PipelineTestCase):
    def setUp(self) -> None:
        super().setUp()
        index = built(library())
        retriever = types.SimpleNamespace(
            get_embeddings=lambda: types.SimpleNamespace(embed_query=embed)
        )
        self.mode = mock.patch.object(pipeline.settings, "content_suggestions_mode", "live")
        self.card_patches = [
            self.mode,
            mock.patch.object(pipeline.settings, "content_suggest_threshold", 0.5),
            mock.patch.object(pipeline, "get_shared_retriever", lambda: retriever),
            mock.patch.object(search_mod, "get_content_index", lambda: index),
        ]
        for p in self.card_patches:
            p.start()

    def tearDown(self) -> None:
        for p in reversed(self.card_patches):
            p.stop()
        super().tearDown()

    def ask(self, text: str, allowed=ALLOWED):
        return asyncio.run(
            pipeline.chat_once(text, user_id=USER_ID, session_id="s1", allowed_contents=allowed)
        )

    def test_live_offers_cards_and_returns_the_pick(self):
        self.replies = ["Keep the area clean and dry.\n[[SUGGEST: C1]]"]
        r = self.ask("my stitch hurts")
        self.assertIn("VIVAMAMA CONTENT CARDS", self.prompts[0])
        self.assertIn("C1: Caring for Your Stitches After Birth [premium]", self.prompts[0])
        self.assertNotIn(STITCH, self.prompts[0])  # aliases only, never ids
        self.assertEqual(r.answer, "Keep the area clean and dry.")
        self.assertEqual(r.suggested_contents[0]["id"], STITCH)
        self.assertTrue(r.suggested_contents[0]["locked"])
        self.assertNotIn("[[", r.memory_turns[-1]["content"])

    def test_model_may_pick_none(self):
        self.replies = ["Keep the area clean.\n[[SUGGEST: none]]"]
        self.assertEqual(self.ask("my stitch hurts").suggested_contents, [])

    def test_shadow_searches_but_offers_nothing(self):
        self.mode.stop()
        with mock.patch.object(pipeline.settings, "content_suggestions_mode", "shadow"):
            self.replies = ["Keep the area clean.\n[[SUGGEST: C1]]"]
            r = self.ask("my stitch hurts")
        self.mode.start()
        self.assertNotIn("CONTENT CARDS", self.prompts[0])
        self.assertEqual(r.suggested_contents, [])
        self.assertEqual(r.answer, "Keep the area clean.")

    def test_nothing_allowed_means_no_cards(self):
        self.replies = ["Keep the area clean."]
        r = self.ask("my stitch hurts", allowed=[])
        self.assertNotIn("CONTENT CARDS", self.prompts[0])
        self.assertEqual(r.suggested_contents, [])

    def test_emergency_gets_no_cards(self):
        self.replies = ["Please go to the hospital now."]
        r = self.ask("my stitch hurts and I am bleeding heavily and soaking a pad every hour")
        self.assertNotIn("CONTENT CARDS", self.prompts[0])
        self.assertEqual(r.suggested_contents, [])

    def test_search_failure_costs_only_the_cards(self):
        with mock.patch.object(search_mod, "get_content_index", side_effect=RuntimeError("down")):
            self.replies = ["Keep the area clean."]
            r = self.ask("my stitch hurts")
        self.assertEqual(r.answer, "Keep the area clean.")
        self.assertEqual(r.suggested_contents, [])


if __name__ == "__main__":
    unittest.main()
