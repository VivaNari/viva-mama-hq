"""Content vectors and content search, with an in-memory store and toy embeddings."""

from __future__ import annotations

import unittest
from typing import Dict, List
from unittest import mock

import app.api.main as api
import app.contents.index as index_mod
import numpy as np
from app.contents.index import ContentVectorStore, index_texts, reindex
from app.contents.search import ContentSearchIndex, exact_matches
from bson import ObjectId
from fastapi.testclient import TestClient

# Toy embedding: one axis per topic word, so cosine is predictable.
AXES = ["stitch", "milk", "sleep", "condom", "labour"]


def embed(text: str) -> List[float]:
    words = text.lower()
    v = np.array([1.0 if w in words else 0.0 for w in AXES] + [0.05])
    return list(v / np.linalg.norm(v))


def embed_documents(texts: List[str]) -> List[List[float]]:
    return [embed(t) for t in texts]


STITCH, MILK, CONDOM = (str(ObjectId()) for _ in range(3))


def profile(cid: str, rev: int = 1, status: str = "APPROVED", **kw) -> Dict:
    return {
        "contentId": ObjectId(cid),
        "status": status,
        "revision": rev,
        "oneLiner": kw.get("one", ""),
        "summary": kw.get("summary", ""),
        "keywordsEn": kw.get("en", []),
        "keywordsHi": kw.get("hi", []),
        "exampleQuestions": kw.get("questions", []),
    }


class FakeStore(ContentVectorStore):
    """Same interface as the Mongo store; dicts instead of collections."""

    def __init__(self, profiles: List[Dict], titles: Dict[str, str]):
        self.profiles = profiles
        self.title_map = titles
        self.docs: Dict[str, Dict] = {}
        self.version = 0

    def marker(self):
        return (len(self.docs), self.version)

    def load_all(self):
        return [d["item"] for d in self.docs.values() if d["item"].model == d["model"]]

    def approved_profiles(self, content_id=None):
        return [
            p
            for p in self.profiles
            if p["status"] == "APPROVED" and (not content_id or str(p["contentId"]) == content_id)
        ]

    def titles(self, content_ids):
        return {str(i): self.title_map.get(str(i), "") for i in content_ids}

    def indexed_revisions(self):
        return {
            cid: (d["item"].revision, d["model"], index_mod.INDEX_VERSION)
            for cid, d in self.docs.items()
        }

    def save(self, item):
        self.docs[item.content_id] = {"item": item, "model": item.model}
        self.version += 1

    def delete(self, content_ids):
        n = sum(1 for i in content_ids if self.docs.pop(i, None))
        self.version += 1
        return n


def library() -> FakeStore:
    return FakeStore(
        [
            profile(
                STITCH,
                one="How to care for stitch pain after delivery",
                summary="Perineal stitch care.",
                questions=[{"text": "Tanke mein dard kyun hai stitch", "language": "hinglish"}],
            ),
            profile(MILK, one="How to increase milk supply", en=["milk supply"]),
            profile(CONDOM, one="How to use a condom", status="DRAFT"),
        ],
        {
            STITCH: "Caring for Your Stitches After Birth",
            MILK: "Increasing Your Milk Supply",
            CONDOM: "Condoms",
        },
    )


def built(store: FakeStore) -> ContentSearchIndex:
    reindex(store, embed_documents)
    idx = ContentSearchIndex(store, refresh_s=0)
    idx.refresh(force=True)
    return idx


ALL_FREE = {STITCH: False, MILK: False, CONDOM: False}


class IndexTexts(unittest.TestCase):
    def test_profile_keywords_and_each_question(self):
        texts = index_texts(
            "Title",
            {
                "oneLiner": "One.",
                "summary": "Sum.",
                "keywordsEn": ["a"],
                "keywordsHi": ["ख", "kh"],
                "exampleQuestions": [
                    {"text": "Q1?", "language": "en"},
                    {"text": "q1?", "language": "en"},  # duplicate, ignoring case
                    {"text": "Q2?", "language": "hinglish"},
                ],
            },
        )
        self.assertEqual([t.kind for t in texts], ["profile", "keywords", "question", "question"])
        self.assertEqual(texts[0].text, "Title One. Sum.")
        self.assertEqual(texts[1].text, "Title: a, ख, kh")
        self.assertEqual(texts[3].language, "hinglish")


class Reindex(unittest.TestCase):
    def test_indexes_only_approved(self):
        store = library()
        counts = reindex(store, embed_documents)
        self.assertEqual(counts, {"embedded": 2, "removed": 0, "approved": 2})
        self.assertEqual(set(store.docs), {STITCH, MILK})

    def test_full_reindex_skips_unchanged_and_removes_unapproved(self):
        store = library()
        reindex(store, embed_documents)
        store.profiles[1]["status"] = "DRAFT"  # MILK edited -> back to draft
        store.profiles[0]["revision"] = 2  # STITCH re-approved after an edit
        counts = reindex(store, embed_documents)
        self.assertEqual(counts["embedded"], 1)
        self.assertEqual(counts["removed"], 1)
        self.assertEqual(set(store.docs), {STITCH})
        self.assertEqual(store.docs[STITCH]["item"].revision, 2)

    def test_single_content_removed_when_not_approved(self):
        store = library()
        reindex(store, embed_documents)
        store.profiles[1]["status"] = "DRAFT"
        self.assertEqual(reindex(store, embed_documents, MILK)["removed"], 1)
        self.assertNotIn(MILK, store.docs)
        self.assertIn(STITCH, store.docs)

    def test_other_model_is_reembedded(self):
        store = library()
        reindex(store, embed_documents)
        with mock.patch.object(index_mod.settings, "embeddings_model", "other-model"):
            self.assertEqual(reindex(store, embed_documents)["embedded"], 2)


