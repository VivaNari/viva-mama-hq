"""
BUG-027: a baby or child with fever, and she has not said how high it is.

The client: the child-fever answer was a long list of tips and never asked the one thing
that decides what to do, "have you checked the temperature with a thermometer?". When her
message is about her child's fever and has no reading, the prompt tells the model to ask
for it first, give the doctor line for the child's age and 1-2 things to do now, and hold
the tips until she answers.

Not for a fever she describes as a habit ("tike ke baad bukhar aa jata hai", BUG-036) and
not when the clinical rules already say go to hospital now.
"""

from __future__ import annotations

import re
from typing import Optional

from app.escalation.clinical_rules import (
    NOW,
    child_age_for_message,
    children_from_profile_text,
    fever_now,
    message_about_child,
    stage_from_profile_text,
)

# A reading she already gave: "102", "101.5 F", "38.5°C", "38 degree", "thermometer se 100".
_READING = re.compile(
    r"\b(?:9[6-9]|10[0-7])(?:\.\d)?\b|\b3[5-9](?:\.\d)?\s*(?:°|c\b|degrees?|डिग्री)|°|"
    r"\bdegrees?\b|डिग्री|thermometer|थर्मामीटर|\btemp(?:erature)?\s+(?:is|was|hai|tha)\b|"
    # A number next to the word temperature: "temperature 38.5 hai", "तापमान 101".
    r"\btemp\w*\D{0,12}\d|तापमान\D{0,12}\d|\b3[5-9]\.\d\b",
    re.IGNORECASE,
)

UNDER_3_MONTHS_DAYS = 90

_ASK = (
    "\n(BABY FEVER, NO TEMPERATURE GIVEN — before any tips, ask her in ONE short line whether "
    "she has checked the child's temperature with a thermometer and what it showed (under the "
    "arm is fine). {age_line}Then give only 1-2 things to do now (keep feeding; light clothing). "
    "No long list of tips until she replies, and no follow-up offer.)"
)
_AGE_UNDER_3M = (
    "The baby is under 3 months: say that at this age any fever (100.4°F / 38°C or more) "
    "needs a doctor today. "
)
_AGE_OLDER = (
    "Say she should take the child to a doctor today if it is 102°F (39°C) or more, or the "
    "child feeds much less, is very sleepy, breathes fast, or has a rash or fits. "
)
_AGE_UNKNOWN = (
    "Say that a baby under 3 months with any fever (100.4°F / 38°C or more), or any child "
    "with 102°F (39°C) or more, very sleepy, feeding much less or breathing fast, needs a "
    "doctor today. "
)


def child_fever_note(text: str, profile_context: str, clinical_level: Optional[str]) -> Optional[str]:
    """The prompt note, or None when it does not apply."""
    text = text or ""
    if clinical_level == NOW or not fever_now(text) or _READING.search(text):
        return None
    stage, week = stage_from_profile_text(profile_context)
    children = children_from_profile_text(profile_context)
    if not message_about_child(text, children, stage):
        return None
    if clinical_level:
        # The clinical note already says when to see a doctor: not said twice.
        age_line = ""
    else:
        age = child_age_for_message(text, children, stage, week)
        if age is None:
            age_line = _AGE_UNKNOWN
        elif age < UNDER_3_MONTHS_DAYS:
            age_line = _AGE_UNDER_3M
        else:
            age_line = _AGE_OLDER
    return _ASK.format(age_line=age_line)
