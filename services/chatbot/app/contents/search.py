"""
Content suggestion search.

    allowed ids (from the backend)
        -> exact-phrase match on titles  (bypasses the threshold and the LLM pick)
        -> bge-m3 query vector
        -> cosine against every vector of every allowed content (one matrix product)
        -> a content's score = its best vector
        -> keep scores >= threshold, best first, top k

All vectors live in memory (91 contents x ~10 vectors x 1024 floats is a few MB). They
are reloaded from `content_vectors` when another instance changes the collection,
checked at most every `content_vectors_refresh_s` seconds, since Cloud Run instances
idle between requests and cannot poll in the background.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence

import numpy as np
from app.contents.index import ContentVectors, ContentVectorStore
from app.settings import settings

logger = logging.getLogger(__name__)

EmbedQuery = Callable[[str], List[float]]

# Quoted phrases: "...", “...”, '...'. A user naming a specific item usually quotes it.
_QUOTED = re.compile(r"[\"“”]([^\"“”]{3,200})[\"“”]|(?<!\w)'([^']{3,200})'(?!\w)")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)

# A title must be this long to match on its own; short ones ("Condoms") are ordinary words.
MIN_TITLE_WORDS = 3
MIN_QUOTED_WORDS = 2


@dataclass
class Candidate:
    content_id: str
    title: str
    score: float
    exact: bool
    locked: bool
    matched_kind: str
    matched_text: str
    one_liner: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "content_id": self.content_id,
            "title": self.title,
            "score": round(self.score, 4),
            "exact": self.exact,
            "locked": self.locked,
            "matched_kind": self.matched_kind,
            "matched_text": self.matched_text,
        }


def normalize(text: str) -> str:
    return " ".join(_NON_WORD.sub(" ", (text or "").casefold()).split())


def exact_matches(query: str, titles: Dict[str, str]) -> List[str]:
    """
    Content ids the user named: a quoted phrase found in a title, or a whole title
    (of MIN_TITLE_WORDS or more) found in the query. Ordered as in `titles`.
    """
    q = normalize(query)
    if not q:
        return []
    phrases = [normalize(a or b) for a, b in _QUOTED.findall(query)]
    phrases = [p for p in phrases if len(p.split()) >= MIN_QUOTED_WORDS]
    padded_q = f" {q} "
    out = []
    for cid, title in titles.items():
        t = normalize(title)
        if not t:
            continue
        if any(f" {p} " in f" {t} " for p in phrases) or (
            len(t.split()) >= MIN_TITLE_WORDS and f" {t} " in padded_q
        ):
            out.append(cid)
    return out


class ContentSearchIndex:
    """In-memory copy of `content_vectors`, refreshed when the collection changes."""

    def __init__(self, store: ContentVectorStore, refresh_s: Optional[float] = None):
        self.store = store
        self.refresh_s = settings.content_vectors_refresh_s if refresh_s is None else refresh_s
        self._lock = threading.Lock()
        self._marker: Optional[tuple] = None
        self._checked_at = 0.0
        self._items: Dict[str, ContentVectors] = {}
        # Stacked vectors and, per row, the content it belongs to and its index text.
        self._matrix = np.zeros((0, 0), dtype=np.float32)
        self._row_owner: List[str] = []
        self._row_text: List[int] = []

    def refresh(self, force: bool = False) -> None:
        now = time.monotonic()
        if not force and self._marker is not None and now - self._checked_at < self.refresh_s:
            return
        with self._lock:
            if not force and self._marker is not None and now - self._checked_at < self.refresh_s:
                return
            marker = self.store.marker()
            self._checked_at = now
            if not force and marker == self._marker:
                return
            items = self.store.load_all()
            self._install(items)
            self._marker = marker
            logger.info(
                f"Content vectors loaded: contents={len(items)} rows={len(self._row_owner)}"
            )

    def _install(self, items: Sequence[ContentVectors]) -> None:
        blocks, owners, texts = [], [], []
        dims = {item.vectors.shape[1] for item in items if item.vectors.size}
        if len(dims) > 1:
            logger.error(f"Content vectors have mixed dimensions {dims}; reindex needed")
            items = [i for i in items if i.vectors.size and i.vectors.shape[1] == max(dims)]
        for item in items:
            if not item.vectors.size:
                continue
            blocks.append(item.vectors)
            owners.extend([item.content_id] * len(item.texts))
            texts.extend(range(len(item.texts)))
        self._items = {item.content_id: item for item in items}
        self._matrix = np.vstack(blocks) if blocks else np.zeros((0, 0), dtype=np.float32)
        self._row_owner = owners
        self._row_text = texts

    @property
    def size(self) -> int:
        return len(self._items)

    def search(
        self,
        query: str,
        allowed: Dict[str, bool],
        embed_query: EmbedQuery,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> List[Candidate]:
        """
        `allowed` maps content id -> locked, as sent by the backend. Nothing outside it
        is ever returned. Exact matches come first (score 1.0); the rest are filled
        from vector search.
        """
        top_k = top_k or settings.content_suggest_top_k
        threshold = settings.content_suggest_threshold if threshold is None else threshold
        self.refresh()
        items = {cid: item for cid, item in self._items.items() if cid in allowed}
        if not items or not (query or "").strip():
            return []

        results: List[Candidate] = []
        for cid in exact_matches(query, {cid: item.title for cid, item in items.items()}):
            results.append(
                Candidate(
                    cid,
                    items[cid].title,
                    1.0,
                    True,
                    allowed[cid],
                    "title",
                    items[cid].title,
                    items[cid].one_liner,
                )
            )
            if len(results) >= top_k:
                return results

        q = np.asarray(embed_query(query), dtype=np.float32)
        norm = float(np.linalg.norm(q))
        if norm == 0 or self._matrix.shape[1] != q.shape[0]:
            logger.warning("Content search skipped: empty query vector or dimension mismatch")
            return results
        scores = self._matrix @ (q / norm)

        best: Dict[str, tuple] = {}
        for row, owner in enumerate(self._row_owner):
            if owner not in items:
                continue
            score = float(scores[row])
            if owner not in best or score > best[owner][0]:
                best[owner] = (score, self._row_text[row])

        taken = {c.content_id for c in results}
        ranked = sorted(best.items(), key=lambda kv: kv[1][0], reverse=True)
        for cid, (score, text_index) in ranked:
            if len(results) >= top_k or score < threshold:
                break
            if cid in taken:
                continue
            text = items[cid].texts[text_index]
            results.append(
                Candidate(
                    cid,
                    items[cid].title,
                    score,
                    False,
                    allowed[cid],
                    text.kind,
                    text.text,
                    items[cid].one_liner,
                )
            )
        return results


_shared: Optional[ContentSearchIndex] = None
_shared_lock = threading.Lock()


def get_content_index() -> ContentSearchIndex:
    """Process-wide index over the app's Mongo database."""
    global _shared
    if _shared is None:
        with _shared_lock:
            if _shared is None:
                from app.mcp.db_connection import get_database

                _shared = ContentSearchIndex(ContentVectorStore(get_database()))
    return _shared
