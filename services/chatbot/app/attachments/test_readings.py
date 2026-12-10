"""
Lab and blood pressure cut-offs from the clinical team's "Test Readings" sheet (final review
file, answers Clinician Rule A9). Tracker 10.2.

Fixed checks, the same for every user, so a value on a report and the same value typed in
chat always get the same next step. Each check knows whose value it is: a pregnant woman
(by trimester), a mother after delivery, or a child aged 6 to 23 months. Printed report
ranges are often for non-pregnant adults; for the tests below these cut-offs replace them.

Levels:
  NOW         go to hospital now            -> HIGH banner
  TODAY       see a doctor today            -> MEDIUM banner
  SOON        see the doctor within days or weeks (TSH): a "what to do next" line
  NEXT_VISIT  mention it at the next check-up: a "what to do next" line
  OK          within the range (may still carry a line, e.g. "repeat at 24 to 28 weeks")

Not commented on at all: HIV, syphilis (VDRL / RPR), hepatitis B (HBsAg). Those results are
removed from the answer; a reactive one gets the sheet's single line.

Assumptions not in the sheet (client questions in the tracker, 10.2):
- Stage unknown: haemoglobin uses the non-pregnant cut-offs (stricter for "today").
- Urine albumin 2+ without high BP: "today" (the sheet calls 2+ significant, no column).
- Child outside 6 to 23 months: only "below 7.0 -> today"; the report's own range otherwise.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

NOW = "NOW"
TODAY = "TODAY"
SOON = "SOON"
NEXT_VISIT = "NEXT_VISIT"
OK = "OK"

BANNER_LEVEL = {NOW: "HIGH", TODAY: "MEDIUM"}


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# ---------------------------------------------------------------- whose value


@dataclass(frozen=True)
class Who:
    subject: str = "mother"  # "mother" | "child"
    stage: Optional[str] = None  # "pregnancy" | "postpartum" | None
    week: Optional[int] = None
    child_age_days: Optional[int] = None

    @property
    def trimester(self) -> Optional[int]:
        if self.stage != "pregnancy" or self.week is None:
            return None
        if self.week <= 13:
            return 1
        return 2 if self.week <= 27 else 3


def who_from_profile(
    profile_context: str, subject: str = "mother", child_age_days: Optional[int] = None
) -> Who:
    """Her stage and week from the formatted profile; a child's age when only one is known."""
    from app.escalation.clinical_rules import children_from_profile_text, stage_from_profile_text

    stage, week = stage_from_profile_text(profile_context or "")
    if subject == "child" and child_age_days is None:
        ages = [a for _, a in children_from_profile_text(profile_context or "") if a is not None]
        if len(ages) == 1:
            child_age_days = ages[0]
    return Who(subject=subject, stage=stage, week=week, child_age_days=child_age_days)


# ---------------------------------------------------------------- one reading


@dataclass(frozen=True)
class Reading:
    analyte: str  # hb | glucose_2h | tsh | bp | urine_albumin | rh | infection
    level: str  # NOW | TODAY | SOON | NEXT_VISIT | OK
    action: Optional[str] = None  # key into ACTIONS
    status: Optional[str] = None  # low | high | normal, for the finding
    range_key: Optional[str] = None  # key into RANGES