class Search(unittest.TestCase):
    def test_best_vector_wins_and_threshold_applies(self):
        idx = built(library())
        found = idx.search("my stitch hurts", ALL_FREE, embed, top_k=3, threshold=0.5)
        self.assertEqual([c.content_id for c in found], [STITCH])
        self.assertFalse(found[0].exact)
        self.assertGreater(found[0].score, 0.9)
        self.assertEqual(idx.search("my baby cries at night", ALL_FREE, embed, threshold=0.5), [])

    def test_never_returns_a_content_outside_allowed(self):
        idx = built(library())
        self.assertEqual(
            idx.search("stitch", {MILK: False}, embed, threshold=0.0)[0].content_id, MILK
        )
        self.assertEqual(idx.search("stitch", {}, embed, threshold=0.0), [])

    def test_locked_flag_comes_from_the_backend(self):
        idx = built(library())
        found = idx.search("stitch", {STITCH: True}, embed, threshold=0.5)
        self.assertTrue(found[0].locked)

    def test_unapproved_content_is_never_found(self):
        idx = built(library())
        self.assertEqual(idx.search("condom", ALL_FREE, embed, threshold=0.5), [])

    def test_exact_title_comes_first_with_score_one(self):
        idx = built(library())
        found = idx.search(
            "show me increasing your milk supply please", ALL_FREE, embed, threshold=0.99
        )
        self.assertEqual(found[0].content_id, MILK)
        self.assertTrue(found[0].exact)
        self.assertEqual(found[0].score, 1.0)

    def test_refresh_picks_up_changes_from_another_instance(self):
        store = library()
        idx = built(store)
        store.profiles[1]["status"] = "DRAFT"
        reindex(store, embed_documents)  # as if another instance did it
        self.assertEqual(idx.search("milk", ALL_FREE, embed, threshold=0.5), [])

    def test_refresh_is_throttled(self):
        store = library()
        reindex(store, embed_documents)
        idx = ContentSearchIndex(store, refresh_s=3600)
        idx.refresh()
        with mock.patch.object(store, "marker", wraps=store.marker) as marker:
            idx.search("milk", ALL_FREE, embed)
            marker.assert_not_called()


class ExactMatches(unittest.TestCase):
    TITLES = {"a": "Increasing Your Milk Supply", "b": "Condoms", "c": "What to Expect in Labor"}

    def test_whole_title_in_the_query(self):
        self.assertEqual(exact_matches("I read 'what to expect in labor!'", self.TITLES), ["c"])

    def test_short_titles_need_quotes(self):
        self.assertEqual(exact_matches("are condoms safe", self.TITLES), [])
        self.assertEqual(exact_matches('the "condoms" video', self.TITLES), [])  # one word
        self.assertEqual(exact_matches("show me “milk supply”", self.TITLES), ["a"])

    def test_part_of_a_word_does_not_match(self):
        self.assertEqual(exact_matches('"ilk supp"', self.TITLES), [])


class Endpoints(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)
        self.idx = built(library())
        fake_embeddings = mock.Mock(embed_query=embed, embed_documents=embed_documents)
        self.patches = [
            mock.patch.object(api, "API_KEY", "k"),
            mock.patch.object(api, "get_content_index", return_value=self.idx),
            mock.patch.object(api, "_embeddings", return_value=fake_embeddings),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_search(self):
        res = self.client.post(
            "/v1/contents/search",
            json={
                "query": "stitch",
                "allowed_contents": [{"id": STITCH, "locked": True}],
                "threshold": 0.5,
            },
            headers={"X-API-Key": "k"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["indexed"], 2)
        self.assertEqual(body["candidates"][0]["content_id"], STITCH)
        self.assertTrue(body["candidates"][0]["locked"])

    def test_reindex_one(self):
        self.idx.store.profiles[1]["status"] = "DRAFT"
        res = self.client.post(
            "/v1/contents/reindex", json={"content_id": MILK}, headers={"X-API-Key": "k"}
        )
        self.assertEqual(res.json(), {"embedded": 0, "removed": 1, "approved": 0})

    def test_require_the_api_key(self):
        for path in ("/v1/contents/search", "/v1/contents/reindex"):
            self.assertEqual(self.client.post(path, json={"query": "x"}).status_code, 401)

    def test_rejects_bad_ids(self):
        res = self.client.post(
            "/v1/contents/search",
            json={"query": "x", "allowed_contents": [{"id": "$where"}]},
            headers={"X-API-Key": "k"},
        )
        self.assertEqual(res.status_code, 422)


if __name__ == "__main__":
    unittest.main()
