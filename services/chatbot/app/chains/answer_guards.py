"""
Deterministic answer guards for rules the model keeps breaking when the retrieved
knowledge-base text says otherwise (client review sheet, step 3).

The prompt states each rule; these guards enforce the parts that can be checked
mechanically, so one retrieved chunk ("liver is a source of folate", a "[5]"
citation marker) cannot undo it.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional

# ---------------------------------------------------------------- citation markers

# "[5]", "[6, 9]", "[3-4]" copied from the numbered context blocks. Never "[[FOLLOWUP"
# or "[[SUGGEST" tags (those are removed earlier) and never text in brackets.
_CITATION = re.compile(r"[ \t]*\[\d{1,3}(?:\s*[,–-]\s*\d{1,3})*\]")


def strip_citation_markers(answer: str) -> str:
    return _CITATION.sub("", answer) if answer else answer


# Any machine tag still left once [[FOLLOWUP]] and [[SUGGEST]] are parsed: the model
# sometimes invents its own ("[[ASK FIRST: which child]]").
_STRAY_TAG = re.compile(r"[ \t]*\[\[[^\[\]\n]{0,200}\]\][ \t]*")


def strip_stray_tags(answer: str) -> str:
    if not answer:
        return answer
    out = _STRAY_TAG.sub("", answer)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


# ---------------------------------------------------------------- counsellor name

# "Perinatal counsellors" are now "VivaMama counsellors" (review row 9, guardrail 11).
# The knowledge base still uses the old name, so the answer is corrected here.
_OLD_COUNSELLOR = [
    (re.compile(r"\bperinatal (counsell?or)(s?)\b", re.I), r"VivaMama counsellor\2"),
    (re.compile(r"पेरिनेटल\s+(?:काउंसलर|काउन्सलर|परामर्शदाता)"), "VivaMama काउंसलर"),
    (re.compile(r"\bperinatal (?:kaunsalar|counselor)\b", re.I), "VivaMama counsellor"),
]


def rename_old_counsellor(answer: str) -> str:
    for rx, new in _OLD_COUNSELLOR:
        answer = rx.sub(new, answer or "")
    return answer


# ---------------------------------------------------------------- "know more" offers

# An offer to read or learn more, which the client asked us to stop (review rows 5,
# 11). Offers of a concrete action ("Shall I make a one-day meal plan?") are fine.
_KNOW_MORE = re.compile(
    r"would you like to (?:know|learn|hear|read) more|want to know more|"
    r"would you like me to (?:tell|explain|share) (?:you )?more|"
    r"shall i (?:tell|explain|share) (?:you )?(?:some )?more|"
    r"जानना चाहेंगी|जानना चाहेंगे|जानना चाहती हैं|जानना चाहोगी|और जानकारी चाहिए|"
    r"(?:aur|or) (?:jaan|jaana|jaanna)|jaanna chahengi|janna chahengi",
    re.I,
)


def is_know_more_offer(line: str) -> bool:
    return bool(_KNOW_MORE.search(line or ""))


# ---------------------------------------------------------------- meat before diet type

# Her diet type is not stored. Until she says she eats meat, fish or eggs, a list
# item recommending them is dropped (review rows 2-3, 5: "liver" for a vegetarian).
_MEAT = re.compile(
    r"\b(?:meat|fish|chicken|mutton|liver|eggs?|seafood|prawns?|beef|pork|non[- ]?veg\w*)\b|"
    r"मांस|मछली|चिकन|मटन|कलेजी|लीवर|अंडा|अंडे|अण्डा|नॉन[- ]?वेज|मांसाहारी|"
    r"\b(?:machhli|machli|anda|ande|gosht|murga)\b",
    re.I,
)
# A line warning her off something is safety advice, not a recommendation.
_AVOID = re.compile(
    r"\bavoid|\bdon'?t\b|\bdo not\b|\bnever\b|\braw\b|undercooked|\blimit\b|"
    r"बचें|न खाएं|ना खाएं|नहीं खाना|मत खाएं|कच्च",
    re.I,
)
_BULLET = re.compile(r"^\s*(?:[*•\-]|\d+[.)])\s+")


# ---------------------------------------------------------------- medicine doses

# Doses stay with her doctor (review row 4, guardrail 6). Medicine units only: "500 ml
# of water" or "300 kcal" are not doses.
_DOSE_UNIT = (
    r"(?:mg|mcg|µg|μg|iu|milligrams?|micrograms?|मिलीग्राम|माइक्रोग्राम|एमजी|एमसीजी)"
)
_DOSE = re.compile(
    rf"\d+(?:[.,]\d+)?\s*(?:-|–|to|से)?\s*(?:\d+(?:[.,]\d+)?\s*)?{_DOSE_UNIT}"
    r"(?:\s*(?:/|per|a|प्रति)\s*(?:day|दिन|daily))?\b",
    re.I,
)
_DOSE_PAREN = re.compile(rf"\s*\([^()\n]*\d\s*{_DOSE_UNIT}[^()\n]*\)", re.I)
def strip_doses(answer: str) -> str:
    """
    Remove medicine and supplement doses: a bracketed dose is dropped, a list item
    built around one is dropped (unless it is the only one), and any dose left in a
    sentence is removed.
    """
    if not answer or not _DOSE.search(answer):
        return answer
    out = _DOSE_PAREN.sub("", answer)
    lines = out.split("\n")
    bullets = [i for i, ln in enumerate(lines) if _BULLET.match(ln)]
    drop = {i for i in bullets if _DOSE.search(lines[i])}
    if drop and len(drop) < len(bullets):
        lines = [ln for i, ln in enumerate(lines) if i not in drop]
    # A dose left inside a sentence is removed: "Take 60 mg iron daily" -> "Take iron
    # daily". The prompt already tells her to take the dose her doctor gave.
    return "\n".join(re.sub(r"\s{2,}", " ", _DOSE.sub("", ln)) if _DOSE.search(ln) else ln for ln in lines)



def mentions_meat(text: str) -> bool:
    return bool(_MEAT.search(text or ""))


def drop_unrequested_meat(answer: str, user_texts: Iterable[str]) -> str:
    """
    Remove list items recommending meat, fish or eggs when she has not mentioned
    them in this conversation. Lines that are not list items, and lines that warn
    against something, are kept. Never removes every list item.
    """
    if not answer or any(mentions_meat(t) for t in user_texts):
        return answer
    lines = answer.split("\n")
    bullets = [i for i, ln in enumerate(lines) if _BULLET.match(ln)]
    drop = {
        i for i in bullets if _MEAT.search(lines[i]) and not _AVOID.search(lines[i])
    }
    if not drop or len(drop) == len(bullets):
        return answer
    return "\n".join(ln for i, ln in enumerate(lines) if i not in drop)


# ---------------------------------------------------------------- which child

# The sentence get_user_profile_tool._child_guidance adds when "my baby" is ambiguous.
_WHICH_CHILD_GUIDANCE = "ask which one before child-specific advice"
_CHILD_WORD = re.compile(
    r"\b(?:baby|babies|child|kid|son|daughter|baccha|bachcha|bachha|bacche|bachche|bachhe|"
    r"bachi|bacchi)\b|बच्चा|बच्चे|बच्ची|बेबी|शिशु|बेटा|बेटी",
    re.I,
)
# Words that already say which one: her age for the child, or the pregnancy.
_DISAMBIGUATES = re.compile(
    r"\d+\s*(?:months?|mahine|महीन|years?|saal|साल|weeks? old|din|दिन)|"
    r"\bkick|movement|womb|unborn|in my (?:belly|tummy|stomach)|ultrasound|scan|heartbeat|"
    r"pet me|pet mein|पेट में|गर्भ|हलचल|लात|धड़कन|अल्ट्रासाउंड|"
    r"\b(?:elder|older|first|second|other|toddler|newborn)\b|दूसरा|दूसरे|पहला|पहले बच्चे|बड़ा|बड़े",
    re.I,
)
_CHILD_NAMES = re.compile(r"Her bab(?:y|ies): (.*)")


def _child_names(profile_context: str) -> list:
    m = _CHILD_NAMES.search(profile_context or "")
    if not m:
        return []
    names = []
    for part in m.group(1).split(";"):
        name = part.split(",")[0].split("(")[0].strip().rstrip(".")
        if name and name.lower() != "unnamed baby":
            names.append(name)
    return names


def which_child_note(profile_context: str, user_text: str) -> Optional[str]:
    """
    Prompt note when she is pregnant and has a child (or has several children) and
    her message could be about either (review row 12: "मेरे बच्चे का दूध नहीं
    होता है पूरा" was answered about her 9-month-old).
    """
    if _WHICH_CHILD_GUIDANCE not in (profile_context or ""):
        return None
    text = user_text or ""
    if not _CHILD_WORD.search(text) or _DISAMBIGUATES.search(text):
        return None
    names = _child_names(profile_context)
    if any(re.search(rf"\b{re.escape(n)}\b", text, re.I) for n in names):
        return None
    pregnant = "is pregnant and also has a child" in profile_context
    named = " or ".join(names) if names else "her child"
    options = (
        f"{named}, or the baby she is expecting" if pregnant else f"which of her children ({named})"
    )
    return (
        "\n(Before any advice: her message could be about more than one child. Ask her in "
        f"ONE short line which one she means — {options} — in her language, and wait for "
        "her answer. Add only a warning-sign line if her message has one. No follow-up offer.)"
    )


# ---------------------------------------------------------------- her doctor's advice (A18)

# She tells us what her own doctor said, prescribed or planned. Viva supports it and
# never contradicts it (Clinician Rules A18: "Viva guides, the doctor decides").
_DOCTOR = r"(?:doctor|dr\.?|gyn(?:ae|e)?(?:cologist)?|obgyn|daktar|डॉक्टर|डॉ\.?|डाक्टर)"
_DOCTOR_ADVICE = re.compile(
    rf"\b{_DOCTOR}\s+(?:ne\s+|has\s+|had\s+|have\s+)?(?:\w+\s+){{0,5}}?"
    r"(?:said|says|told|tells|advised|asked|prescribed|gave|given|recommended|suggested|wants|"
    r"kaha|kahaa|bola|boli|bataya|batayi|diya|di|likha|likhi|kehti|kehte|bolti|bolte)\b|"
    r"(?:डॉक्टर|डॉ\.?|डाक्टर)\s+ने\s+(?:\S+\s+){0,4}?(?:कहा|बोला|बोली|बताया|बताई|दिया|दी|दिए|लिखा|लिखी|लिखीं)|"
    rf"\b(?:as per|according to)\s+(?:my\s+)?{_DOCTOR}\b|"
    r"\bprescribed (?:by|me)\b",
    re.I,
)

DOCTOR_ADVICE_NOTE = (
    "\n(She is telling you what her own doctor said or prescribed. Support it and help her "
    "follow it. Do not contradict it, do not suggest a different medicine, dose, test or plan, "
    "and do not point out differences with other sources: if something is unclear, suggest she "
    "asks her doctor at her next visit. A warning sign she reports now must still be escalated.)"
)


def mentions_doctor_advice(text: str) -> bool:
    return bool(_DOCTOR_ADVICE.search(text or ""))


# ---------------------------------------------------------------- neutral wording (A13)

# Clinician Rules A13: Viva's replies do not say "government" or name a private body.
# Knowledge-base documents are full of both ("government hospital", "FOGSI recommends").
_PRIVATE_BODIES = r"(?:FOGSI|FIGO|IAP|ACOG|RCOG|IMA|Indian Academy of Pa?ediatrics|Federation of Obstetric and Gyna?ecological Societies of India)"
_NEUTRAL = [
    # "According to FOGSI guidelines, ..." -> "..."
    (re.compile(rf"\b(?:according to|as per|per)\s+(?:the\s+)?{_PRIVATE_BODIES}(?:'s)?(?:\s+(?:guidelines?|recommendations?|guidance))?,?\s*", re.I), ""),
    (re.compile(rf"\s*\((?:[^()]*\b)?{_PRIVATE_BODIES}\b[^()]*\)", re.I), ""),
    (re.compile(rf"\b(?:the\s+)?{_PRIVATE_BODIES}(?:'s)?\s+(?:guidelines?|recommendations?|guidance)\b", re.I), "clinical guidelines"),
    # "FIGO recommends" -> "clinical guidelines recommend" (plural subject, plural verb)
    (re.compile(rf"\b(?:the\s+)?{_PRIVATE_BODIES}(?:'s)?\s+(recommend|suggest|advise|say|state)s\b"), r"clinical guidelines \1"),
    (re.compile(rf"\b(?:the\s+)?{_PRIVATE_BODIES}\b"), "clinical guidelines"),
    # "the government provides …" (the subject) -> "the public health system provides …"
    (re.compile(r"\b(?:the\s+)?(?:Indian\s+|central\s+|state\s+)?government(?=\s+(?:provides?|gives?|supplies|offers|runs|recommends?|says|has|is|also)\b)", re.I), "the public health system"),
    # "government-run hospitals", "government hospital", "Government supply" -> "public …"
    (re.compile(r"\bgovernment[- ]run\b", re.I), "public"),
    (re.compile(r"\bGovernment\b"), "Public"),
    (re.compile(r"\b(?:the\s+)?(?:indian\s+|central\s+|state\s+)?government\b"), "public"),
    (re.compile(r"\bsarkari\b", re.I), "public"),
    (re.compile(r"सरकारी"), "सार्वजनिक"),
    (re.compile(r"सरकार"), "सार्वजनिक स्वास्थ्य व्यवस्था"),
]


def neutral_wording(answer: str) -> str:
    """Replace "government" and remove private-body names (A13)."""
    if not answer:
        return answer
    out = answer
    for rx, new in _NEUTRAL:
        out = rx.sub(new, out)
    # A sentence that now starts in lower case after a removed "According to X, ".
    out = re.sub(r"(^|[.!?]\s+|\n\s*(?:[*•\-]\s+)?)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)
    return out


# ---------------------------------------------------------------- leaked instructions

# The model sometimes repeats an instruction to her ("There is no follow-up offer at this
# time"). Such sentences are removed.
_META = re.compile(r"follow-?\s?up offer|फॉलो-?\s?अप ऑफ़र|फॉलो-?\s?अप ऑफर|\[\[FOLLOWUP", re.I)
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")


def drop_meta_sentences(answer: str) -> str:
    if not answer or not _META.search(answer):
        return answer
    lines = []
    for ln in answer.split("\n"):
        kept = [s for s in _SENTENCE.split(ln) if not _META.search(s)]
        if kept or not ln.strip():
            lines.append(" ".join(kept))
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out or answer


# ---------------------------------------------------------------- repeated tips (BUG-027)

# The client: answers "repeat themselves" (child fever). Nothing is cut by count, so no
# important point can be lost: only a bullet that says the same as an earlier bullet is
# removed. Safety and referral lines are never touched.
_PROTECTED = re.compile(
    r"doctor|dr\.|hospital|clinic|\b108\b|\b112\b|14416|tele-?manas|vivamama|expert|counsell?or|"
    r"\*\*add your health details\*\*|"
    r"डॉक्टर|डॉ\.|अस्पताल|क्लिनिक|टेली-?मानस|एक्सपर्ट|काउंसलर|"
    r"\b(?:daktar|aspatal)\b",
    re.I,
)
# A request for a plan or steps: longer answers are fine and repeated portions are normal
# ("1 katori dal" at lunch and at dinner).
_PLAN_REQUEST = re.compile(
    r"\b(?:diet|meal|food|exercise|workout|sleep|feeding|daily) ?(?:plan|chart|routine|schedule)\b|"
    r"\bplan\b|\bchart\b|\broutine\b|\bschedule\b|\bstep[- ]by[- ]step\b|\bsteps\b|\bexercises?\b|"
    r"\bsample (?:day|menu|diet)\b|\bmenu\b|\bwhole day\b|\bfull day\b|\bdin bh?ar\b|\bpure din\b|"
    r"प्लान|चार्ट|दिनचर्या|व्यायाम|दिन भर|पूरे दिन|तरीक़?ा",
    re.I,
)
_STOP_WORDS = {
    "the", "and", "for", "with", "your", "you", "her", "his", "she", "him", "its", "this", "that",
    "can", "will", "may", "are", "was", "has", "have", "from", "into", "out", "not", "but", "all",
    "any", "some", "more", "very", "also", "just", "too", "it's", "them", "they", "their", "what",
    "when", "how", "who", "one", "two", "she's", "you're", "baby", "babies",
    "के", "की", "का", "को", "में", "से", "और", "है", "हैं", "पर", "भी", "तो", "ही", "लिए", "एक",
    "कर", "करें", "दें", "आप", "अपने", "अपनी", "उसे", "इसे", "उसको", "बच्चे", "बच्चा", "बच्ची", "यह", "वह",
    "ko", "ke", "ki", "ka", "me", "mein", "se", "aur", "hai", "hain", "par", "bhi", "toh", "hi",
    "liye", "ek", "kar", "karen", "karein", "de", "den", "dein", "aap", "apne", "apni", "use", "bacche",
    "to", "of", "in", "on", "at", "is", "it", "be", "as", "or", "an", "if", "so", "do", "because",
    "ताकि", "इससे", "जिससे", "इसलिए", "क्योंकि", "हो", "होगा", "होगी", "होता", "होती", "न", "ना",
    "taaki", "isse", "jisse", "isliye", "kyunki", "ho", "hoga", "hogi",
}
_WORD = re.compile(r"[\w\u0900-\u097F']+")
_EN_SUFFIX = re.compile(r"(?:ing|ed|es|s)$")


def is_plan_request(text: str) -> bool:
    return bool(_PLAN_REQUEST.search(text or ""))


def _content_words(line: str) -> set:
    words = set()
    for w in _WORD.findall((line or "").lower()):
        if w in _STOP_WORDS or w.isdigit() or len(w) < 2:
            continue
        if w.isascii() and len(w) > 4:
            w = _EN_SUFFIX.sub("", w)
        words.add(w)
    return words


def _same_point(a: set, b: set) -> bool:
    """Two bullets make the same point: at least 3 shared words, covering 75% of the shorter."""
    shared = len(a & b)
    return shared >= 3 and shared / max(1, min(len(a), len(b))) >= 0.75


def drop_repeated_bullets(answer: str) -> str:
    """
    Remove a bullet that repeats an earlier bullet. Never removes a line about a doctor,
    hospital, 108, Tele-MANAS, an expert or the health-details button, and never empties
    the list. Callers skip it for plans and emergencies.
    """
    if not answer:
        return answer
    lines = answer.split("\n")
    seen: list = []
    drop = set()
    bullets = 0
    for i, ln in enumerate(lines):
        if not _BULLET.match(ln):
            continue
        bullets += 1
        words = _content_words(_BULLET.sub("", ln))
        if not _PROTECTED.search(ln) and any(_same_point(words, s) for s in seen):
            drop.add(i)
            continue
        seen.append(words)
    if not drop or len(drop) >= bullets:
        return answer
    return "\n".join(ln for i, ln in enumerate(lines) if i not in drop)


LONG_ANSWER_WORDS = 150


def answer_word_count(answer: str) -> int:
    """Words she reads (machine tags not counted)."""
    text = re.sub(r"\[\[[^\]]*\]\]", " ", answer or "")
    return len(_WORD.findall(text))