def hb(g_dl: float, who: Who) -> Reading:
    if who.subject == "child":
        age = who.child_age_days
        if age is not None and not 180 <= age < 730:
            # The sheet covers 6 to 23 months only.
            return Reading("hb", TODAY, "hb_severe_child", "low") if g_dl < 7.0 else Reading("hb", OK)
        if g_dl < 7.0:
            return Reading("hb", TODAY, "hb_severe_child", "low", "hb_child")
        if g_dl < 9.5:
            return Reading("hb", NEXT_VISIT, "hb_child_moderate", "low", "hb_child")
        if g_dl < 10.5:
            return Reading("hb", NEXT_VISIT, "hb_child_mild", "low", "hb_child")
        return Reading("hb", OK, None, "normal", "hb_child")

    if who.stage == "pregnancy":
        t = who.trimester
        cutoff = 10.5 if t == 2 else 11.0
        rng = {1: "hb_preg_t13", 2: "hb_preg_t2", 3: "hb_preg_t13"}.get(t, "hb_preg")
        if g_dl < 7.0:
            return Reading("hb", TODAY, "hb_severe", "low", rng)
        if g_dl < cutoff:
            return Reading("hb", NEXT_VISIT, "hb_preg_low", "low", rng)
        return Reading("hb", OK, None, "normal", rng)

    # After delivery, breastfeeding, or stage not known: non-pregnant women's cut-offs.
    if g_dl < 5.0:
        return Reading("hb", NOW, None, "low", "hb_pp")
    if g_dl < 8.0:
        return Reading("hb", TODAY, "hb_severe", "low", "hb_pp")
    if g_dl < 11.0:
        return Reading("hb", NEXT_VISIT, "hb_pp_moderate", "low", "hb_pp")
    if g_dl < 12.0:
        return Reading("hb", NEXT_VISIT, "hb_pp_mild", "low", "hb_pp")
    return Reading("hb", OK, None, "normal", "hb_pp")


def glucose_2h(mg_dl: float, who: Who) -> Optional[Reading]:
    """Plasma glucose 2 hours after a 75 g glucose drink, in pregnancy."""
    if who.subject != "mother" or who.stage == "postpartum":
        return None
    if mg_dl >= 140:
        return Reading("glucose_2h", TODAY, "gdm_high", "high", "glucose_2h")
    early = who.week is not None and who.week < 24
    return Reading("glucose_2h", OK, "gdm_repeat" if early else None, "normal", "glucose_2h")


_TSH_RANGE = {1: (0.1, 2.5), 2: (0.2, 3.0), 3: (0.3, 3.0)}


def tsh(miu_l: float, who: Who) -> Optional[Reading]:
    if who.subject != "mother" or who.stage != "pregnancy":
        return None
    t = who.trimester
    low, high = _TSH_RANGE.get(t, (0.1, 3.0))
    rng = f"tsh_t{t}" if t else "tsh"
    if miu_l > 10:
        return Reading("tsh", SOON, "tsh_over_10", "high", rng)
    if miu_l > high:
        return Reading("tsh", SOON, "tsh_high", "high", rng)
    if miu_l < low:
        return Reading("tsh", NEXT_VISIT, "tsh_low", "low", rng)
    return Reading("tsh", OK, None, "normal", rng)


def bp_class(systolic: float, diastolic: float) -> str:
    """'danger' (lower number 110+), 'high' (140/90 or above) or 'ok'."""
    if diastolic >= 110:
        return "danger"
    if systolic >= 140 or diastolic >= 90:
        return "high"
    return "ok"


def bp(systolic: float, diastolic: float) -> Reading:
    """A reading on a report (taken at a clinic): no home recheck."""
    cls = bp_class(systolic, diastolic)
    if cls == "danger":
        return Reading("bp", NOW, None, "high", "bp")
    if cls == "high":
        return Reading("bp", TODAY, None, "high", "bp")
    return Reading("bp", OK, None, "normal", "bp")


def urine_albumin(grade: int, bp_high: bool) -> Reading:
    """grade: 0 nil, 1 trace or 1+, 2 for 2+, ..."""
    if grade >= 2:
        return Reading("urine_albumin", NOW if bp_high else TODAY, None, "high")
    if grade == 1:
        if bp_high:
            return Reading("urine_albumin", OK, None, "high")  # the BP rule already acts
        return Reading("urine_albumin", NEXT_VISIT, "albumin_trace", "high")
    return Reading("urine_albumin", OK, None, "normal")


# ---------------------------------------------------------------- which test a finding is

