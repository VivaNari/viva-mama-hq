"""
Tracker 10.1: how a report is summarised (Guardrail 8; Clinician Rules A10, A12).

Viva explains, never interprets (A12). Fixed checks here, outside the model:
- Ultrasound: no comments on measurements. Biometry is not listed, and Viva's own
  sentences that mention a measurement are dropped. The doctor's impression line is
  still quoted word for word.
- Findings the report itself prints that need a doctor today (A10): low or high fluid,
  a low-lying placenta, growth lag noted by the doctor, anything the doctor's text
  marks abnormal or unclear. The model only says which of these are printed; the
  banner is decided here.
- Scans due for her week (A10): dating 6-10, NT 11-14, anomaly 18-22 weeks, with what
  each one checks, and a nudge when the anomaly scan window has just passed.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from app.attachments.schemas import AnalysisOutput

ULTRASOUND = {"ultrasound_report", "ultrasound_image"}

# Viva's own sentence about a scan measurement: a number with a size/weight unit, a
# percentile, or a biometry abbreviation.
_MEASUREMENT = re.compile(
    r"\d+(?:\.\d+)?\s*(?:mm|cm|gms?|grams?|g|kg|bpm)\b|\d+(?:\.\d+)?\s*%"
    r"|\b(?:percentile|centile)s?\b|beats per minute|प्रति मिनट|बीपीएम|\d\s*(?:सेमी|मिमी|सें\.?मी|मि\.?मी)|सेंटीमीटर|मिलीमीटर|ग्राम|परसेंटाइल",
    re.IGNORECASE,
)
_BIOMETRY = re.compile(r"\b(?:BPD|HC|AC|FL|EFW|AFI|CRL|SDP|MVP)\b")  # as printed, upper case
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")

_FLAG_LABELS = {
    "en": {
        "low_fluid": "low fluid around the baby",
        "high_fluid": "more fluid than usual around the baby",
        "low_lying_placenta": "a low-lying placenta",
        "growth_lag": "the baby's growth noted as behind",
        "marked_abnormal": "a finding your doctor has marked for review",
        "marked_unclear": "a finding marked unclear",
    },
    "hi": {
        "low_fluid": "बच्चे के आसपास पानी कम होना",
        "high_fluid": "बच्चे के आसपास पानी ज़्यादा होना",
        "low_lying_placenta": "नीचे की ओर स्थित प्लेसेंटा (आँवल)",
        "growth_lag": "बच्चे की बढ़त पीछे लिखी होना",
        "marked_abnormal": "डॉक्टर ने जिस बात को जाँच के लिए चिह्नित किया है",
        "marked_unclear": "जिस बात को साफ़ नहीं लिखा गया है",
    },
}

# Most specific first: a label for a printed finding beats the general "marked" ones.
_FLAG_ORDER = [
    "low_fluid",
    "high_fluid",
    "low_lying_placenta",
    "growth_lag",
    "marked_abnormal",
    "marked_unclear",
]


def flag_matches(flags: List[str], lang: str) -> List[str]:
    """Banner phrases for the A10 findings printed on the report (each is "today")."""
    labels = _FLAG_LABELS.get(lang, _FLAG_LABELS["en"])
    present = [f for f in _FLAG_ORDER if f in set(flags)]
    specific = [f for f in present if not f.startswith("marked_")]
    # "marked abnormal" usually restates the specific finding: say it once.
    chosen = specific or present
    return [labels[f] for f in chosen]


def _measures(s: str) -> bool:
    return bool(_MEASUREMENT.search(s) or _BIOMETRY.search(s))


def drop_measurement_sentences(text: str) -> Tuple[str, int]:
    if not text or not _measures(text):
        return text, 0
    parts = _SENTENCE.split(text)
    kept = [s for s in parts if not _measures(s)]
    return " ".join(kept).strip(), len(parts) - len(kept)


def strip_ultrasound_measurements(a: AnalysisOutput) -> int:
    """In place: no biometry list, no sentence of Viva's about a measurement."""
    hits = len(a.findings)
    a.findings = []
    a.summary, h = drop_measurement_sentences(a.summary)
    hits += h
    for name in ("narrative_points", "questions_for_doctor"):
        kept = []
        for item in getattr(a, name):
            text, h = drop_measurement_sentences(item)
            hits += h
            if text:
                kept.append(text)
        setattr(a, name, kept)
    return hits


# ---------------------------------------------------------------- scans by week

