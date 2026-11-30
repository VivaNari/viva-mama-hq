"""
Content vectors: what is embedded for each approved content, and where it is kept.

Each approved search profile becomes a handful of bge-m3 vectors, stored in Mongo
`content_vectors` (one document per content) so a new instance loads them instead of
re-embedding:

- "profile":  title + one-liner + summary
- "keywords": title + English, Hindi and Hinglish keywords
- "question": one per example question (en / hi / hinglish)

A content's score for a query is its best-matching vector, so a Hinglish question can
match a Hinglish example even when the summary is English.

Only APPROVED profiles are indexed. Whether the content changed after approval, and
whether this user may see it, is decided by the backend, which sends the allowed ids
with each request.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np
from app.settings import settings
from bson import Binary, ObjectId

logger = logging.getLogger(__name__)

APPROVED = "APPROVED"

# Bumped when what a vector document stores changes, so a full reindex rewrites
# documents written by an older version. 2: adds the one-liner shown to the model.
INDEX_VERSION = 2

EmbedDocuments = Callable[[List[str]], List[List[float]]]


@dataclass
class IndexText:
    kind: str  # profile | keywords | question
    text: str
    language: Optional[str] = None


@dataclass
class ContentVectors:
    content_id: str
    title: str
    revision: int
    texts: List[IndexText]
    vectors: np.ndarray  # (len(texts), dim) float32, unit length
    model: str = ""
    one_liner: str = ""


def index_texts(title: str, profile: Dict[str, Any]) -> List[IndexText]:
    """The texts embedded for one approved profile, in a fixed order."""
    title = " ".join((title or "").split())
    texts: List[IndexText] = []

    body = " ".join(
        part for part in (title, profile.get("oneLiner", ""), profile.get("summary", "")) if part
    ).strip()
    if body:
        texts.append(IndexText("profile", body))

    keywords = [
        k
        for k in (profile.get("keywordsEn") or []) + (profile.get("keywordsHi") or [])
        if k and k.strip()
    ]
    if keywords:
        texts.append(IndexText("keywords", f"{title}: {', '.join(keywords)}"))

    seen = set()
    for q in profile.get("exampleQuestions") or []:
        text = " ".join((q.get("text") or "").split())
        if text and text.casefold() not in seen:
            seen.add(text.casefold())
            texts.append(IndexText("question", text, q.get("language")))
    return texts


def _to_binary(vectors: np.ndarray) -> Binary:
    return Binary(np.ascontiguousarray(vectors, dtype=np.float32).tobytes())


def _from_binary(data: bytes, rows: int) -> np.ndarray:
    vectors = np.frombuffer(data, dtype=np.float32)
    return vectors.reshape(rows, -1) if rows else vectors.reshape(0, 0)


def _unit(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (vectors / norms).astype(np.float32)


def build_vectors(
    content_id: str,
    title: str,
    profile: Dict[str, Any],
    embed_documents: EmbedDocuments,
) -> Optional[ContentVectors]:
    texts = index_texts(title, profile)
    if not texts:
        return None
    raw = np.asarray(embed_documents([t.text for t in texts]), dtype=np.float32)
    return ContentVectors(
        content_id=content_id,
        title=title,
        revision=int(profile.get("revision") or 0),
        texts=texts,
        # bge-m3 is already normalised; re-normalising keeps cosine == dot for any model.
        vectors=_unit(raw),
        model=settings.embeddings_model,
        one_liner=" ".join((profile.get("oneLiner") or "").split()),
    )


class ContentVectorStore:
    """Reads profiles and titles, and reads/writes `content_vectors`."""

    def __init__(self, db: Any):
        self.db = db

    @property
    def vectors(self):
        return self.db["content_vectors"]

    def marker(self) -> tuple:
        """Changes whenever a vector document is added, replaced or removed."""
        latest = self.vectors.find_one({}, {"updatedAt": 1}, sort=[("updatedAt", -1)])
        return (self.vectors.count_documents({}), latest and latest.get("updatedAt"))

    def load_all(self) -> List[ContentVectors]:
        out: List[ContentVectors] = []
        for doc in self.vectors.find({}):
            if doc.get("model") != settings.embeddings_model:
                # Vectors from another model are not comparable with this query vector.
                continue
            texts = [IndexText(**t) for t in doc.get("texts", [])]
            out.append(
                ContentVectors(
                    content_id=str(doc["_id"]),
                    title=doc.get("title", ""),
                    revision=int(doc.get("revision") or 0),
                    texts=texts,
                    vectors=_from_binary(doc["vectors"], len(texts)),
                    model=doc.get("model", ""),
                    one_liner=doc.get("oneLiner", ""),
                )
            )
        return out

    def approved_profiles(self, content_id: Optional[str] = None) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {"status": APPROVED}
        if content_id:
            query["contentId"] = ObjectId(content_id)
        return list(self.db["content_search_profiles"].find(query))

    def titles(self, content_ids: Sequence[Any]) -> Dict[str, str]:
        docs = self.db["contents"].find({"_id": {"$in": list(content_ids)}}, {"featuredTitle": 1})
        return {str(d["_id"]): d.get("featuredTitle", "") for d in docs}

    def indexed_revisions(self) -> Dict[str, tuple]:
        return {
            str(d["_id"]): (d.get("revision"), d.get("model"), d.get("version"))
            for d in self.vectors.find({}, {"revision": 1, "model": 1, "version": 1})
        }

    def save(self, item: ContentVectors) -> None:
        self.vectors.replace_one(
            {"_id": ObjectId(item.content_id)},
            {
                "_id": ObjectId(item.content_id),
                "title": item.title,
                "oneLiner": item.one_liner,
                "revision": item.revision,
                "version": INDEX_VERSION,
                "model": item.model,
                "dim": int(item.vectors.shape[1]),
                "texts": [t.__dict__ for t in item.texts],
                "vectors": _to_binary(item.vectors),
                "updatedAt": datetime.now(timezone.utc),
            },
            upsert=True,
        )

    def delete(self, content_ids: Sequence[str]) -> int:
        if not content_ids:
            return 0
        result = self.vectors.delete_many({"_id": {"$in": [ObjectId(i) for i in content_ids]}})
        return result.deleted_count


def reindex(
    store: ContentVectorStore,
    embed_documents: EmbedDocuments,
    content_id: Optional[str] = None,
) -> Dict[str, int]:
    """
    Bring `content_vectors` in line with the approved profiles.

    With `content_id`: index that content if its profile is approved, otherwise remove
    its vectors (an edited profile goes back to DRAFT and must stop being suggested).
    Without: index every approved profile whose vectors are missing or out of date,
    and remove vectors whose profile is no longer approved.
    """
    profiles = store.approved_profiles(content_id)
    titles = store.titles([p["contentId"] for p in profiles])
    indexed = store.indexed_revisions()
    approved_ids = {str(p["contentId"]) for p in profiles}

    stale = [
        i for i in ([content_id] if content_id else list(indexed)) if i and i not in approved_ids
    ]
    removed = store.delete(stale)

    embedded = 0
    for profile in profiles:
        cid = str(profile["contentId"])
        current = (int(profile.get("revision") or 0), settings.embeddings_model, INDEX_VERSION)
        if not content_id and indexed.get(cid) == current:
            continue
        item = build_vectors(cid, titles.get(cid, ""), profile, embed_documents)
        if item is None:
            removed += store.delete([cid])
            continue
        store.save(item)
        embedded += 1

    logger.info(f"Content vectors reindexed: embedded={embedded} removed={removed}")
    return {"embedded": embedded, "removed": removed, "approved": len(approved_ids)}
