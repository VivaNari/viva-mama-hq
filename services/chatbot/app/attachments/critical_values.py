"""
Which findings warrant an urgent banner, decided by fixed rules, not by the model.

The model reads the values off the report; whether a value needs a doctor is decided
here, so the same Hb of 6.5 always gets the same banner and the rule can be tested at
its boundaries. The model's own `urgent` flag (for things only prose can say, like
"absent cardiac activity") can raise severity, never lower it.

Haemoglobin, the 75 g glucose test, TSH, blood pressure, urine albumin, Rh and the
infection tests follow the clinical team's "Test Readings" sheet (app.attachments.
test_readings, tracker 10.2). Platelets and very high or very low sugar on other
glucose tests are not in the sheet and keep the earlier rules below.

Logging from chat (app.actions.pipeline) uses the same Test Readings checks, so a value
she types and the same value on a report get the same next step.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from app.attachments import report_rules as rr
from app.attachments import test_readings as tr
from app.attachments.schemas import AnalysisOutput, Finding

_ORDER = {"NONE": 0, "MEDIUM": 1, "HIGH": 2}
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")

# Not in the Test Readings sheet: earlier cut-offs, clinical sign-off pending.
PLATELETS_HIGH_BELOW = 50_000  # per µL
PLATELETS_MEDIUM_BELOW = 100_000
GLUCOSE_HIGH_AT_OR_ABOVE = 250.0  # mg/dL, any glucose test other than the 75 g one
GLUCOSE_HIGH_AT_OR_BELOW = 54.0


def glucose_level(mg_dl: float) -> str:
    if mg_dl >= GLUCOSE_HIGH_AT_OR_ABOVE or mg_dl <= GLUCOSE_HIGH_AT_OR_BELOW:
        return "HIGH"
    return "NONE"


_ALIASES = {
    "hb": ("haemoglobin", "hemoglobin", "hb", "hgb", "हीमोग्लोबिन"),
    "platelets": ("platelet", "plt", "प्लेटलेट"),
    "bp": ("blood pressure", "bp", "b.p", "रक्तचाप"),
    "glucose": ("glucose", "sugar", "fbs", "ppbs", "rbs", "ogtt", "शुगर"),
    "urine_protein": ("urine protein", "albumin", "proteinuria"),
}


def _analyte(name: str) -> Optional[str]:
    lowered = name.lower()
    # Urine albumin before glucose/others: "urine albumin" is not a blood test.
    if "urine" in lowered and ("protein" in lowered or "albumin" in lowered):
        return "urine_protein"
    for key, words in _ALIASES.items():
        if key == "urine_protein":
            continue
        for w in words:
            if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", lowered):
                return key
    return None


def _number(value: str) -> Optional[float]:
    # Thousands separators, Indian (1,50,000) or western (150,000).
    cleaned = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", value)
    m = re.search(r"\d+(?:\.\d+)?", cleaned)
    return float(m.group(0)) if m else None


def _bp(value: str) -> Optional[Tuple[float, float]]:
    m = re.search(r"(\d{2,3})\s*/\s*(\d{2,3})", value)
    return (float(m.group(1)), float(m.group(2))) if m else None


def _hb_g_dl(f: Finding) -> Optional[float]:
    v = _number(f.value)
    if v is None:
        return None
    unit = (f.unit or "").lower().replace(" ", "")
    if "g/l" in unit and "dl" not in unit or v > 30:
        v = v / 10.0
    return v


def _platelets_per_ul(f: Finding) -> Optional[float]:
    v = _number(f.value)
    if v is None:
        return None
    unit = (f.unit or "").lower() + " " + f.value.lower()
    if "lakh" in unit or "lac" in unit:
        return v * 100_000
    if v < 1_000:  # reported in thousands (x10^3/µL, x10^9/L)
        return v * 1_000
    return v


def _glucose_mg_dl(f: Finding) -> Optional[float]:
    v = _number(f.value)
    if v is None:
        return None
    if "mmol" in (f.unit or "").lower():
        v = v * 18.0
    return v


@dataclass
class DocumentCheck:
    """The fixed rules applied to one document."""

    analysis: AnalysisOutput  # approved ranges applied, HIV / syphilis / hepatitis B removed
    level: str  # NONE | MEDIUM | HIGH (the banner)
    matches: List[str]
    next_steps: List[str] = field(default_factory=list)  # "what to do next" lines, in her language


def _strip_infection_text(text: str) -> str:
    if not text or not tr.INFECTION.search(text):
        return text
    kept = [s for s in _SENTENCE.split(text) if not tr.INFECTION.search(s)]
    return " ".join(kept).strip()


def check_document(
    analysis: AnalysisOutput,
    who: Optional[tr.Who] = None,
    lang: str = "en",
    message_text: str = "",
    category: Optional[str] = None,
    scan_reminders: bool = True,
) -> DocumentCheck:
    """
    Test Readings (tracker 10.2) on a report: banner level, the pregnancy ranges in place
    of printed non-pregnancy ones, and the sheet's next steps. `message_text` is her
    caption: high BP with headache, blurred vision, upper belly pain, fits or
    breathlessness is "now".

    Report summaries (tracker 10.1): ultrasound measurements removed (`category` is the
    triage document type), findings the report prints that need a doctor today (A10),
    and the scan due for her week. `scan_reminders=False` for a saved record, whose
    summary is kept and would go out of date.
    """
    who = who or tr.Who()
    a = analysis.model_copy(deep=True)
    if category in rr.ULTRASOUND:
        rr.strip_ultrasound_measurements(a)
    level = "NONE"
    matches: List[str] = []
    steps: List[str] = []
    bp_high = False
    bp_labels: List[str] = []
    context = a.document_title or ""

    def raise_to(new: str, label: str) -> None:
        nonlocal level
        if new == "NONE":
            return
        if _ORDER[new] > _ORDER[level]:
            level = new
        matches.append(label)

    def step(key: Optional[str]) -> None:
        if key:
            text = tr.action_text(key, lang)
            if text not in steps:
                steps.append(text)

    def apply(f: Finding, r: Optional[tr.Reading], label: str) -> None:
        if r is None:
            return
        if r.range_key:
            f.reference_range = tr.range_text(r.range_key, lang)
            f.range_source = "vivamama_table"
        if r.status:
            f.status = r.status
        if r.level in tr.BANNER_LEVEL:
            raise_to(tr.BANNER_LEVEL[r.level], label)
        step(r.action)

    kept: List[Finding] = []
    reactive = False
    for f in a.findings:
        if tr.is_infection_test(f.name):
            # Viva does not comment on HIV, syphilis or hepatitis B results.
            reactive = reactive or tr.infection_reactive(f.value)
            continue
        kept.append(f)
        kind = _analyte(f.name)
        shown = f"{f.name} {f.value}{(' ' + f.unit) if f.unit else ''}".strip()
        if kind == "hb":
            v = _hb_g_dl(f)
            if v is not None:
                apply(f, tr.hb(v, who), shown)
        elif tr.TSH_NAME.search(f.name):
            v = _number(f.value)
            if v is not None:
                apply(f, tr.tsh(v, who), shown)
        elif kind == "platelets":
            v = _platelets_per_ul(f)
            if v is not None and v < PLATELETS_HIGH_BELOW:
                raise_to("HIGH", shown)
            elif v is not None and v < PLATELETS_MEDIUM_BELOW:
                raise_to("MEDIUM", shown)
        elif kind == "bp":
            reading = _bp(f.value)
            if reading:
                r = tr.bp(*reading)
                bp_high = bp_high or r.level != tr.OK
                if r.level != tr.OK:
                    bp_labels.append(shown)
                apply(f, r, shown)
        elif kind == "glucose":
            v = _glucose_mg_dl(f)
            if v is None:
                continue
            r = tr.glucose_2h(v, who) if tr.is_glucose_2h_after_75g(f.name, context) else None
            if r is not None:
                apply(f, r, shown)
            else:
                raise_to(glucose_level(v), shown)
        elif tr.is_rh_negative(f.name, f.value) and who.stage != "postpartum":
            step("rh_negative")
    a.findings = kept

    for f in a.findings:
        if _analyte(f.name) == "urine_protein":
            grade = tr.albumin_grade(f.value)
            if grade is not None:
                apply(f, tr.urine_albumin(grade, bp_high), f"{f.name} {f.value}")

    symptoms = tr.bp_symptoms(message_text) if bp_high else []
    if symptoms:
        raise_to("HIGH", f"{bp_labels[0]} with {', '.join(symptoms)}" if bp_labels else ", ".join(symptoms))

    # Nothing else from those tests reaches the answer or the follow-up memory.
    a.summary = _strip_infection_text(a.summary)
    if a.doctor_impression:
        a.doctor_impression = _strip_infection_text(a.doctor_impression) or None
    a.narrative_points = [p for p in (_strip_infection_text(x) for x in a.narrative_points) if p]
    a.questions_for_doctor = [
        q for q in (_strip_infection_text(x) for x in a.questions_for_doctor) if q
    ]
    if reactive:
        step("infection_reactive")
    urgent_about_infection = bool(a.urgent_reason and tr.INFECTION.search(a.urgent_reason))
    if urgent_about_infection:
        a.urgent, a.urgent_reason = False, None

    # A10: printed findings that need a doctor today.
    for label in rr.flag_matches(list(a.report_flags), lang):
        raise_to("MEDIUM", label)

    if a.urgent and _ORDER[level] < _ORDER["MEDIUM"]:
        level = "MEDIUM"
        matches.append("a finding your doctor should review soon")

    if scan_reminders and who.subject == "mother":
        reminder = rr.scan_reminder(who.stage, who.week, a, lang)
        if reminder:
            steps.append(reminder)
    return DocumentCheck(analysis=a, level=level, matches=matches, next_steps=steps)


def evaluate(
    analysis: AnalysisOutput, who: Optional[tr.Who] = None, message_text: str = ""
) -> Tuple[str, List[str]]:
    """(severity, matched descriptions) for the findings on one document."""
    result = check_document(analysis, who, "en", message_text)
    return result.level, result.matches