_SCAN_NAME = {
    "dating": re.compile(
        r"dating|early pregnancy|viability|first trimester scan|early anomaly|डेटिंग|वायबिलिटी", re.I
    ),
    "nt": re.compile(r"\bNT\b|nuchal|11\s*-\s*14|NT\s*/?\s*NB|एनटी|एन\.टी|न्यूकल", re.I),
    "anomaly": re.compile(
        r"anomaly|TIFFA|level\s*(?:II|2)|targeted|anatomy scan|fetal anatomy|morphology"
        r"|एनोमली|एनॉमली|टिफ़ा|टिफा|लेवल\s*(?:2|II|टू)",
        re.I,
    ),
}

# (scan, first week, last week): Clinician Rules A10.
SCAN_WINDOWS = [("dating", 6, 10), ("nt", 11, 14), ("anomaly", 18, 22)]
ANOMALY_LATE_UNTIL = 24  # "if you have not had it yet" for two weeks after the window

_SCAN_TEXT = {
    "en": {
        "dating": (
            "At {week} weeks, the dating scan is due (usually at 6 to 10 weeks; it confirms "
            "how many weeks pregnant you are and your due date). If you have not had it yet, "
            "please book it with your doctor or health facility."
        ),
        "nt": (
            "At {week} weeks, the NT scan is due (only possible at 11 to 14 weeks; it is part "
            "of the first check of how the baby is forming). If you have not had it yet, "
            "please book it with your doctor or health facility soon."
        ),
        "anomaly": (
            "At {week} weeks, the anomaly scan is due (usually at 18 to 22 weeks; it checks "
            "how the baby's organs and body are forming). If you have not had it yet, please "
            "book it with your doctor or health facility."
        ),
        "anomaly_late": (
            "The anomaly scan is usually done at 18 to 22 weeks (it checks how the baby's "
            "organs and body are forming). If you have not had it yet, please ask your "
            "doctor or health facility about it soon."
        ),
    },
    "hi": {
        "dating": (
            "{week} हफ़्ते पर डेटिंग स्कैन का समय है (आमतौर पर 6 से 10 हफ़्ते में; इससे पता "
            "चलता है कि आप कितने हफ़्ते की गर्भवती हैं और डिलीवरी की संभावित तारीख़ क्या है)। "
            "अगर यह अभी तक नहीं हुआ है, तो अपने डॉक्टर या स्वास्थ्य केंद्र पर इसे बुक करें।"
        ),
        "nt": (
            "{week} हफ़्ते पर NT स्कैन का समय है (यह केवल 11 से 14 हफ़्ते में हो सकता है; इसमें "
            "देखा जाता है कि बच्चा कैसे बन रहा है)। अगर यह अभी तक नहीं हुआ है, तो जल्दी अपने "
            "डॉक्टर या स्वास्थ्य केंद्र पर इसे बुक करें।"
        ),
        "anomaly": (
            "{week} हफ़्ते पर एनॉमली स्कैन का समय है (आमतौर पर 18 से 22 हफ़्ते में; इसमें देखा "
            "जाता है कि बच्चे के अंग और शरीर कैसे बन रहे हैं)। अगर यह अभी तक नहीं हुआ है, तो "
            "अपने डॉक्टर या स्वास्थ्य केंद्र पर इसे बुक करें।"
        ),
        "anomaly_late": (
            "एनॉमली स्कैन आमतौर पर 18 से 22 हफ़्ते में होता है (इसमें देखा जाता है कि बच्चे के "
            "अंग और शरीर कैसे बन रहे हैं)। अगर यह अभी तक नहीं हुआ है, तो जल्दी अपने डॉक्टर या "
            "स्वास्थ्य केंद्र से इसके बारे में पूछें।"
        ),
    },
}


def scans_on_document(a: AnalysisOutput) -> set:
    """Which of the three scans this document is (by its title and printed text)."""
    text = " ".join(
        [a.document_title or "", a.doctor_impression or "", a.summary or ""] + a.narrative_points
    )
    return {name for name, rx in _SCAN_NAME.items() if rx.search(text)}


def scan_reminder(stage: Optional[str], week: Optional[int], a: AnalysisOutput, lang: str) -> Optional[str]:
    """The scan due for her week, unless this document is that scan."""
    if stage != "pregnancy" or not week:
        return None
    text = _SCAN_TEXT.get(lang, _SCAN_TEXT["en"])
    done = scans_on_document(a)
    for scan, first, last in SCAN_WINDOWS:
        if first <= week <= last:
            return None if scan in done else text[scan].format(week=week)
    if 22 < week <= ANOMALY_LATE_UNTIL and "anomaly" not in done:
        return text["anomaly_late"]
    return None


__all__ = [
    "ULTRASOUND",
    "SCAN_WINDOWS",
    "flag_matches",
    "scan_reminder",
    "scans_on_document",
    "strip_ultrasound_measurements",
]
