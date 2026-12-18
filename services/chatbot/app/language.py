"""
Which language her fixed texts use: safety banners, the support line, the mood check,
log and report replies, the expert list and the fallback.

The model answers Hindi in Hindi, Hinglish in Hinglish and English in English
(build_script_directive). A fixed text chosen only by script read Hinglish as English,
so a Hinglish answer came with an English banner and disclaimer (BUG-009). Hinglish now
gets the Hindi text: the same language as her answer, in the wording the clinicians
reviewed.
"""

import re

# Roman-script Hindi function words; everyday English words ("me", "main", "to") are left out.
HINGLISH_WORDS = frozenset(
    """
    hai hain ho hota hoti hote hua hui kya kyu kyun kyon kaise kaisa kaisi kab kitna kitni
    kitne kaun kaunsa konsa kahan mein mai mujhe mujhko mera meri mere ka ki ke ko se par pe aur
    nahi nahin karna karne karni karein kare karu karoon karta karti chahiye sakti sakte
    sakta raha rahi rahe wala wali wale baad pehle jab toh bhi apne apna apni kuch liye lie
    abhi agar lekin hum humein haan ji bahut accha theek
    """.split()
)
_ROMAN_WORD = re.compile(r"[a-z]+")


def is_devanagari(text: str) -> bool:
    """True if the text contains any Devanagari (Hindi script) character."""
    return any("ऀ" <= ch <= "ॿ" for ch in text or "")


def is_hinglish(text: str) -> bool:
    return any(w in HINGLISH_WORDS for w in _ROMAN_WORD.findall((text or "").lower()))


def template_language(text: str) -> str:
    """'hi' when she wrote Hindi, in Devanagari or in Roman letters (Hinglish), else 'en'.

    Only her own words count: the notes the pipeline adds after them ("\\n(...") are English.
    """
    her_words = (text or "").split("\n(")[0]
    return "hi" if is_devanagari(her_words) or is_hinglish(her_words) else "en"
