"""
When the log reader fails (a Vertex 429 or a timeout), read the two values that can
need a doctor straight from her words: blood pressure and haemoglobin (tracker 6.4).

Without this, "my bp is 148/96" during a 429 went to a general AI answer instead of
the fixed Test Readings step (rest and recheck, or see a doctor). Only clear patterns
are read; anything unsure is left to the normal answer, as before.
"""

from __future__ import annotations

import re
from typing import List, Optional

from app.actions.schemas import ExtractedLog, ExtractionResult

_BP_WORD = re.compile(r"\bb\.?\s?p\b|blood\s*pressure|pressure|बीपी|बी\.?\s?पी|रक्तचाप|ब्लड\s*प्रेशर", re.I)
_BP = re.compile(r"(?<![\d./])(\d{2,3})\s*(?:/|\bover\b|बटा)\s*(\d{2,3})(?![\d./])", re.I)
_HB = re.compile(
    r"(?:\bhb\b|\bhgb\b|ha?emoglobin|हीमोग्लोबिन|हिमोग्लोबिन|एचबी)\D{0,15}?(\d{1,2}(?:\.\d{1,2})?)",
    re.I,
)
_QUESTION = re.compile(
    r"\?|\b(is (it|that|this)|should|what|why|how|normal|safe|dangerous|kya|kyu|kaise)\b|क्या|क्यों|कैसे",
    re.I,
)
_HERS = re.compile(
    r"\b(my|mine|i|i'm|i am|mera|meri|mere|mujhe|aaj|today|abhi|now|just)\b|मेरा|मेरी|मेरे|मुझे|आज|अभी",
    re.I,
)
_PAST = re.compile(r"\b(yesterday|last (week|night|month)|kal raat)\b|कल रात|पिछले हफ़्ते|पिछले हफ्ते", re.I)


def _plausible_bp(s: int, d: int) -> bool:
    return 70 <= s <= 260 and 40 <= d <= 160 and s > d


def fallback_extract(text: str) -> Optional[ExtractionResult]:
    """BP and Hb she reports, read without the model; None when there is nothing clear."""
    logs: List[ExtractedLog] = []
    has_bp_word = bool(_BP_WORD.search(text))
    for m in _BP.finditer(text):
        s, d = int(m.group(1)), int(m.group(2))
        # Without the word "BP", only a clear reading (a recheck reply like "138/88 and
        # 136/86"); a date such as 12/10 is never one.
        if _plausible_bp(s, d) and (has_bp_word or s >= 90):
            logs.append(ExtractedLog(kind="bp", systolic=s, diastolic=d))
    for m in _HB.finditer(text):
        v = float(m.group(1))
        if 3.0 <= v <= 20.0:
            logs.append(ExtractedLog(kind="hb", value=v))
            break
    if not logs:
        return None
    has_question = bool(_QUESTION.search(text))
    # "Is 140/90 high?" asks about a value; it is not hers to log.
    if has_question and not _HERS.search(text):
        return None
    return ExtractionResult(logs=logs, has_question=has_question, past_day=bool(_PAST.search(text)))


__all__ = ["fallback_extract"]