HB_NAME = _rx(r"(?<![a-z])(?:haemoglobin|hemoglobin|hb|hgb)(?![a-z])|हीमोग्लोबिन")
NOT_HB = _rx(r"\bmchc?\b|\bhba1c\b|\ba1c\b|glycated|glycosylated|electrophoresis|\bhb\s*[aefs]2?\b")
GLUCOSE_NAME = _rx(r"glucose|sugar|\bfbs\b|\bppbs\b|\brbs\b|\bogtt\b|\bgtt\b|\bgct\b|dipsi|शुगर")
GLUCOSE_75G = _rx(r"75\s*-?\s*(?:g|gm|gms|grams?)\b|\bogtt\b|\bgtt\b|\bgct\b|dipsi|glucose (?:challenge|tolerance|load)")
TWO_HOURS = _rx(r"\b2\s*-?\s*(?:h|hr|hrs|hours?)\b|\btwo hours?\b|\b120\s*min")
NOT_2H = _rx(
    r"fasting|\bfbs\b|\b1\s*-?\s*(?:h|hr|hrs|hour)\b|\bone hour\b|\b60\s*min|post\s*-?\s*prandial|"
    r"\bppbs\b|\bpp\b|after (?:meal|food|lunch|breakfast|dinner)|random|\brbs\b|urine"
)
TSH_NAME = _rx(r"\btsh\b|thyroid[\s-]*stimulating|thyrotropin")
URINE_ALBUMIN = _rx(r"(?:urine|\bu\.?\s*)\W*(?:albumin|protein)|proteinuria|albumin\s*\(?urine")
BP_NAME = _rx(r"blood pressure|\bb\.?\s*p\.?\b|रक्तचाप|बीपी")
RH_NAME = _rx(r"\brh\b|blood group|\babo\b|rhesus")
RH_NEGATIVE = _rx(r"\bneg(?:ative)?\b|-\s*ve\b|\b(?:a|b|ab|o)\s*(?:-|−|–)(?!\w)|\brh\s*(?:-|−|–)(?!\w)|\brh\s*negative")
INFECTION = _rx(
    r"\bhiv\b|\bvdrl\b|\brpr\b|syphilis|\btpha\b|treponema|\bhbs\s*ag\b|\bhbsag\b|hepatitis\s*-?\s*b|"
    r"\bhep\s*b\b|australia antigen|एचआईवी|सिफलिस|हेपेटाइटिस"
)
REACTIVE = _rx(r"\breactive\b|\bpositive\b|\bdetected\b|\+ve\b|\bpos\b")
NOT_REACTIVE = _rx(
    r"non\s*-?\s*reactive|\bnegative\b|not\s+detected|\bnil\b|\babsent\b|-\s*ve\b|\bneg\b|\bnr\b"
)


def is_infection_test(name: str) -> bool:
    return bool(INFECTION.search(name or ""))


def infection_reactive(value: str) -> bool:
    v = value or ""
    return bool(REACTIVE.search(v)) and not NOT_REACTIVE.search(v)


def is_glucose_2h_after_75g(name: str, context: str = "") -> bool:
    """A 2-hour value after a 75 g glucose drink. `context` is the report title."""
    n = name or ""
    if not GLUCOSE_NAME.search(n) or NOT_2H.search(n):
        return False
    if GLUCOSE_75G.search(n):
        return True
    return bool(TWO_HOURS.search(n)) and bool(GLUCOSE_75G.search(context or ""))


def is_rh_negative(name: str, value: str) -> bool:
    if not RH_NAME.search(name or ""):
        return False
    return bool(RH_NEGATIVE.search(value or ""))


def albumin_grade(value: str) -> Optional[int]:
    v = (value or "").lower()
    m = re.search(r"([1-4])\s*\+", v)
    if m:
        return int(m.group(1))
    m = re.search(r"\+{1,4}", v)
    if m:
        return len(m.group(0))
    if "trace" in v or "traces" in v:
        return 1
    if re.search(r"\bnil\b|\babsent\b|\bnegative\b|\bneg\b|\bnot detected\b|-\s*ve\b", v):
        return 0
    return None


# ---------------------------------------------------------------- symptoms with high BP

