"""
Clinician Rule A6: feeding concerns without danger signs.

A latch score needs someone to watch a feed, so Viva never scores or judges the latch.
It asks about (or explains) the self-report signs of effective feeding, gives positioning
tips, and suggests noting feeds and wet nappies for 2-3 days, then a lactation professional
(private care) or the frontline worker at the next contact (public care).

Danger signs (baby not feeding, feeding poorly, few wet nappies, not gaining weight) are
Clinician Rules A4 / A14 in app.escalation.clinical_rules: they escalate to TODAY or NOW
and this note is not added.
"""

from __future__ import annotations

import re
from typing import Optional, Tuple

from app.escalation.clinical_rules import children_from_profile_text, stage_from_profile_text


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


_FEEDING_CONCERN = _rx(
    r"\blatch\w*|\bunlatch\w*|\bfeeding position\w*|\bhow to (?:hold|position)\b.{0,20}\b(?:baby|feed)\b|"
    r"\bsore nipples?\b|\bnipples? (?:hurt|pain|crack\w*|sore)\b|\bcracked nipples?\b|\bpainful (?:feeds?|feeding|breastfeeding)\b|"
    r"\b(?:getting|having|drinking) enough (?:breast ?)?milk\b|\benough (?:breast ?)?milk\b|\bnot enough (?:breast ?)?milk\b|"
    r"\blow (?:milk )?supply\b|\bfeeding (?:properly|correctly|right)\b|\bhow (?:often|many times) (?:should i|to|do i) (?:breast)?feed\b|"
    r"\bhungry after (?:a )?feeds?\b|\bkeeps crying after (?:a )?feeds?\b|\bfalls asleep (?:while|during) (?:feeding|feeds)\b|"
    r"\bdoodh (?:poora |pura |kam |nahi |nhi )+(?:aata|aa raha|hota|ho raha|mil raha|milta)\b|\bdoodh theek se\b|\bdoodh (?:kaise|sahi) pila\w*|"
    r"\bpet (?:nahi )?bhar\w*|\bnipple me dard\b|"
    r"दूध (?:(?:पूरा|कम|नहीं) )+(?:आता|आ रहा|होता|हो रहा|मिल रहा|मिलता)|दूध नहीं होता|दूध (?:कैसे|सही) पिला|पेट (?:नहीं )?भर|"
    r"निप्पल (?:में )?दर्द|लैच|स्तनपान (?:कैसे|सही)"
)


def is_feeding_concern(text: str) -> bool:
    return bool(_FEEDING_CONCERN.search(text or ""))


NEWBORN_SIGNS_MAX_DAYS = 42  # wet-nappy counts and yellow stools are newborn signs

_BASE = (
    "\n(FEEDING CONCERN — clinical rule A6. You cannot see a feed, so never score, rate or judge "
    "her latch and never say it is fine or wrong. Instead:\n"
    "- Ask, in one short line, about the signs of good feeding, or list them so she can check: "
    "{signs}.\n"
    "- Give 2-3 positioning tips: baby's tummy against hers, nose level with the nipple, wait for "
    "a wide-open mouth, bring the baby to the breast (chin first, more of the dark area below "
    "the nipple in the mouth); if it hurts, break the suction with a clean finger and try again.\n"
    "- If none of the warning signs (not feeding, very few wet nappies, not gaining weight, "
    "very sleepy) are there: suggest she notes feeds and wet nappies for 2-3 days, then {who}.\n"
    "- No latch score, no herbs unless she asks, no formula advice.)"
)
_SIGNS_NEWBORN = (
    "8-12 feeds in 24 hours, swallowing she can hear, breasts softer after a feed, baby settled "
    "after feeds, 6 or more wet nappies a day after day 5 and yellow stools, and weight gain at "
    "check-ups"
)
_SIGNS_OLDER = (
    "frequent feeds on demand, swallowing she can hear, breasts softer after a feed, baby settled "
    "and active, wet nappies through the day, and steady weight gain at check-ups"
)
_WHO_PUBLIC = "shows them to her ASHA or ANM at the next visit, or at her health facility"
_WHO_PRIVATE = "talks to a lactation expert (VivaMama has one in Experts) or her baby's doctor"
_WHO_UNKNOWN = "talks to a lactation expert (VivaMama has one in Experts) or her ASHA or health facility"


def _youngest_age_days(profile_context: str) -> Optional[int]:
    ages = [a for _, a in children_from_profile_text(profile_context) if a is not None]
    return min(ages) if ages else None


def feeding_note(
    text: str,
    profile_context: str,
    her_care: Tuple[Optional[str], Optional[str]] = (None, None),
) -> Optional[str]:
    """The A6 note for a feeding concern about a baby she has; None otherwise."""
    if not is_feeding_concern(text):
        return None
    stage, week = stage_from_profile_text(profile_context)
    children = children_from_profile_text(profile_context)
    if stage != "postpartum" and not children:
        return None  # pregnant with no baby yet: preparation, not this rule
    age = _youngest_age_days(profile_context)
    if age is None and stage == "postpartum" and week is not None:
        age = (week - 1) * 7
    signs = _SIGNS_NEWBORN if age is None or age <= NEWBORN_SIGNS_MAX_DAYS else _SIGNS_OLDER
    model = (her_care or (None, None))[0] or ""
    if model.startswith("public"):
        who = _WHO_PUBLIC
    elif model.startswith("private"):
        who = _WHO_PRIVATE
    else:
        who = _WHO_UNKNOWN
    return _BASE.format(signs=signs, who=who)
