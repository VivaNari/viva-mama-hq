"""
BUG-028: what Viva knows about the mood check outside the check itself.

1. Her latest saved result (tool, score, what it meant, date) goes into her profile, so
   she can ask "what was my mood check result?" and Viva can match its support to it.
2. When she asks about the mood check, the questions and how they are scored are added
   to the prompt, so Viva can explain them ("what does question 3 mean?").

Her answers to each question are not stored (only the totals), so they are not here.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.screening.instruments import CUTOFFS, EPDS, PHQ2

# What each saved outcome means, for the model (never shown to her as is).
_OUTCOME_MEANING = {
    "support": "low score, no sign of depression; general support was given",
    "watch": "borderline score; she was advised to keep an eye on her mood and check again in 2 weeks",
    "refer": "high score; she was advised to talk to someone today (her doctor or a counsellor)",
    "refer_anxiety": "high score with a lot of worry; she was advised to talk to someone today",
    "self_harm": "she reported thoughts of harming herself; crisis support (Tele-MANAS 14416) was shown",
}

_MAX = {"PHQ-2": 6, "EPDS": 30}


def _when(item: Dict[str, Any]) -> Optional[str]:
    when = item.get("completed_at")
    if isinstance(when, datetime):
        return when.date().isoformat()
    if isinstance(when, str) and len(when) >= 10:
        return when[:10]
    return None


def latest_result(screenings: Any) -> Optional[Dict[str, Any]]:
    """Her most recent saved mood check, with its date, or None."""
    dated = [
        (d, item)
        for item in (screenings or [])
        if isinstance(item, dict) and (d := _when(item))
    ]
    if not dated:
        return None
    d, item = max(dated, key=lambda x: x[0])
    return {**item, "date": d}


def result_line(result: Optional[Dict[str, Any]]) -> str:
    """The profile line for her latest result. Keeps the 'last completed on' date that
    the two-week wait reads (flow.checked_recently)."""
    if not result:
        return ""
    tool = result.get("tool") or "mood check"
    line = f"Mood check: last completed on {result['date']}"
    score = result.get("score")
    if isinstance(score, (int, float)):
        line += f" ({tool}, score {int(score)} of {_MAX.get(tool, '?')}"
        meaning = _OUTCOME_MEANING.get(result.get("outcome") or "")
        line += f": {meaning})" if meaning else ")"
        phq2 = result.get("phq2_score")
        if tool == "EPDS" and isinstance(phq2, (int, float)):
            line += f", after PHQ-2 score {int(phq2)} of 6"
    return (
        line + ". Mention it only if she asks about her mood check or her mood; "
        "never call it a diagnosis."
    )


# She is asking about the questionnaire itself, not just feeling low.
_ASKS_ABOUT_CHECK = re.compile(
    r"\b(mood\s*check|mood\s*test|mood\s*questions?|epds|phq|questionnaire|screening|"
    r"(my|the|meri|mera)\s+(mood\s+)?(score|result)|question\s*(no\.?\s*)?\d+|sawal\s*\d+|"
    r"why\s+(did|do)\s+you\s+ask)\b"
    r"|मूड\s*(चेक|जांच|जाँच)|प्रश्नावली|स्कोर|सवाल\s*\d+",
    re.IGNORECASE,
)


def asks_about_check(text: str) -> bool:
    return bool(_ASKS_ABOUT_CHECK.search(text or ""))


def _questions(inst_by_lang: Dict[str, Any]) -> List[str]:
    inst = inst_by_lang["en"]
    return [f"  {i}. {item.text}" for i, item in enumerate(inst.items, 1)]


def knowledge_note() -> str:
    """The mood check questions and scoring, for when she asks about them."""
    cut = CUTOFFS["en"]
    return (
        "\n(MOOD CHECK KNOWLEDGE: she is asking about the app's mood check. Use this to "
        "explain it simply and kindly; do not re-run it in your answer, and never diagnose.\n"
        "It has two parts. First the PHQ-2: 2 questions about the past 2 weeks, each scored "
        "0-3 (Not at all / Several days / More than half the days / Nearly every day), "
        f"total 0-6. A score of {cut['phq2_positive']} or more leads to the EPDS:\n"
        + "\n".join(_questions(PHQ2))
        + "\nThen the EPDS (Edinburgh Postnatal Depression Scale): 10 questions about the "
        "past 7 days, each scored 0-3, total 0-30. Questions 3-5 are about worry and "
        "anxiety; question 10 asks about thoughts of self-harm:\n"
        + "\n".join(_questions(EPDS))
        + f"\nEPDS {cut['epds_refer']} or more: advised to talk to a doctor or counsellor. "
        f"{cut['epds_watch']}-{cut['epds_refer'] - 1}: keep an eye on it, check again in 2 "
        f"weeks. Anxiety part (questions 3-5) {cut['epds_anxiety']} or more: advised to talk "
        "to someone about the worry. Any answer above 0 on question 10: crisis support is shown.\n"
        "Her own latest result, if any, is in her profile. Her answers to each question are "
        "not saved, so if she asks what she answered, say you only have the total.)"
    )