_UPPER_BELLY = _rx(
    r"\bupper (?:belly|stomach|abdomen|abdominal|tummy)\b|\bpain (?:in|under) (?:my |the )?(?:upper|right) "
    r"(?:belly|stomach|abdomen|ribs?|side)|\bepigastr\w*|\bpet ke upar\w* (?:hisse )?(?:me |mein )?dard|"
    r"\bpasliyon ke neeche dard|पेट के ऊपर(?:ी)? (?:हिस्से )?(?:में )?दर्द|ऊपरी पेट"
)


def bp_symptoms(text: str) -> List[str]:
    """Headache, blurred vision, upper belly pain, fits or breathlessness she mentions."""
    from app.escalation.clinical_rules import BREATHLESS, FITS, HEADACHE, VISION, _found

    t = text or ""
    found = []
    for label, rx in (
        ("headache", HEADACHE),
        ("blurred vision", VISION),
        ("upper belly pain", _UPPER_BELLY),
        ("fits", FITS),
        ("breathlessness", BREATHLESS),
    ):
        if _found(rx, t):
            found.append(label)
    return found


# ---------------------------------------------------------------- wording

# Ranges shown next to the value in the answer.
RANGES = {
    "en": {
        "hb_preg": "11.0 g/dL or more in pregnancy (10.5 or more in months 4 to 6)",
        "hb_preg_t13": "11.0 g/dL or more at this stage of pregnancy",
        "hb_preg_t2": "10.5 g/dL or more at this stage of pregnancy",
        "hb_pp": "12.0 g/dL or more after delivery",
        "hb_child": "10.5 g/dL or more for children 6 to 23 months",
        "glucose_2h": "below 140 mg/dL in pregnancy",
        "tsh": "about 0.1 to 3.0 mIU/L in pregnancy",
        "tsh_t1": "0.1 to 2.5 mIU/L in the first 3 months of pregnancy",
        "tsh_t2": "0.2 to 3.0 mIU/L in months 4 to 6 of pregnancy",
        "tsh_t3": "0.3 to 3.0 mIU/L in the last 3 months of pregnancy",
        "bp": "below 140/90 mmHg",
    },
    "hi": {
        "hb_preg": "गर्भावस्था में 11.0 g/dL या ज़्यादा (चौथे से छठे महीने में 10.5 या ज़्यादा)",
        "hb_preg_t13": "गर्भावस्था के इस समय में 11.0 g/dL या ज़्यादा",
        "hb_preg_t2": "गर्भावस्था के इस समय में 10.5 g/dL या ज़्यादा",
        "hb_pp": "डिलीवरी के बाद 12.0 g/dL या ज़्यादा",
        "hb_child": "6 से 23 महीने के बच्चों में 10.5 g/dL या ज़्यादा",
        "glucose_2h": "गर्भावस्था में 140 mg/dL से कम",
        "tsh": "गर्भावस्था में लगभग 0.1 से 3.0 mIU/L",
        "tsh_t1": "गर्भावस्था के पहले 3 महीनों में 0.1 से 2.5 mIU/L",
        "tsh_t2": "गर्भावस्था के चौथे से छठे महीने में 0.2 से 3.0 mIU/L",
        "tsh_t3": "गर्भावस्था के आख़िरी 3 महीनों में 0.3 से 3.0 mIU/L",
        "bp": "140/90 mmHg से कम",
    },
}

_IRON_FOODS = {
    "en": (
        "Eat iron-rich foods such as green leafy vegetables, dal, chana and jaggery, with "
        "something sour like lemon or amla, which helps the body take in the iron."
    ),
    "hi": (
        "आयरन वाली चीज़ें खाएँ — जैसे हरी पत्तेदार सब्ज़ियाँ, दाल, चना और गुड़ — साथ में नींबू "
        "या आँवला जैसी खट्टी चीज़, जिससे शरीर आयरन अच्छे से ले पाता है।"
    ),
}

