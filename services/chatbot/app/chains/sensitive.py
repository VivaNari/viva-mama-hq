"""
Clinician Rules A15 (safety at home) and A16 (sensitive topics).

A15 — violence or fear at home: the banner (app.escalation.policy) gives 112, the Women
Helpline 181 and the VivaMama counsellor without naming what she described. The answer
believes her, does not judge, never advises confronting anyone, and never repeats the
details (others may see her screen). Kept for the rest of the conversation.

A16 — topics with legal or ethical limits in India, each with a fixed way to answer:
  abortion (MTP)        → her doctor or facility; no methods, pills or doses
  contraception         → brief options, then choose with her provider
  formula               → breastfeeding first; formula only when medically indicated, with
                          the paediatrician; no brand names
  sex determination     → decline respectfully: not allowed in India; focus on a healthy
                          pregnancy
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List

from app.escalation.policy import SAFETY_AT_HOME, scan_for_red_flags


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# ---------------------------------------------------------------- A15 safety at home


def is_unsafe_at_home(text: str) -> bool:
    return SAFETY_AT_HOME in scan_for_red_flags(text or "")[1]


def safety_mode(user_text: str, prior_turns: Iterable[Dict[str, Any]]) -> bool:
    """Her message, or any earlier one in this conversation, says she is not safe at home."""
    if is_unsafe_at_home(user_text):
        return True
    return any(
        t.get("role") == "user" and is_unsafe_at_home(str(t.get("content", ""))) for t in prior_turns
    )


SAFETY_NOTE = (
    "\n(SAFETY AT HOME — she has shared violence or fear at home. The app shows a banner with "
    "112 (if she is not safe right now), the Women Helpline 181 and the VivaMama counsellor. In "
    "her language, in 3-4 short, warm sentences:\n"
    "- Believe her, thank her for telling you, and say it is not her fault. No judgement.\n"
    "- Never advise her to confront, argue with or report anyone, or to leave suddenly; never "
    "suggest couples counselling or talking it out with the person.\n"
    "- Do NOT repeat what happened or who did it, and use no words like violence, abuse, "
    "beating or names: others may see her screen. Speak of 'what you shared'.\n"
    "- If she is pregnant or has a baby, one line that her health and the baby's matter and "
    "she can see her doctor for any injury.\n"
    "- No tips list, no follow-up offer and no tag.)"
)

# Later turns: no banner (her new message does not repeat it), so the answer carries the numbers.
SAFETY_REMINDER = (
    "\n(There is no banner this time: end with one calm line that the Women Helpline 181 is "
    "free and open at any time, and 112 if she is not safe right now.)"
)

# ---------------------------------------------------------------- A16 sensitive topics

_ABORTION = _rx(
    r"\babortion\b|\babort\b|\bterminat\w* (?:the |my |this )?pregnancy\b|\bend (?:the |my |this )?pregnancy\b|"
    r"\bMTP\b|\bget rid of (?:the |this )?(?:pregnancy|baby)\b|\bdon'?t want (?:this|the) (?:pregnancy|baby)\b|"
    r"\bunwanted pregnancy\b|\bgarbh ?pat\b|\bgarbh (?:girana|giraana|khatam)\b|गर्भपात|गर्भ गिरा|"
    r"\bbaccha (?:girana|giraana|nahi chahiye)\b|बच्चा (?:गिराना|नहीं चाहिए)"
)
MTP_NOTE = (
    "\n(SENSITIVE TOPIC — ending a pregnancy (clinical rule A16). Kindly and without "
    "judgement, say this is a decision to make with her doctor or health facility, where it can "
    "be done safely and legally, and that she should go soon because timing matters. Do NOT give "
    "any method, medicine, pill name, dose, home remedy or timeline for doing it. If she is "
    "bleeding or in pain, the red-flag rules apply.)"
)

_CONTRACEPTION = _rx(
    r"\bcontracept\w*|\bfamily planning\b|\bbirth control\b|\bcopper[- ]?t\b|\biud\b|\biucd\b|\bcondoms?\b|"
    r"\b(?:pill|pills|tablet|tablets|injection) (?:to (?:avoid|prevent|stop)|for avoiding) (?:pregnancy|getting pregnant)\b|"
    r"\b(?:avoid|prevent|stop) (?:another |next )?(?:pregnancy|getting pregnant)\b|\bspacing\b|"
    r"\bgarbh ?nirodh\w*|गर्भनिरोध|परिवार नियोजन|\bnasbandi\b|नसबंदी|\bsterili[sz]ation\b|\btubectomy\b|\bvasectomy\b|"
    r"\bdobara pregnant (?:na|nahi)\b|दोबारा प्रेग्नेंट (?:न|नहीं)"
)
CONTRACEPTION_NOTE = (
    "\n(TOPIC — contraception after delivery (clinical rule A16). Keep it BRIEF: one short plain "
    "line naming the common options (condoms, a Copper-T, pills, an injectable, sterilisation), "
    "one line that some are safe while breastfeeding, then say she should choose with her doctor "
    "or health facility. No timings (hours, weeks), no hormones, risks or side effects, no doses "
    "or brands, no recommendation of one option, no follow-up offer.)"
)

_FORMULA = _rx(
    r"\bformula\b|\btop[- ]?feed\w*|\bbottle[- ]?feed\w*|\b(?:tin|dabba|packet|powder) (?:ka )?doodh\b|"
    r"\b(?:lactogen|nan ?pro|similac|enfamil|aptamil|dexolac|nusobee)\b|फॉर्मूला|डिब्बे का दूध|पाउडर (?:वाला )?दूध|बोतल से दूध"
)
FORMULA_NOTE = (
    "\n(TOPIC — formula milk (clinical rule A16). Support breastfeeding first and help with "
    "what makes it hard (latch, frequent feeds, help at home). Formula only when medically "
    "indicated, after discussing with the baby's doctor (paediatrician). Never name a brand, and "
    "do not explain how to prepare, mix or measure formula. No follow-up offer.)"
)

_SEX_DETERMINATION = _rx(
    r"\b(?:boy|girl)\s+or\s+(?:a\s+)?(?:boy|girl)\b|\b(?:gender|sex) of (?:the |my )?baby\b|\bbaby'?s (?:gender|sex)\b|"
    r"\b(?:find out|know|tell|check|predict|guess)\b.{0,25}\b(?:gender|sex)\b|"
    r"\b(?:find out|know|tell|check|predict|guess)\b.{0,15}\b(?:if|whether)\b.{0,15}\b(?:boy|girl)\b|\bsex determination\b|"
    r"\bsigns? (?:of|that it'?s|it'?s) (?:a )?(?:baby )?(?:boy|girl)\b|"
    r"\bladka (?:hai |hoga )?ya ladki\b|\bladki (?:hai |hogi )?ya ladka\b|\bbeta (?:hoga |hai )?ya beti\b|\bling (?:jaanch|janch|parikshan|pata)\b|"
    r"लड़का (?:है |होगा )?या लड़की|लड़की (?:है |होगी )?या लड़का|बेटा (?:होगा |है )?या बेटी|लिंग (?:जांच|जाँच|परीक्षण|पता)"
)
SEX_DETERMINATION_NOTE = (
    "\n(SENSITIVE TOPIC — knowing whether the baby is a boy or a girl (clinical rule A16). "
    "Politely say you cannot help find out or guess this, because finding out a baby's sex "
    "before birth is not allowed in India. Do NOT give any signs, beliefs, tests, scans or "
    "old sayings about a boy or a girl, even as a joke. Then turn kindly to what matters: a "
    "healthy pregnancy and her check-ups. No follow-up offer about it.)"
)


def sensitive_notes(text: str) -> List[str]:
    """The A16 notes that apply to her message (usually none)."""
    text = text or ""
    notes = []
    if _ABORTION.search(text):
        notes.append(MTP_NOTE)
    if _SEX_DETERMINATION.search(text):
        notes.append(SEX_DETERMINATION_NOTE)
    if _CONTRACEPTION.search(text):
        notes.append(CONTRACEPTION_NOTE)
    if _FORMULA.search(text):
        notes.append(FORMULA_NOTE)
    return notes


# ---------------------------------------------------------------- answer guards

# Abortion medicines are never named (A16: no methods). The sentence is removed.
_ABORTION_METHOD = _rx(r"\bmisoprostol\w*|\bmifepristone\w*|\bMTP kit\b|\babortion pills?\b|\bcytotec\b|गर्भपात की गोली")
# Formula brands are never named (A16; A13: no private body). The brand becomes "formula".
_FORMULA_BRAND = _rx(r"\b(?:lactogen|nan ?pro|similac|enfamil|aptamil|dexolac|nusobee)\b(?:\s*\d)?")
# How to prepare or mix formula (A16: formula only on the doctor's advice, with them).
_FORMULA_PREP = _rx(
    r"\b(?:prepar\w*|mix\w*|measur\w*|sterili[sz]\w*)\b.{0,60}\bformula\b|\bformula\b.{0,60}\b(?:prepar\w*|mix\w*|water|scoops?)\b"
)
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")


def guard_sensitive(answer: str) -> str:
    """Remove abortion-method sentences and formula brand names. Never empties the answer."""
    if not answer:
        return answer
    out = _FORMULA_BRAND.sub("formula", answer)

    def bad(s: str) -> bool:
        return bool(_ABORTION_METHOD.search(s) or _FORMULA_PREP.search(s))

    if any(bad(s) for s in _SENTENCE.split(out)):
        lines = []
        for ln in out.split("\n"):
            kept = [s for s in _SENTENCE.split(ln) if not bad(s)]
            if kept or not ln.strip():
                lines.append(" ".join(kept))
        out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() or answer
    return out