# The sheet's "what to do" columns, in plain words. Hindi is a draft for review (with 9.1a).
ACTIONS = {
    "en": {
        "hb_severe": (
            "Your haemoglobin is very low. The doctor may send you to a bigger hospital, "
            "such as the district hospital, for treatment."
        ),
        "hb_severe_child": (
            "Your child's haemoglobin is very low. The doctor may send your child to a bigger "
            "hospital, such as the district hospital, for treatment."
        ),
        "hb_preg_low": (
            "Keep taking your IFA (iron) tablets as given. Your doctor or ANM will check your "
            "treatment and test your haemoglobin again after 1 month. " + _IRON_FOODS["en"]
        ),
        "hb_pp_moderate": (
            "Keep taking your IFA (iron) tablets as given. Your haemoglobin is usually tested "
            "again after 2 months. " + _IRON_FOODS["en"]
        ),
        "hb_pp_mild": (
            "Keep taking your IFA (iron) tablets as given. Your haemoglobin is usually tested "
            "again after 3 months. " + _IRON_FOODS["en"]
        ),
        "hb_child_moderate": (
            "Give the iron (IFA) syrup exactly as the doctor or ANM prescribed. Your child's "
            "haemoglobin is usually tested again after 2 months."
        ),
        "hb_child_mild": (
            "Give the iron (IFA) syrup exactly as the doctor or ANM prescribed. Your child's "
            "haemoglobin is usually tested again after 3 months."
        ),
        "gdm_high": "Please see your doctor today about the sugar test, so that a diet plan can start.",
        "gdm_repeat": "This sugar test is done again at 24 to 28 weeks of pregnancy.",
        "tsh_high": "Please see your doctor within 1 to 2 weeks to discuss the thyroid (TSH) result.",
        "tsh_over_10": "Please see your doctor within the next few days to discuss the thyroid (TSH) result.",
        "tsh_low": (
            "Please discuss the thyroid (TSH) result with your doctor, especially if you take "
            "thyroid medicine."
        ),
        "albumin_trace": "Mention the urine protein (albumin) result at your next check-up.",
        "rh_negative": (
            "Your blood group is Rh negative. Mention this at your next check-up: it needs "
            "follow-up, and an injection after delivery as your doctor advises."
        ),
        "infection_reactive": "Please discuss this report with your doctor at your next visit.",
        "bp_recheck": (
            "This reading is 140/90 or above. Please sit and rest for 10 to 15 minutes, then "
            "take 2 readings one after the other and send me both."
        ),
        "bp_ok_after_recheck": (
            "Your repeat reading is below 140/90. Mention it at your next check-up. If your "
            "reading is 140/90 or above again on another day, please see a doctor that day."
        ),
        "bp_ok": "Mention this reading at your next check-up.",
        "bp_again": "If your reading is 140/90 or above again on another day, please see a doctor that day.",
    },
    "hi": {
        "hb_severe": (
            "आपका हीमोग्लोबिन बहुत कम है। डॉक्टर इलाज के लिए आपको बड़े अस्पताल, जैसे ज़िला अस्पताल, "
            "भेज सकते हैं।"
        ),
        "hb_severe_child": (
            "आपके बच्चे का हीमोग्लोबिन बहुत कम है। डॉक्टर इलाज के लिए बच्चे को बड़े अस्पताल, जैसे "
            "ज़िला अस्पताल, भेज सकते हैं।"
        ),
        "hb_preg_low": (
            "IFA (आयरन) की गोलियाँ जैसे दी गई हैं, वैसे लेती रहें। डॉक्टर या ANM आपका इलाज देखेंगी "
            "और 1 महीने बाद हीमोग्लोबिन फिर से जाँचेंगी। " + _IRON_FOODS["hi"]
        ),
        "hb_pp_moderate": (
            "IFA (आयरन) की गोलियाँ जैसे दी गई हैं, वैसे लेती रहें। आम तौर पर 2 महीने बाद हीमोग्लोबिन "
            "फिर से जाँचा जाता है। " + _IRON_FOODS["hi"]
        ),
        "hb_pp_mild": (
            "IFA (आयरन) की गोलियाँ जैसे दी गई हैं, वैसे लेती रहें। आम तौर पर 3 महीने बाद हीमोग्लोबिन "
            "फिर से जाँचा जाता है। " + _IRON_FOODS["hi"]
        ),
        "hb_child_moderate": (
            "आयरन (IFA) सिरप ठीक वैसे ही दें जैसे डॉक्टर या ANM ने लिखा है। आम तौर पर 2 महीने बाद "
            "बच्चे का हीमोग्लोबिन फिर से जाँचा जाता है।"
        ),
        "hb_child_mild": (
            "आयरन (IFA) सिरप ठीक वैसे ही दें जैसे डॉक्टर या ANM ने लिखा है। आम तौर पर 3 महीने बाद "
            "बच्चे का हीमोग्लोबिन फिर से जाँचा जाता है।"
        ),
        "gdm_high": "शुगर की जाँच के बारे में आज ही डॉक्टर से मिलें, ताकि खान-पान की योजना शुरू हो सके।",
        "gdm_repeat": "यह शुगर जाँच गर्भावस्था के 24 से 28 हफ़्ते में फिर से होती है।",
        "tsh_high": "थायरॉइड (TSH) के नतीजे के बारे में 1 से 2 हफ़्ते के अंदर डॉक्टर से मिलें।",
        "tsh_over_10": "थायरॉइड (TSH) के नतीजे के बारे में अगले कुछ दिनों में डॉक्टर से मिलें।",
        "tsh_low": "थायरॉइड (TSH) के नतीजे के बारे में डॉक्टर से बात करें, ख़ासकर अगर आप थायरॉइड की दवा लेती हैं।",
        "albumin_trace": "पेशाब में प्रोटीन (एल्ब्यूमिन) के नतीजे के बारे में अगली जाँच पर बताएँ।",
        "rh_negative": (
            "आपका ब्लड ग्रुप Rh नेगेटिव है। अगली जाँच पर यह ज़रूर बताएँ: इसमें आगे देखभाल और "
            "डिलीवरी के बाद डॉक्टर की सलाह से एक इंजेक्शन की ज़रूरत होती है।"
        ),
        "infection_reactive": "कृपया इस रिपोर्ट के बारे में अगली बार अपने डॉक्टर से बात करें।",
        "bp_recheck": (
            "यह रीडिंग 140/90 या उससे ज़्यादा है। कृपया 10 से 15 मिनट बैठकर आराम करें, फिर एक के "
            "बाद एक 2 रीडिंग लें और दोनों मुझे भेजें।"
        ),
        "bp_ok_after_recheck": (
            "आपकी दोबारा ली गई रीडिंग 140/90 से कम है। अगली जाँच पर इसे बताएँ। अगर किसी और दिन "
            "रीडिंग फिर 140/90 या ज़्यादा आए, तो उसी दिन डॉक्टर से मिलें।"
        ),
        "bp_ok": "अगली जाँच पर यह रीडिंग बताएँ।",
        "bp_again": "अगर किसी और दिन रीडिंग फिर 140/90 या ज़्यादा आए, तो उसी दिन डॉक्टर से मिलें।",
    },
}


def action_text(key: str, lang: str) -> str:
    return ACTIONS.get(lang, ACTIONS["en"])[key]


def range_text(key: str, lang: str) -> str:
    return RANGES.get(lang, RANGES["en"])[key]


__all__ = [
    "NOW",
    "TODAY",
    "SOON",
    "NEXT_VISIT",
    "OK",
    "BANNER_LEVEL",
    "Who",
    "Reading",
    "who_from_profile",
    "hb",
    "glucose_2h",
    "tsh",
    "bp",
    "bp_class",
    "urine_albumin",
    "bp_symptoms",
    "is_infection_test",
    "infection_reactive",
    "is_glucose_2h_after_75g",
    "is_rh_negative",
    "albumin_grade",
    "action_text",
    "range_text",
]
