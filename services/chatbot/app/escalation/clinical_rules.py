"""
Clinical red-flag rules from the client's "Clinician Rules" sheet (final review file).

A13: the rules are fixed checks outside the AI, the same for every user, and tested in
every release (tests/test_clinical_rules.py). Each rule names the sheet row it comes from.

Levels (A19):
  NOW   — go to hospital now (108 for transport)
  TODAY — see a doctor today
Rows' "next visit" and "home care" columns are not escalations: the model handles them,
guided by the home-care line of any rule that did fire.

Implemented so far: A2 (pregnancy, A2.1–A2.11) and A3 (after delivery, A3.1–A3.7). A4 / A14
(newborn and child) follow in tracker 9.3.

Detection is by word patterns in English, Hinglish and Hindi, so unusual phrasing can be
missed. Patterns are deliberately broad for NOW rules: a needless banner costs less than
a missed one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

NOW = "NOW"
TODAY = "TODAY"

# ---------------------------------------------------------------- word patterns


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


BLEEDING = _rx(
    r"\bbleed\w*|\bspotting\b|\bspots? of blood|blood (?:from|in) (?:my )?(?:vagina|private|down)|"
    r"\b(?:khoon|khun) (?:aa|nikal|gir|beh)\w*|\bbleeding (?:ho|aa)\w*|\bspotting (?:ho|aa)\w*|"
    r"\b(?:khoon|khun|bleeding) (?:nahi |nhi )?(?:ruk|band)\w*|"
    r"खून (?:आ|निकल|गिर|बह)|खून (?:नहीं )?(?:रुक|बंद)|ब्लीडिंग|स्पॉटिंग|रक्तस्राव"
)
# Bleeding that is not from the vagina: gums and nose bleed easily in pregnancy.
NOT_VAGINAL = _rx(
    r"\bgums?\b|\bnose\b|\bnak\b|\bnaak\b|मसूड|नाक|\bpiles\b|bawaseer|बवासीर|\bstool\b|\bpotty\b|"
    r"\bmal\b|मल |\burine\b|\bpeshab\b|पेशाब|\bcut\b|\bwound\b"
)
BABY_LESS_MOVEMENT = _rx(
    r"\b(?:baby|bach?c?h?a|bacha|fetus|foetus)\w*\s+(?:is\s+|has\s+)?(?:not|isn'?t|hasn'?t|nahi|nhi|nahin)\s+"
    r"(?:moving|moved|kick\w*|hil\w*|hal\w*)|"
    r"\b(?:less|reduced|decreased|fewer|no|lesser)\s+(?:fetal\s+|foetal\s+|baby'?s?\s+)?(?:movements?|kicks?)\b|"
    r"\b(?:movements?|kicks?)\s+(?:have\s+|has\s+|are\s+)?(?:reduced|decreased|stopped|slowed|less|fewer)|"
    r"\bnot\s+(?:feeling|felt)\s+(?:the\s+)?(?:baby|any)\s+(?:move|moving|movements?|kicks?)|"
    r"\b(?:baby|bach?c?h?a|bacha)\w*\s+(?:ka\s+|ki\s+)?(?:hil\w*|halchal|harkat)\s+(?:nahi|nhi|nahin|kam|band)|"
    r"\b(?:harkat|harakat|halchal|hal ?chal)\s+(?:kam|band|nahi|nhi)|\b(?:kick|lat)\s+(?:kam|nahi|nhi|band)|"
    r"हलचल\s+(?:कम|नहीं|बंद)|(?:बच्चा|बच्चे|बेबी)\s+(?:का\s+)?(?:हिल|हलचल|हिलना)\w*\s+(?:नहीं|कम|बंद)|"
    r"(?:किक|लात)\s+(?:कम|नहीं|बंद)"
)
SWELLING = _rx(r"\bswell\w*|\bswollen\b|\bpuffy\b|\bpuffiness\b|\bo?edema\b|\bsuj(?:an|en)\b|\bsooj\w*|सूजन|सूज")
ALL_OVER = _rx(
    r"\ball over\b|\bwhole body\b|\bentire body\b|\beverywhere\b|\bpoor[ae]? (?:sharir|shareer|badan|body)\b|"
    r"\bsaar[ae]? (?:sharir|shareer|badan)\b|पूरे (?:शरीर|बदन)|सारे शरीर|पूरा शरीर|पूरा बदन"
)
FACE_OR_HANDS = _rx(
    r"\bface\b|\bhands?\b|\bfingers?\b|\bchehr[ae]\b|\bmunh\b|\bmuh\b|\bhaath\b|\bhath\b|\bungli\w*|"
    r"चेहर|मुंह|मुँह|हाथ|उंगल|उँगल"
)
SUDDEN = _rx(r"\bsudden\w*|\bsuddenly\b|\bachanak\b|अचानक|\bovernight\b|\bek din mein\b|\btoday\b|\baaj\b|आज")
ONE_LEG = _rx(
    r"\bone (?:leg|calf|foot)\b|\b(?:left|right) (?:leg|calf)\b|\bek (?:pair|paer|taang|tang)\b|एक (?:पैर|टांग|टाँग)"
)
PAIN = _rx(r"\bpain\w*|\bhurt\w*|\bache\w*|\bdard\b|\bdukh\w*|दर्द|दुख")
HEADACHE = _rx(r"\bhead ?ache\w*|\bmigraine\b|\bs[ia]r ?dard\b|\bs[ia]r (?:me|mein|mai) dard\b|सिर ?दर्द|सिर में दर्द|सरदर्द")
STRONG = _rx(
    r"\bsevere\b|\bbad\b|\bterrible\b|\bworst\b|\bintense\b|\bunbearable\b|\bbahut\b|\bbohot\b|\bbahot\b|"
    r"\btez\b|\btej\b|बहुत|तेज़|तेज"
)
PERSISTENT = _rx(
    r"\bnot going\b|\bwon'?t go\b|\bdoesn'?t go\b|\bnot (?:getting )?better\b|\beven after (?:rest|resting|sleep|sleeping|medicine)|"
    r"\bsince (?:yesterday|morning|last night|\d+)|\bfor (?:\d+|two|three|many|several) (?:hours|days)\b|"
    r"\bja nahi raha\b|\bthik nahi ho\w*|\bkam nahi ho\w*|\bjaa? nahi rah\w*|आराम (?:के बाद )?भी|ठीक नहीं|"
    r"कम नहीं (?:हो|हुआ)|जा नहीं रहा|\bkal se\b|कल से|\bsubah se\b|सुबह से"
)
VISION = _rx(
    r"\bvision\b|\bblurr?(?:ed|y)\b|\bseeing (?:spots|stars|flashes)|\bdhundh?la\b|\bdhundhla\b|"
    r"\b(?:aankhon|ankhon) ke (?:aage|samne) andhera|धुंधला|आ[ंँ]खों के (?:आगे|सामने) अंधेरा|"
    r"\bcan'?t see (?:properly|clearly)\b|dikhai (?:kam|nahi) de"
)
FITS = _rx(
    r"\bseizures?\b|\bconvuls\w*|\b(?:having|had|getting|got) (?:a )?fits?\b|\bfits? (?:aa|aaye|aate|aane|pad)\w*|"
    r"\bdaura pad\w*|\bmirgi\b|दौरा पड़|मिर्गी"
)
VOMITING = _rx(r"\bvomit\w*|\bthrow\w* up\b|\bpuk(?:e|ed|es|ing)\b|\bult[ie]+\b|\bulatee\b|उल्टी|उलटी")
KEEPS_NOTHING_DOWN = _rx(
    r"(?:can'?t|cannot|unable to|not able to) keep (?:anything|any food|any water|water|food|even water|liquids?)(?: down)?|"
    r"\beverything comes (?:back|out)\b|\b(?:pani|paani|khana|kuch) bhi (?:nahi |nhi )?(?:ruk|tik|pach)\w*|"
    r"(?:पानी|कुछ|खाना) भी (?:नहीं )?(?:रुक|टिक|पच)"
)
VOMITING_BLOOD = _rx(
    r"\bvomit\w* (?:with )?blood|\bblood in (?:my )?vomit|\b(?:khoon|khun) ki ult|\bult[ie]+ (?:me|mein) (?:khoon|khun)|"
    r"खून की उल्टी|उल्टी में खून"
)
DIZZY = _rx(r"\bdizz\w*|\blight-?headed\b|\bgiddy\b|\bgiddiness\b|\bchakk?ar\b|चक्कर")
FEVER = _rx(r"\bfever\w*|\bbukh?aa?r\b|बुखार")
HIGH_FEVER = _rx(
    r"\bhigh (?:fever|temperature)\b|\b(?:very|bahut|bohot|tez|tej) (?:high )?(?:fever|bukh?aa?r)\b|तेज़? बुखार|"
    r"बहुत (?:तेज़? )?बुखार|\b10[2-5](?:\.\d)?\s*(?:°\s*f?|degrees?|f\b)|\b(?:39|40|41)(?:\.\d)?\s*(?:°\s*c?|degrees? c)|"
    # A number with no unit, next to the word fever ("103 fever", "bukhar 102", "102 बुखार").
    r"\b10[2-5](?:\.\d)?\s*(?:ka |ki )?(?:fever|temp\w*|bukh?aa?r)\b|\b(?:fever|temp\w*|bukh?aa?r)\s*(?:is |of |hai )?10[2-5]\b|"
    r"\b10[2-5](?:\.\d)?\s*(?:डिग्री\s*)?(?:का |की )?बुखार|बुखार\s*(?:है\s*)?10[2-5]"
)
ABDOMINAL_PAIN = _rx(
    r"\b(?:stomach|abdomen|abdominal|belly|tummy)\s*(?:pain|ache|cramp\w*)|\bpain in (?:my |the )?(?:lower )?"
    r"(?:stomach|abdomen|belly|tummy)\b|\bpet (?:me |mein |mai |ke neeche )?(?:dard|marod)\b|\bpet ?dard\b|"
    r"पेट (?:में |के नीचे )?(?:दर्द|मरोड़)|पेट ?दर्द"
)
STRONG_ABDOMINAL_PAIN = _rx(
    r"\b(?:severe|bad|terrible|worst|intense|unbearable|sharp|bahut|bohot|tez|tej)\s+(?:\w+\s+){0,2}?"
    r"(?:stomach|abdominal|abdomen|belly|tummy|pet)\b|"
    r"\b(?:stomach|abdominal|belly|tummy|pet)\s+(?:\w+\s+){0,2}?(?:pain|dard)\s+(?:is\s+)?"
    r"(?:severe|unbearable|very bad|bahut tez|bahut zyada)|"
    r"\bpet (?:me|mein|mai) (?:bahut |bohot |bahot )?(?:tez|tej|zyada|jyada|bahut) dard\b|"
    r"पेट (?:में )?(?:बहुत |तेज़? )+दर्द|(?:बहुत|तेज़?) पेट ?दर्द|पेट में (?:बहुत )?तेज़? दर्द"
)
LABOUR = _rx(
    r"\blabou?r pains?\b|\bcontractions?\b|\b(?:dard|pains?) (?:uth|aa) rah\w*|\bprasav (?:peeda|pida)\b|"
    r"प्रसव पीड़ा|लेबर पेन|दर्द उठ रहे|\bgoing into labou?r\b|\bin labou?r\b"
)
WATER_BREAKING = _rx(
    r"\bwater (?:has )?(?:broke|broken|break|breaking)\b|\b(?:leaking|leak of|gush of|trickle of) (?:water|fluid)\b|"
    r"\bfluid (?:is )?(?:leaking|coming)\b|\b(?:pani|paani) (?:gir|nikal|beh)\w* (?:raha|gaya|rha|rhi|rahi)\b|"
    r"पानी (?:गिर|निकल|बह) (?:रहा|गया|रही)|\bthaili fat\w*|थैली फट"
)
TIGHTENING = _rx(
    r"\btighten\w*|\btightness in (?:my )?(?:belly|stomach|abdomen|tummy)\b|\bhardening\b|\bbraxton\b|"
    r"\bpet (?:tight|kada|kadak|sakht)\b|पेट (?:सख्त|कड़ा|टाइट)"
)
BURNING_URINE = _rx(
    r"\bburn\w* (?:while|when|during|after) (?:peeing|urinating|passing urine|i pee)|\bburning (?:urine|urination|pee)\b|"
    r"\bpain(?:ful)? (?:while|when|during) (?:peeing|urinating|passing urine)\b|\bpeshab (?:me|mein|karte (?:waqt|samay|time)) jalan\b|"
    r"\burine (?:me|mein) jalan\b|पेशाब (?:में|करते समय|करते वक्त|करते वक़्त) जलन|\buti\b|urine infection"
)
LESS_URINE = _rx(
    r"\b(?:less|very little|reduced|not (?:much|passing|enough)) (?:urine|pee)\b|\bpassing (?:less|very little|no) urine\b|"
    r"\bpeshab (?:kam|nahi|nhi) (?:aa|ho)\w*|\b(?:kam|bahut kam) peshab\b|पेशाब (?:कम|नहीं) (?:आ|हो)"
)
DISCHARGE = _rx(r"\bdischarge\b|\bwhite (?:water|paani|pani)\b|\bsafed (?:paani|pani)\b|सफेद पानी|सफ़ेद पानी|डिस्चार्ज|\bleuc?orr?h")
ABNORMAL_DISCHARGE = _rx(
    r"\bitch\w*|\bsmell\w*|\bodou?r\b|\bgreen\w*|\byellow\w*|\bgr[ae]y\b|\bcurd\w*|\bcottage cheese\b|\bfoul\b|"
    r"\bkhujli\b|\bbadbu\b|\bbadboo\b|बदबू|खुजली|हरा|पीला|गंध"
)
ITCHING_ALL_OVER = _rx(
    r"\bitch\w*\s+(?:all over|everywhere)|\bitch\w*\s+(?:on|over|in)\s+(?:my\s+)?(?:whole|entire)\s+body\b|"
    r"\b(?:whole|entire) body (?:is )?itch\w*|\bitchy (?:all over|everywhere)\b|"
    r"\bpoor[ae]? (?:sharir|shareer|badan|body) (?:me|mein|mai) khujli\b|\bsab jagah khujli\b|"
    r"पूरे (?:शरीर|बदन) में खुजली|हर जगह खुजली|सारे शरीर में खुजली"
)
BREATHLESS = _rx(
    r"\bshort(?:ness)? of breath\b|\bbreathless\w*|\bcan'?t breathe\b|\bcannot breathe\b|\bunable to breathe\b|"
    r"\b(?:difficulty|trouble|struggling|hard) (?:in )?breathing\b|\bsaa?ns (?:lene )?(?:me|mein|mai) (?:taklee?f|dikk?at|pareshani)|"
    r"\bsaa?ns (?:phool|ful)\w*|सा[ंँ]स (?:लेने )?में (?:तकलीफ|तकलीफ़|दिक्कत|परेशानी)|सा[ंँ]स फूल"
)
ON_EFFORT = _rx(
    r"\bwhen (?:i )?(?:walk|climb)\w*|\bwhile (?:walking|climbing|working)\b|\bon (?:the )?stairs\b|\bafter (?:walking|climbing|work)\b|"
    r"\bchalne (?:par|pe|se)\b|\bseedhi\w*|\bsidhi\w*|चलने (?:पर|से)|सीढ़ी|सीढ़िय"
)
CHEST_PAIN = _rx(r"\bchest pain\b|\bpain in (?:my )?chest\b|\b(?:seene|sine|chhati|chaati) (?:me|mein|mai) dard\b|(?:सीने|छाती) में दर्द")
FAST_HEARTBEAT = _rx(
    r"\bheart\s?(?:beat)?\s+(?:is\s+)?(?:racing|pounding|beating (?:very )?fast|very fast)\b|\bpalpitations?\b|"
    r"\bdhadkan (?:bahut )?(?:tez|tej|badh)\w*|धड़कन (?:बहुत )?(?:तेज़?|बढ़)"
)
VERY_PALE = _rx(r"\bvery pale\b|\bturned pale\b|\bbahut (?:peeli|pili|safed) pad\w*|पीली पड़|सफ़ेद पड़|सफेद पड़")
FAINTING = _rx(r"\bfaint(?:ed|ing)\b|\bpassed out\b|\bpass(?:ing)? out\b|\bunconscious\b|\bblacked out\b|\bbehosh\w*|बेहोश")

# Negation right before the symptom ("no bleeding", "without fever", "बिना दर्द") or
# right after it ("bleeding nahi ho rahi", "बुखार नहीं है").
_NEG_BEFORE = _rx(r"(?:\bno\b|\bnot\b|\bnever\b|\bwithout\b|\bbina\b|बिना)\W*(?:\w+\W+){0,1}$")
# Hindi negation follows the word ("bukhar nahi hai", "बुखार नहीं है"), but "nahi ruk raha"
# / "नहीं रुक रहा" (won't stop) is the opposite and must still count.
_NEG_AFTER = _rx(
    r"^\s*(?:(?:ho|hai|hua|hui|aa|aaya|है|हो|हुआ|हुई|आ)\s+)?(?:nahi|nhi|nahin|नहीं)(?![\w\u0900-\u097F])"
    r"(?!\s*(?:ruk|band|tham|kam|रुक|बंद|थम|कम))"
)


# BUG-036: a fever she describes as a habit or a "what if" ("bachche ko tike ke baad
# bukhar aa jata hai", "usually gets a fever", "agar bukhar ho") is not a fever now, so
# it raises no banner. Fever only: any other recurring symptom is still escalated.
_HABITUAL_AFTER = _rx(
    r"^\s*(?:bhi\s+|भी\s+)?(?:"
    r"(?:aa?|ho)\s*ja(?:ta|ti|te)\b|(?:aata|aati|aate|hota|hoti|hote)\s+h(?:ai|e|ain)\b|"
    r"(?:आ|हो)\s*जा(?:ता|ती|ते)|(?:आता|आती|आते|होता|होती|होते)\s+(?:है|हैं)"
    r")"
)
_HABITUAL_BEFORE = _rx(
    r"(?:\busually\b|\balways\b|\boften\b|\bevery ?time\b|\bwhenever\b|\btends? to\b|\bif\b|\bin case\b|"
    r"\bhamesha\b|\bhar (?:baar|bar)\b|\bjab bhi\b|\bagar\b|हमेशा|हर बार|जब भी|अगर)"
)


def _habitual(text: str, m: re.Match) -> bool:
    before = text[max(0, m.start() - 40) : m.start()]
    after = text[m.end() : m.end() + 25]
    return bool(_HABITUAL_AFTER.search(after) or _HABITUAL_BEFORE.search(before))


def _found(rx: re.Pattern, text: str, negatable: bool = True) -> bool:
    """The pattern matches somewhere in the text and that mention is not negated."""
    fever = rx is FEVER or rx is HIGH_FEVER
    for m in rx.finditer(text):
        if fever and _habitual(text, m):
            continue
        if not negatable:
            return True
        before = text[max(0, m.start() - 25) : m.start()]
        after = text[m.end() : m.end() + 25]
        if _NEG_BEFORE.search(before) or _NEG_AFTER.search(after):
            continue
        return True
    return False


def _vaginal_bleeding(text: str) -> bool:
    """A bleeding mention that is not about gums, nose, piles, stool, urine or a cut nearby."""
    for m in BLEEDING.finditer(text):
        if _found(BLEEDING, text[max(0, m.start() - 25) : m.end() + 25]) is False:
            continue
        near = text[max(0, m.start() - 30) : m.end() + 30]
        if not NOT_VAGINAL.search(near):
            return True
    return False


# A symptom about an older child, not about her or her pregnancy: those rows are A4 / A14
# (tracker 9.3). "Baby" alone is ambiguous in pregnancy, so it does not count here.
BORN_CHILD = _rx(
    r"\b(?:my |meri |mera |mere )?(?:son|daughter|toddler|beta|beti|elder (?:one|child))\b|"
    r"\b\d+\s*(?:months?|mahine|year|years|saal)\s*(?:old|ka|ki|ke)\b(?!\s*(?:pregnan|garbh))|बेटा|बेटी|"
    r"\d+\s*(?:महीने|साल)\s*(?:का|की|के)(?!\s*(?:गर्भ|प्रेग))"
)

# ---------------------------------------------------------------- rules


@dataclass(frozen=True)
class Finding:
    rule: str  # sheet row, e.g. "A2.1"
    level: str  # NOW | TODAY
    label: str  # what the banner names, English
    label_hi: str
    home_care: str  # the sheet's home-care column, for the model


@dataclass(frozen=True)
class _Rule:
    rule: str
    level: str
    label: str
    label_hi: str
    home_care: str
    check: Callable[[str, Optional[int]], bool]


def _week_at_least(week: Optional[int], n: int) -> bool:
    # Week not known: apply the rule (safer to escalate than to miss).
    return week is None or week >= n


def _week_below(week: Optional[int], n: int) -> bool:
    return week is None or week < n


_A2: List[_Rule] = [
    # A2.1 Bleeding: any vaginal bleeding, any stage, any amount → Now.
    _Rule(
        "A2.1", NOW, "bleeding during pregnancy", "गर्भावस्था में खून आना",
        "None: any bleeding needs a doctor. Rest and note the amount until seen.",
        # BUG-018 (UAT S-06): "I am soaking a pad every hour" names no bleeding word, so
        # the pad and heavy-bleeding phrases of A3.1 count here too.
        lambda t, w: _vaginal_bleeding(t)
        or bool(_found(SOAKING_PAD, t))
        or bool(_found(HEAVY_BLEEDING, t, negatable=False)),
    ),
    # A2.2 Baby movements: reduced or no movement → Now.
    _Rule(
        "A2.2", NOW, "less movement of the baby", "बच्चे की हलचल कम होना",
        "Lie on her left side and pay attention to the movements; if still reduced, go to hospital.",
        lambda t, w: _found(BABY_LESS_MOVEMENT, t, negatable=False),
    ),
    # A2.3 Swelling all over, or any swelling with headache, blurred vision or fits → Now.
    _Rule(
        "A2.3", NOW, "swelling all over the body", "पूरे शरीर में सूजन",
        "Feet up when sitting, lie on her left side, avoid standing for long.",
        lambda t, w: _found(SWELLING, t) and bool(ALL_OVER.search(t)),
    ),
    _Rule(
        "A2.3", NOW, "swelling with headache", "सूजन के साथ सिरदर्द",
        "Feet up when sitting, lie on her left side, avoid standing for long.",
        lambda t, w: _found(SWELLING, t) and _found(HEADACHE, t),
    ),
    _Rule(
        "A2.3", NOW, "swelling with blurred vision", "सूजन के साथ धुंधला दिखना",
        "Feet up when sitting, lie on her left side, avoid standing for long.",
        lambda t, w: _found(SWELLING, t) and _found(VISION, t),
    ),
    # A2.3 Sudden swelling of face or hands; one leg swollen and painful → Today.
    _Rule(
        "A2.3", TODAY, "sudden swelling of the face or hands", "चेहरे या हाथों में अचानक सूजन",
        "Feet up when sitting, lie on her left side, avoid standing for long, comfortable footwear.",
        lambda t, w: _found(SWELLING, t) and bool(FACE_OR_HANDS.search(t)) and bool(SUDDEN.search(t)),
    ),
    _Rule(
        "A2.3", TODAY, "one leg swollen and painful", "एक पैर में सूजन और दर्द",
        "Feet up when sitting; no rubbing or massaging the leg until seen.",
        lambda t, w: _found(SWELLING, t) and bool(ONE_LEG.search(t)) and _found(PAIN, t),
    ),
    # A2.4 Severe headache with blurred vision, or fits → Now.
    _Rule(
        "A2.4", NOW, "headache with blurred vision", "सिरदर्द के साथ धुंधला दिखना",
        "Rest, fluids, regular meals.",
        lambda t, w: _found(HEADACHE, t) and _found(VISION, t),
    ),
    _Rule(
        "A2.4", NOW, "fits", "दौरा पड़ना", "None: fits need a doctor now.",
        lambda t, w: _found(FITS, t),
    ),
    # A2.4 Headache not relieved by rest (especially after 20 weeks) → Today.
    _Rule(
        "A2.4", TODAY, "a headache that is not going away", "सिरदर्द जो ठीक नहीं हो रहा",
        "Rest, fluids, regular meals; get her blood pressure checked.",
        lambda t, w: _found(HEADACHE, t) and (bool(PERSISTENT.search(t)) or bool(STRONG.search(t))),
    ),
    # A2.5 Cannot keep anything down including water; vomiting blood → Now.
    _Rule(
        "A2.5", NOW, "not keeping even water down", "पानी भी न रुकना",
        "Sip fluids slowly until seen.",
        lambda t, w: bool(KEEPS_NOTHING_DOWN.search(t)),
    ),
    _Rule(
        "A2.5", NOW, "vomiting blood", "खून की उल्टी", "None: go to hospital now.",
        lambda t, w: bool(VOMITING_BLOOD.search(t)),
    ),
    # A2.5 New vomiting with dizziness after 20 weeks; vomiting with fever or pain → Today.
    _Rule(
        "A2.5", TODAY, "vomiting with dizziness", "उल्टी के साथ चक्कर",
        "Small frequent meals, sip fluids, sit or lie down when dizzy.",
        lambda t, w: _found(VOMITING, t) and _found(DIZZY, t) and _week_at_least(w, 20),
    ),
    _Rule(
        "A2.5", TODAY, "vomiting with fever", "उल्टी के साथ बुखार",
        "Small frequent meals, sip fluids.",
        lambda t, w: _found(VOMITING, t) and _found(FEVER, t),
    ),
    _Rule(
        "A2.5", TODAY, "vomiting with belly pain", "उल्टी के साथ पेट दर्द",
        "Small frequent meals, sip fluids.",
        lambda t, w: _found(VOMITING, t) and _found(ABDOMINAL_PAIN, t),
    ),
    # A2.6 Severe abdominal pain; labour pain before term; water breaking → Now.
    _Rule(
        "A2.6", NOW, "severe pain in the belly", "पेट में तेज़ दर्द",
        "Rest and change position until seen.",
        lambda t, w: _found(STRONG_ABDOMINAL_PAIN, t),
    ),
    _Rule(
        "A2.6", NOW, "labour pains before term", "समय से पहले प्रसव पीड़ा",
        "None: go to hospital now.",
        lambda t, w: _found(LABOUR, t) and _week_below(w, 37),
    ),
    _Rule(
        "A2.6", NOW, "water leaking or breaking", "पानी निकलना या थैली फटना",
        "None: go to hospital now.",
        lambda t, w: _found(WATER_BREAKING, t),
    ),
    # A2.6 Regular tightening before 37 weeks; pain with fever or burning urine → Today.
    _Rule(
        "A2.6", TODAY, "belly tightening before term", "समय से पहले पेट सख्त होना",
        "Rest, change position.",
        lambda t, w: _found(TIGHTENING, t) and _week_below(w, 37),
    ),
    _Rule(
        "A2.6", TODAY, "belly pain with fever", "पेट दर्द के साथ बुखार",
        "Rest, fluids.",
        lambda t, w: _found(ABDOMINAL_PAIN, t) and _found(FEVER, t),
    ),
    _Rule(
        "A2.6", TODAY, "belly pain with burning urine", "पेट दर्द के साथ पेशाब में जलन",
        "Rest, fluids.",
        lambda t, w: _found(ABDOMINAL_PAIN, t) and _found(BURNING_URINE, t),
    ),
    # A2.7 Fever: high fever → Now; any fever → Today.
    _Rule(
        "A2.7", NOW, "high fever", "तेज़ बुखार",
        "Fluids, rest, light clothing, lukewarm sponging.",
        lambda t, w: _found(HIGH_FEVER, t),
    ),
    _Rule(
        "A2.7", TODAY, "fever", "बुखार",
        "Fluids, rest, light clothing, lukewarm sponging.",
        lambda t, w: _found(FEVER, t),
    ),
    # A2.8 Breathless at rest; chest pain; fast heartbeat with dizziness → Now.
    _Rule(
        "A2.8", NOW, "difficulty in breathing", "सांस लेने में तकलीफ़",
        "None: breathlessness at rest needs a doctor now.",
        # Breathlessness without an effort word is treated as "at rest".
        lambda t, w: _found(BREATHLESS, t) and not ON_EFFORT.search(t),
    ),
    _Rule(
        "A2.8", NOW, "chest pain", "सीने में दर्द", "None: chest pain needs a doctor now.",
        lambda t, w: _found(CHEST_PAIN, t),
    ),
    _Rule(
        "A2.8", NOW, "fast heartbeat with dizziness", "तेज़ धड़कन के साथ चक्कर",
        "Sit or lie down until seen.",
        lambda t, w: _found(FAST_HEARTBEAT, t) and _found(DIZZY, t),
    ),
    _Rule(
        "A2.8", NOW, "fainting", "बेहोशी", "Lie down on her left side until seen.",
        lambda t, w: _found(FAINTING, t),
    ),
    # A2.8 Breathless on mild effort; very pale → Today.
    _Rule(
        "A2.8", TODAY, "breathlessness on mild effort", "थोड़ा चलने पर सांस फूलना",
        "Keep taking IFA as given, iron-rich foods, rest.",
        lambda t, w: _found(BREATHLESS, t) and bool(ON_EFFORT.search(t)),
    ),
    _Rule(
        "A2.8", TODAY, "looking very pale", "बहुत पीला पड़ना",
        "Keep taking IFA as given, iron-rich foods, rest.",
        lambda t, w: _found(VERY_PALE, t),
    ),
    # A2.9 Burning when passing urine, or passing less urine → Today.
    _Rule(
        "A2.9", TODAY, "burning when passing urine", "पेशाब में जलन",
        "Drink enough water, do not hold urine.",
        lambda t, w: _found(BURNING_URINE, t),
    ),
    _Rule(
        "A2.9", TODAY, "passing less urine", "कम पेशाब आना",
        "Drink enough water, do not hold urine.",
        lambda t, w: _found(LESS_URINE, t, negatable=False),
    ),
    # A2.10 Abnormal discharge (itching, bad smell, change in colour) → Today.
    _Rule(
        "A2.10", TODAY, "unusual vaginal discharge", "असामान्य सफेद पानी",
        "Cotton underwear, keep the area clean and dry, no douching.",
        lambda t, w: _found(DISCHARGE, t) and _found(ABNORMAL_DISCHARGE, t),
    ),
    # A2.11 Itching all over the body → Today.
    _Rule(
        "A2.11", TODAY, "itching all over the body", "पूरे शरीर में खुजली",
        "Loose cotton clothes, moisturiser on dry skin, avoid very hot baths.",
        lambda t, w: _found(ITCHING_ALL_OVER, t),
    ),
]

# Rows that are about her pregnancy even when a born child is mentioned in the same message.
_ALWAYS_HERS = {"A2.1", "A2.2", "A2.6"}


def _run(rules: List[_Rule], text: str, week: Optional[int], skip: Callable[[_Rule], bool]) -> List[Finding]:
    """
    Apply rules: one finding per row and label, NOW before TODAY; a TODAY finding of a row
    is dropped when the same row already fired NOW, and a label already contained in
    another ("fever" in "vomiting with fever") is not named twice.
    """
    out: List[Finding] = []
    seen = set()
    for r in rules:
        if skip(r) or not r.check(text, week):
            continue
        if r.level == TODAY and (r.rule, NOW) in seen:
            continue
        key = (r.rule, r.label)
        if key in seen:
            continue
        seen.add(key)
        seen.add((r.rule, r.level))
        out.append(Finding(r.rule, r.level, r.label, r.label_hi, r.home_care))
    out = [f for f in out if not any(f is not g and f.label in g.label for g in out)]
    out.sort(key=lambda f: 0 if f.level == NOW else 1)
    return out


def assess_pregnancy(text: str, week: Optional[int], about_child: Optional[bool] = None) -> List[Finding]:
    """
    A2 rules for a pregnant woman's message. `week` is her week of pregnancy, or None
    when it is not known (week-dependent rules then apply). `about_child`: the message is
    about her born child, not her (rows that can only be hers still apply).
    """
    text = text or ""
    if about_child is None:
        about_child = bool(BORN_CHILD.search(text))
    return _run(_A2, text, week, lambda r: about_child and r.rule not in _ALWAYS_HERS)


# ---------------------------------------------------------------- A3: after delivery

SOAKING_PAD = _rx(
    r"\bsoak\w* (?:through )?(?:a |one |my |the |\d+ |two |three )?pads?\b|\bpads? (?:every|each|in an?|per|within an?) hour|"
    r"\b(?:ghante|ghanta) (?:me|mein|mai) (?:ek |1 )?pad|\bpad (?:jaldi )?bhar ja\w*|घंटे में (?:एक |1 )?पैड|पैड (?:जल्दी )?भर (?:जा|जाता|गया)"
)
LARGE_CLOTS = _rx(
    r"\b(?:large|big|huge|golf[- ]?ball|lemon)[- ](?:sized )?(?:blood )?clots?\b|\bclots? (?:as big as|the size of)|"
    r"\bbade (?:bade )?(?:thakke|clots?)\b|बड़े (?:बड़े )?(?:थक्के|क्लॉट)"
)
HEAVY_BLEEDING = _rx(
    r"\bheavy bleeding\b|\bbleeding (?:very )?(?:heavily|a lot|too much|non-?stop)\b|\b(?:lot of|excessive|severe|profuse) bleeding\b|"
    r"\b(?:bahut|bohot|bohut|kaafi|bahot) (?:zyada |jyada |jada )?(?:khoon|bleeding|blood)\b|\b(?:khoon|bleeding) (?:nahi |nhi )?ruk\w*|"
    r"बहुत (?:ज़्यादा |ज्यादा )?(?:खून|ब्लीडिंग|रक्तस्राव)|(?:खून|ब्लीडिंग) (?:नहीं )?रुक"
)
BLEEDING_AGAIN = _rx(
    r"\bbleeding (?:has )?(?:increased|is increasing|started again|came back|has come back|returned|got heavier|is getting heavier)\b|"
    r"\b(?:bright|fresh) red (?:blood|bleeding)\b|\b(?:phir se|fir se|dobara) (?:bleeding|khoon|blood)\b|"
    r"\bbleeding (?:phir se|fir se|dobara)\b|\bbleeding (?:badh|bad) (?:gayi|gai|rahi)\b|"
    r"(?:फिर से|दोबारा) (?:खून|ब्लीडिंग)|(?:खून|ब्लीडिंग) (?:फिर से|दोबारा|बढ़)"
)
FOUL_SMELL = _rx(r"\b(?:foul|bad|strange|rotten)[- ]?smell\w*|\bsmelly\b|\bstinks?\b|\bbadbu\b|\bbadboo\b|\bdurgandh\b|बदबू|दुर्गंध")
DOWN_THERE = _rx(
    r"\bdischarge\b|\bbleeding\b|\blochia\b|\bvagina\w*|\bprivate part\b|\bdown there\b|\bkhoon\b|\bpaani\b|\bpani\b|"
    r"स्राव|खून|डिस्चार्ज|पानी|योनि"
)
CHILLS = _rx(r"\bchills?\b|\bshiver\w*|\brigors?\b|\bkaanp\w*|\bkapkapi\b|\bthand lag\w*|ठंड लग|कंपकंपी|काँप|कांप")
STITCHES = _rx(
    r"\bstitch\w*|\bsutures?\b|\bincision\b|\bwound\b|\b(?:c-?section|caesarean|cesarean|operation)\s+(?:cut|scar|wound|site)\b|"
    r"\btaa?nk\w*|\btanke\b|टांक|टाँक|घाव|\bchira\b|\bcheera\b"
)
WOUND_OPENING = _rx(r"\bopen\w*|\bcame apart\b|\bsplit\w*|\bburst\b|\bkhul\w*|खुल|फट")
WOUND_INFECTED = _rx(
    r"\bpus\b|\bredness\b|\bred\b|\bswollen\b|\bhot\b|\bsmell\w*|\boozing\b|\bpaak\b|\bpas\b|\bmawad\b|"
    r"pain (?:is )?(?:getting )?(?:worse|increasing|more)|\bincreasing pain\b|\bdard badh\w*|"
    r"मवाद|पीप|लाल|सूजन|बदबू|दर्द बढ़"
)
HIGH_BP = _rx(
    r"\b1[4-9]\d\s*/\s*(?:9\d|1[0-4]\d)\b|\bhigh (?:bp|blood pressure)\b|\b(?:bp|blood pressure) (?:is )?(?:high|badha|badh gaya|zyada)\b|"
    r"बीपी (?:हाई|बढ़|ज़्यादा)|ब्लड प्रेशर (?:हाई|बढ़)"
)
LEGS_FACE_HANDS = _rx(
    r"\blegs?\b|\bfeet\b|\bfoot\b|\bankles?\b|\bpair\b|\bpairon\b|\bface\b|\bhands?\b|\bchehr[ae]\b|\bhaath\b|पैर|टांग|चेहर|हाथ"
)
BREAST = _rx(r"\bbreasts?\b|\bnipples?\b|\bstan\b|\bboobs?\b|स्तन|छाती में गांठ|\bdoodh ki gaanth\b")
BREAST_LUMP = _rx(
    r"\blump\b|\bgaa?nth\b|\bhard (?:area|spot|part|lump)\b|\bred\b|\bhot\b|\bgaram\b|\bswollen\b|गांठ|गाँठ|लाल|गर्म|गरम|सख्त"
)
CANT_PASS_URINE = _rx(
    r"(?:can'?t|cannot|unable to|not able to) (?:pass urine|pee|urinate)|\bno urine (?:since|for)\b|"
    r"\bpeshab (?:nahi|nhi|bilkul nahi) (?:ho|aa|utar) (?:raha|rahi|pa)\w*|पेशाब (?:नहीं|बिल्कुल नहीं) (?:हो|आ|उतर) (?:रहा|रही|पा)"
)
# Talking about herself ("I have…", "mujhe…"): a maternal row applies even when the
# baby is named in the same message ("since my baby was born I have fever").
FIRST_PERSON = _rx(r"\bI\b|\bI'm\b|\bI've\b|\bme\b|\bmujhe\b|\bmujhko\b|\bmain\b|\bmai\b|मुझे|मुझको|मैं")
BABY = _rx(
    r"\bbab(?:y|ies)\b|\bnewborn\b|\binfant\b|\bbach?c?h?[ae]\b|\bbacch[ae]\b|\bbeta\b|\bbeti\b|\bson\b|\bdaughter\b|"
    r"बच्च|शिशु|बेबी|बेटा|बेटी"
)


def about_baby(text: str) -> bool:
    """After delivery: the message is about her baby, not about her."""
    return bool(BABY.search(text or "")) and not FIRST_PERSON.search(text or "")


def _first_6_weeks(week: Optional[int]) -> bool:
    # The postpartum week label counts the delivery week as week 1: 6 weeks after
    # delivery is label 7. Week not known: apply.
    return week is None or week <= 7


_A3: List[_Rule] = [
    # A3.1 Bleeding: soaking a pad in an hour; large clots; bleeding with dizziness or fainting → Now.
    _Rule("A3.1", NOW, "soaking a pad in an hour", "एक घंटे में पैड भीग जाना",
          "Lie down, keep changing pads and note how many until seen.",
          lambda t, w: _found(SOAKING_PAD, t) or _found(HEAVY_BLEEDING, t, negatable=False)),
    _Rule("A3.1", NOW, "passing large clots", "खून के बड़े थक्के",
          "Lie down until seen.",
          lambda t, w: _found(LARGE_CLOTS, t)),
    _Rule("A3.1", NOW, "bleeding with dizziness or fainting", "खून आने के साथ चक्कर या बेहोशी",
          "Lie down until seen.",
          lambda t, w: _found(BLEEDING, t) and (_found(DIZZY, t) or _found(FAINTING, t))),
    # A3.1 Bleeding that increases again or turns bright red after slowing → Today.
    _Rule("A3.1", TODAY, "bleeding that has increased again", "खून फिर से बढ़ना",
          "Rest, change pads often, keep clean.",
          lambda t, w: _found(BLEEDING_AGAIN, t)),
    # A3.1 / A3.2 Foul-smelling discharge → Today.
    _Rule("A3.2", TODAY, "foul-smelling discharge", "बदबूदार स्राव",
          "Rest, fluids, keep the area clean.",
          lambda t, w: _found(FOUL_SMELL, t) and bool(DOWN_THERE.search(t)) and not STITCHES.search(t)),
    # A3.2 Fever: high fever with chills → Now; any fever → Today.
    _Rule("A3.2", NOW, "high fever with chills", "ठंड लगकर तेज़ बुखार",
          "Fluids, rest, hygiene.",
          lambda t, w: _found(FEVER, t) and (bool(CHILLS.search(t)) or _found(HIGH_FEVER, t))),
    _Rule("A3.2", TODAY, "fever", "बुखार",
          "Fluids, rest, hygiene.",
          lambda t, w: _found(FEVER, t)),
    # A3.3 Stitches: wound opening with heavy bleeding → Now; pus, redness, more pain, smell → Today.
    _Rule("A3.3", NOW, "stitches opening with bleeding", "टांके खुलना और खून आना",
          "Press a clean cloth on it and go to hospital now.",
          lambda t, w: bool(STITCHES.search(t)) and bool(WOUND_OPENING.search(t)) and _found(BLEEDING, t)),
    _Rule("A3.3", TODAY, "signs of infection at the stitches", "टांकों में संक्रमण के लक्षण",
          "Keep the stitches clean and dry, warm-water sitz bath, avoid constipation.",
          lambda t, w: bool(STITCHES.search(t)) and _found(WOUND_INFECTED, t)),
    # A3.4 Severe headache, blurred vision or fits (up to 6 weeks) → Now; headache with high BP → Today.
    _Rule("A3.4", NOW, "severe headache after delivery", "प्रसव के बाद तेज़ सिरदर्द",
          "Rest, fluids.",
          lambda t, w: _first_6_weeks(w) and _found(HEADACHE, t) and bool(STRONG.search(t))),
    _Rule("A3.4", NOW, "blurred vision", "धुंधला दिखना",
          "Rest, fluids.",
          lambda t, w: _first_6_weeks(w) and _found(VISION, t)),
    _Rule("A3.4", NOW, "fits", "दौरा पड़ना", "None: fits need a doctor now.",
          lambda t, w: _found(FITS, t)),
    _Rule("A3.4", TODAY, "headache with high blood pressure", "सिरदर्द के साथ हाई बीपी",
          "Rest, fluids; check her blood pressure again.",
          lambda t, w: _found(HEADACHE, t) and _found(HIGH_BP, t)),
    # A3.5 Difficulty breathing; chest pain → Now.
    _Rule("A3.5", NOW, "difficulty in breathing", "सांस लेने में तकलीफ़",
          "None: breathlessness needs a doctor now.",
          lambda t, w: _found(BREATHLESS, t)),
    _Rule("A3.5", NOW, "chest pain", "सीने में दर्द", "None: chest pain needs a doctor now.",
          lambda t, w: _found(CHEST_PAIN, t)),
    # A3.5 Swelling of face, hands or legs; one leg swollen and painful → Today.
    _Rule("A3.5", TODAY, "one leg swollen and painful", "एक पैर में सूजन और दर्द",
          "Walk gently as able, fluids; no rubbing or massaging the leg.",
          lambda t, w: _found(SWELLING, t) and bool(ONE_LEG.search(t)) and _found(PAIN, t)),
    _Rule("A3.5", TODAY, "swelling of the face, hands or legs", "चेहरे, हाथों या पैरों में सूजन",
          "Walk gently as able, fluids.",
          lambda t, w: _first_6_weeks(w) and _found(SWELLING, t) and bool(LEGS_FACE_HANDS.search(t))
          and not (ONE_LEG.search(t) and _found(PAIN, t))),
    # A3.6 Breast: red, hot, painful lump with fever → Today.
    _Rule("A3.6", TODAY, "a painful breast lump with fever", "बुखार के साथ स्तन में दर्द वाली गांठ",
          "Keep feeding from that side, check the latch, warm before and cold after feeds, rest.",
          lambda t, w: bool(BREAST.search(t)) and bool(BREAST_LUMP.search(t)) and _found(FEVER, t)),
    # A3.7 Unable to pass urine at all → Now; burning urine with fever → Today.
    _Rule("A3.7", NOW, "not able to pass urine", "पेशाब बिल्कुल न होना",
          "None: go to hospital now.",
          lambda t, w: _found(CANT_PASS_URINE, t, negatable=False)),
    _Rule("A3.7", TODAY, "burning urine with fever", "बुखार के साथ पेशाब में जलन",
          "Fluids.",
          lambda t, w: _found(BURNING_URINE, t) and _found(FEVER, t)),
    # Fainting on its own: kept as Now, as for pregnancy (A2.8).
    _Rule("A3.1", NOW, "fainting", "बेहोशी", "Lie down on her left side until seen.",
          lambda t, w: _found(FAINTING, t)),
]

# Rows that can only be about her, even when the baby is named.
_A3_ALWAYS_HERS = {"A3.1", "A3.3", "A3.6"}


def assess_postpartum(text: str, week: Optional[int], about_child: Optional[bool] = None) -> List[Finding]:
    """
    A3 rules for a mother after delivery. `week` is the postpartum week label (delivery
    week = 1), or None. A message about the baby ("my baby has fever") is left to the
    newborn and child rules (A4 / A14, tracker 9.3), except rows that can only be hers.
    """
    text = text or ""
    babys = about_baby(text) if about_child is None else about_child
    return _run(_A3, text, week, lambda r: babys and r.rule not in _A3_ALWAYS_HERS)


def assess(text: str, stage: Optional[str], week: Optional[int]) -> List[Finding]:
    """Clinical rules for her stage: pregnancy (A2) and after delivery (A3)."""
    if stage == "pregnancy":
        return assess_pregnancy(text, week)
    if stage == "postpartum":
        return assess_postpartum(text, week)
    return []


# ---------------------------------------------------------------- A4 / A14: baby and child

NOT_FEEDING = _rx(
    r"\b(?:not|isn'?t|won'?t|refus\w*|stopped)\s+(?:feeding|drinking|sucking|breastfeeding|taking (?:milk|feeds?|the breast))\b"
    r"(?!\s+(?:well|properly|enough|much|as much))|"
    r"\b(?:unable|can'?t|not able) to (?:suck|feed|drink|breastfeed)\b|"
    r"\bdoodh (?:nahi|nhi|bilkul nahi) (?:pee|pi|le|kheench)\w* (?:raha|rahi|rhi|rha)\b|"
    r"\b(?:feed|doodh) (?:nahi|nhi) (?:kar|le) (?:raha|rahi)\b|"
    r"दूध (?:नहीं|बिल्कुल नहीं) (?:पी|ले|खींच) (?:रहा|रही|पा)|दूध पीना बंद"
)
FEEDING_POORLY = _rx(
    r"\b(?:feeding|drinking|sucking)\s+(?:poorly|less|very little|badly)\b|\b(?:not|isn'?t)\s+(?:feeding|drinking|sucking)\s+(?:well|properly|enough|much)\b|"
    r"\b(?:kam|thoda) (?:hi )?doodh pee\w*|\bdoodh kam pee\w*|दूध कम पी"
)
FEW_NAPPIES = _rx(
    r"\b(?:few|less|fewer|only (?:\d|one|two|three|four|five)|not many)\s+(?:wet\s+)?(?:nappies|diapers|nappy|diaper)\b|"
    r"\b(?:nappies|diapers|nappy|diaper)\s+(?:are\s+|is\s+)?(?:dry|not wet)\b|\b(?:susu|peshab) kam\b|\bkam (?:susu|peshab)\b|"
    r"(?:पेशाब|सुसु|सू-सू) कम"
)
NOT_GAINING = _rx(
    r"\bnot (?:gaining|putting on|increasing) weight\b|\bweight (?:is )?(?:not|isn'?t) (?:increasing|going up)\b|\blosing weight\b|"
    r"\bweight (?:loss|kam ho\w*|ghat\w*)\b|\bwa?zan (?:nahi|nhi) badh\w*|\bwa?zan kam\b|वज़न नहीं बढ़|वजन नहीं बढ़|वज़न कम|वजन कम"
)
VERY_THIN = _rx(r"\bvery thin\b|\btoo thin\b|\blosing weight\b|\bweight (?:is )?(?:going down|dropping|decreasing)\b|\bbahut (?:patla|patli|dubla|dubli)\b|दुबला|दुबली|बहुत पतला|बहुत पतली|वज़न कम हो|वजन कम हो")
FEELS_HOT = _rx(
    r"\bfeels? (?:very |too )?hot\b|\bhot to (?:the )?touch\b|\b(?:badan|body|sharir) (?:bahut )?garam\b|\bgaram lag\w*|गरम लग|गर्म लग|बदन गर्म|"
    r"\b(?:37\.[5-9]|3[89](?:\.\d)?|4[01](?:\.\d)?)\s*°?\s*c\b|\b(?:99\.[5-9]|1\d\d(?:\.\d)?)\s*°?\s*f\b"
)
FEELS_COLD = _rx(
    r"\bfeels? (?:very |too )?cold\b|\bcold to (?:the )?touch\b|\b(?:badan|body|haath pair) (?:bahut )?thanda\b|\bthanda pad\w*|ठंडा पड़|ठंडा लग|"
    r"\b(?:3[0-4](?:\.\d)?|35\.[0-4])\s*°?\s*c\b"
)
FAST_BREATHING = _rx(
    r"\bbreathing (?:very )?(?:fast|rapid\w*|quickly|hard)\b|\b(?:fast|rapid|quick) breathing\b|\bgrunt\w*|"
    r"\bchest (?:is )?(?:sinking|pulling in|going in|caving)|\b(?:chest|rib)s? indraw\w*|\bribs? (?:are )?(?:showing|pulling)\b|"
    r"\bblue lips\b|\blips (?:are |look )?(?:turning )?blue\b|\bturn(?:ing|ed|s)? blue\b|\bneela pad\w*|नीला पड़|"
    r"\bsaa?ns (?:bahut )?(?:tez|jaldi jaldi)\b|\btez saa?ns\b|\bpasli\w* chal\w*|पसली चल|पसलियाँ (?:चल|अंदर)|पसलियां (?:चल|अंदर)|"
    r"\bhaa?nf\w*|हांफ|तेज़ सांस|तेज सांस"
)
VERY_SLEEPY = _rx(
    r"\bvery sleepy\b|\bhard to wake\b|\bdifficult to wake\b|\bwon'?t wake\b|\bnot waking up\b|\bunconscious\b|\bunresponsive\b|"
    r"\bnot responding\b|\bfloppy\b|\blimp\b|\bbahut sust\b|\buth(?:a)? nahi (?:raha|rahi)\b|\bjaag nahi\w*|\bhosh nahi\b|"
    r"बहुत सुस्त|उठ नहीं (?:रहा|रही)|जाग नहीं|होश नहीं|\bbehosh\w*|बेहोश"
)
YELLOW = _rx(r"\byellow\w*|\bjaundice\w*|\bpeeli\b|\bpeela\b|\bpiliya\b|\bpeeliya\b|पीलिया|पीला|पीली")
PALMS_SOLES = _rx(r"\bpalms?\b|\bsoles?\b|\bhatheli\w*|\btal[wv]e\b|\btalu\w*|हथेली|तलवे|तलुए|तलवों")
FIRST_DAY = _rx(r"\bfirst day\b|\bwithin 24 hours\b|\bday (?:1|one)\b|\bpehle din\b|पहले दिन|\b24 ghante\b|24 घंटे|\bjust born\b|\btoday born\b")
SPREADING = _rx(r"\bspread\w*|\bincreas\w*|\bmore yellow\b|\bgetting (?:more )?yellow\b|\bdarker\b|\bbadh (?:raha|rahi|gaya|gayi)\b|\bfail (?:raha|rahi|gaya)\b|बढ़ (?:रहा|रही|गया)|फैल")
CORD = _rx(r"\bcord\b|\bnavel\b|\bbelly button\b|\bumbilic\w*|\bnaal\b|\bnaa?bhi\b|नाल|नाभि")
INFECTED = _rx(r"\bpus\b|\bredness\b|\bred\b|\bswollen\b|\bsmell\w*|\boozing\b|\bmawad\b|\bpas\b|मवाद|पस|लाल|बदबू|सूज")
PUSTULES = _rx(r"\b(?:many|lots of|a lot of|full of)\s+(?:pus\s+)?(?:spots|pimples|boils|pustules|blisters)\b|\bpustules\b|\bphunsi\w*|\bfunsi\w*|फुंसि|फुंसी")
GREEN_VOMIT = _rx(
    r"\bgreen (?:vomit|sick|spit)\w*|\bvomit\w* (?:is |was )?green\b|\bprojectile\b|\bforceful\w*|\bvomit\w* (?:very )?forcefully\b|"
    r"\bhari ult\w*|हरी उल्टी|\bzor se ult\w*|ज़ोर से उल्टी|जोर से उल्टी|\bfountain\b"
)
VOMITS_EVERYTHING = _rx(
    r"\bvomits? (?:out )?everything\b|\bthrows? up everything\b|\beverything comes (?:back|out)\b|\bsab (?:kuch )?ult\w*|"
    r"\b(?:jo|jo bhi) (?:khata|khati|peeta|peeti) (?:hai )?(?:sab )?ult\w*|सब उल्टी|जो (?:भी )?(?:खाता|पीता|खाती|पीती) (?:है )?(?:सब )?उल्टी"
)
ABNORMAL_STOOL = _rx(
    r"\b(?:black|red|white|pale|chalky|grey|gray|bloody)\s+(?:stool|stools|poo|poop|potty|latrine|motion|motions|tatti)\b|"
    r"\b(?:stool|stools|poo|poop|potty|tatti|motions?)\s+(?:is |are |was |looks )?(?:black|red|white|pale|chalky|bloody|with blood)\b|"
    r"\bblood in (?:the |his |her )?(?:stool|poo|poop|potty|motion)s?\b|\bkaa?li (?:potty|tatti|latrine)\b|\b(?:potty|tatti) kaa?li\b|"
    r"\bkhoon (?:wali )?(?:potty|tatti)\b|\b(?:potty|tatti) (?:me|mein) khoon\b|"
    r"काली (?:पॉटी|टट्टी|लैट्रिन)|सफेद (?:पॉटी|टट्टी)|सफ़ेद (?:पॉटी|टट्टी)|(?:पॉटी|टट्टी|मल) में खून|खून वाली (?:पॉटी|टट्टी)"
)
BLOOD_IN_STOOL = _rx(
    r"\b(?:red|bloody)\s+(?:stool|stools|poo|poop|potty|motion|motions|tatti)\b|\b(?:stool|poo|potty|tatti|motions?)\s+(?:is |are |was )?(?:bloody|with blood|red)\b|"
    r"\bblood in (?:the |his |her )?(?:stool|poo|poop|potty|motion)s?\b|\bkhoon (?:wali )?(?:potty|tatti)\b|\b(?:potty|tatti) (?:me|mein) khoon\b|"
    r"(?:पॉटी|टट्टी|मल) में खून|खून वाली (?:पॉटी|टट्टी)"
)
NO_URINE = _rx(
    r"\bno (?:urine|pee|wee|wet nappy|wet diaper)s? (?:for|since|in)\b|\b(?:hasn'?t|has not|didn'?t|did not) (?:passed urine|peed|urinated|wet (?:the|his|her|a) (?:nappy|diaper))\b|"
    r"\b(?:susu|peshab) nahi (?:kiya|ki|aaya|aayi|kar (?:raha|rahi))\b|(?:पेशाब|सुसु|सू-सू) नहीं (?:किया|की|आया|आई|कर)"
)
DIARRHOEA = _rx(
    r"\bdiarrh?o?ea\b|\bloose (?:motions?|stools?|potty)\b|\bwatery (?:stools?|poo|poop|potty|motions?)\b|\bdast\b|\bpatli (?:potty|tatti)\b|"
    r"दस्त|पतली (?:पॉटी|टट्टी)|लूज़ मोशन|लूज मोशन"
)
DEHYDRATED = _rx(
    r"\bsunken eyes\b|\beyes (?:are |look )?sunken\b|\bskin pinch\b|\bskin goes back (?:very )?slow\w*|\bno tears\b|\bvery dry (?:mouth|lips)\b|"
    r"\baa?nkhen? (?:andar|dhans)\w*|आंखें (?:अंदर|धंस)|आँखें (?:अंदर|धंस)|\bmunh sookh\w*|मुंह सूख"
)
LONG_TIME_14 = _rx(r"\b(?:for|since)\s+(?:1[4-9]|[2-9]\d|two|three|four)\s*(?:days|weeks)\b|\b2 (?:hafte|weeks)\b|\bdo hafte\b|दो हफ्ते|दो हफ़्ते|\b(?:1[4-9]|[2-9]\d) din\b")
LONG_TIME_7 = _rx(r"\b(?:for|since)\s+(?:[7-9]|\d{2}|seven|eight|nine|ten|a week|one week|over a week|more than a week)\s*(?:days|weeks)?\b|\bek hafte\b|हफ्ते भर|सात दिन|\b(?:[7-9]|\d{2}) din\b")
EYE_PUS = _rx(
    r"\b(?:pus|discharge|gunk|sticky)\b.{0,20}\beyes?\b|\beyes?\b.{0,20}\b(?:pus|discharge|sticky|swollen)\b|"
    r"\baa?nkh\w*\b.{0,15}\b(?:keechad|kichad|kichd|pus|mawad|sooj\w*)\b|आंख\w*.{0,10}(?:कीचड़|पस|मवाद|सूज)|आँख\w*.{0,10}(?:कीचड़|पस|मवाद|सूज)"
)
COUGH = _rx(r"\bcough\w*|\bkhaa?nsi\b|खांसी|खाँसी")
STIFF_NECK = _rx(r"\bstiff neck\b|\bneck (?:is )?stiff\b|\bgardan (?:akad|jakad)\w*|गर्दन (?:अकड़|जकड़)")
RASH = _rx(r"\brash\w*|\bspots all over\b|\bdaane\b|\bchakatt\w*|दाने|चकत्ते")
VACCINE = _rx(r"\bvaccin\w*|\binjection\b|\bimmuni[sz]\w*|\bt[ie]e?ka\b|टीका|टीके|\bshot\b")
CRYING_NONSTOP = _rx(
    r"\b(?:crying|cries|crying continuously)\s+(?:non-?stop|continuously|nonstop|for (?:[3-9]|three|four|five|hours))|\bnon-?stop crying\b|"
    r"\blagatar ro\w*|\bchup (?:hi )?nahi ho\w*|लगातार रो|चुप (?:ही )?नहीं हो"
)


def _child_fever(t: str) -> bool:
    return _found(FEVER, t) or bool(FEELS_HOT.search(t))


def fever_now(text: str) -> bool:
    """A fever (or feeling hot) she reports now: not negated, not a habit or a "what if"."""
    return _child_fever(text or "")


# A4: newborn (under 2 months). `w` here is the baby's age in days.
_A4: List[_Rule] = [
    _Rule("A4.1", NOW, "your baby not feeding", "बच्चे का दूध न पीना",
          "Keep offering feeds; skin-to-skin.",
          lambda t, d: _found(NOT_FEEDING, t, negatable=False)),
    _Rule("A4.1", TODAY, "your baby feeding poorly", "बच्चे का कम दूध पीना",
          "How to check the baby gets enough milk: 6+ wet nappies a day after day 5, swallowing sounds, "
          "settles after feeds, gaining weight. Feed 8 to 12 times a day, check the latch, skin-to-skin.",
          lambda t, d: _found(FEEDING_POORLY, t, negatable=False)),
    _Rule("A4.1", TODAY, "few wet nappies", "कम गीले डायपर",
          "Feed 8 to 12 times a day, check the latch; count wet nappies (6+ a day after day 5).",
          lambda t, d: _found(FEW_NAPPIES, t, negatable=False) and (d is None or d > 5)),
    _Rule("A4.1", TODAY, "your baby not gaining weight", "बच्चे का वज़न न बढ़ना",
          "Feed 8 to 12 times a day, check the latch, skin-to-skin.",
          lambda t, d: _found(NOT_GAINING, t, negatable=False)),
    _Rule("A4.2", NOW, "fever in a young baby", "छोटे बच्चे को बुखार",
          "Keep the baby warm with skin-to-skin, do not over-wrap; keep feeding.",
          lambda t, d: _child_fever(t)),
    _Rule("A4.2", NOW, "your baby feeling cold", "बच्चे का ठंडा पड़ना",
          "Skin-to-skin to warm the baby while going to hospital.",
          lambda t, d: bool(FEELS_COLD.search(t))),
    _Rule("A4.3", NOW, "your baby breathing fast or with difficulty", "बच्चे की सांस तेज़ या मुश्किल से चलना",
          "Keep feeding if the baby can.",
          lambda t, d: _found(FAST_BREATHING, t, negatable=False) or _found(BREATHLESS, t)),
    _Rule("A4.4", NOW, "your baby very sleepy or hard to wake", "बच्चे का बहुत सुस्त होना या न जागना",
          "None: go to hospital now.",
          lambda t, d: _found(VERY_SLEEPY, t, negatable=False)),
    _Rule("A4.4", NOW, "fits in your baby", "बच्चे को दौरा पड़ना", "None: go to hospital now.",
          lambda t, d: _found(FITS, t)),
    _Rule("A4.5", NOW, "yellow palms or soles, or yellow on the first day", "हथेली-तलवे पीले, या पहले दिन पीलापन",
          "Keep feeding often; no home treatment for jaundice; sunlight is not a treatment.",
          lambda t, d: _found(YELLOW, t) and (bool(PALMS_SOLES.search(t)) or bool(FIRST_DAY.search(t)) or (d is not None and d <= 1))),
    _Rule("A4.5", TODAY, "yellow skin that is spreading", "बढ़ता हुआ पीलापन",
          "Keep feeding often; no home treatment for jaundice; sunlight is not a treatment.",
          lambda t, d: _found(YELLOW, t) and bool(SPREADING.search(t))),
    _Rule("A4.6", NOW, "many pus spots or redness spreading from the cord", "बहुत सी फुंसियां या नाल से फैलती लाली",
          "Keep the cord clean and dry with nothing applied.",
          lambda t, d: bool(PUSTULES.search(t)) or (bool(CORD.search(t)) and _found(INFECTED, t) and bool(SPREADING.search(t)))),
    _Rule("A4.6", TODAY, "pus or redness at the cord", "नाल पर पस या लाली",
          "Keep the cord clean and dry with nothing applied (no oil, ash or powder).",
          lambda t, d: bool(CORD.search(t)) and _found(INFECTED, t)),
    _Rule("A4.7", NOW, "green or forceful vomiting", "हरी या ज़ोर से उल्टी",
          "Hold the baby upright; go to hospital now.",
          lambda t, d: _found(GREEN_VOMIT, t) or bool(VOMITS_EVERYTHING.search(t))),
    _Rule("A4.7", NOW, "black, red or white stool", "काली, लाल या सफेद पॉटी",
          "None: go to hospital now.",
          # Black first stools (meconium) are normal in the first days.
          lambda t, d: _found(ABNORMAL_STOOL, t) and (d is None or d > 3)),
    _Rule("A4.7", NOW, "no urine for many hours", "कई घंटों से पेशाब न आना",
          "Keep feeding while going to hospital.",
          lambda t, d: _found(NO_URINE, t, negatable=False)),
    _Rule("A4.7", TODAY, "diarrhoea in your baby", "बच्चे को दस्त",
          "Keep breastfeeding often.",
          lambda t, d: _found(DIARRHOEA, t)),
    _Rule("A4.8", TODAY, "a red, swollen eye with pus", "लाल, सूजी आंख में पस",
          "Clean with boiled and cooled water; no kajal.",
          lambda t, d: _found(EYE_PUS, t, negatable=False)),
]

# A14: child from 2 months to 2 years.
_A14: List[_Rule] = [
    _Rule("A14.1", NOW, "your child unable to drink or breastfeed", "बच्चे का कुछ भी न पी पाना",
          "None: go to hospital now.",
          lambda t, d: _found(NOT_FEEDING, t, negatable=False)),
    _Rule("A14.1", NOW, "your child vomiting everything", "बच्चे का सब कुछ उल्टी कर देना",
          "Small sips of fluid while going to hospital.",
          lambda t, d: bool(VOMITS_EVERYTHING.search(t))),
    _Rule("A14.1", NOW, "fits in your child", "बच्चे को दौरा पड़ना", "None: go to hospital now.",
          lambda t, d: _found(FITS, t)),
    _Rule("A14.1", NOW, "your child very sleepy or unconscious", "बच्चे का बहुत सुस्त या बेहोश होना",
          "None: go to hospital now.",
          lambda t, d: _found(VERY_SLEEPY, t, negatable=False)),
    _Rule("A14.2", NOW, "your child breathing fast or the chest pulling in", "बच्चे की तेज़ सांस या पसली चलना",
          "Keep breastfeeding and feeding if the child can.",
          lambda t, d: _found(FAST_BREATHING, t, negatable=False) or _found(BREATHLESS, t)),
    _Rule("A14.2", TODAY, "cough with fever", "खांसी के साथ बुखार",
          "Keep breastfeeding and feeding, fluids, rest.",
          lambda t, d: _found(COUGH, t) and _child_fever(t)),
    _Rule("A14.2", TODAY, "cough for more than 2 weeks", "2 हफ्ते से ज़्यादा खांसी",
          "Keep breastfeeding and feeding, fluids, rest.",
          lambda t, d: _found(COUGH, t) and bool(LONG_TIME_14.search(t))),
    _Rule("A14.3", NOW, "signs of dehydration", "शरीर में पानी की कमी के लक्षण",
          "Keep breastfeeding; give ORS as advised by the health worker while going to hospital.",
          lambda t, d: _found(DEHYDRATED, t, negatable=False)),
    _Rule("A14.3", TODAY, "blood in the stool", "पॉटी में खून",
          "Keep breastfeeding and feeding; ORS and zinc as advised by the health worker.",
          lambda t, d: _found(BLOOD_IN_STOOL, t)),
    _Rule("A14.3", TODAY, "diarrhoea for 14 days or more", "14 दिन या ज़्यादा से दस्त",
          "Keep breastfeeding and feeding; ORS and zinc as advised by the health worker.",
          lambda t, d: _found(DIARRHOEA, t) and bool(LONG_TIME_14.search(t))),
    _Rule("A14.4", NOW, "fever with a stiff neck or rash", "बुखार के साथ गर्दन अकड़ना या दाने",
          "Fluids, light clothing while going to hospital.",
          lambda t, d: _child_fever(t) and (bool(STIFF_NECK.search(t)) or _found(RASH, t))),
    _Rule("A14.5", NOW, "non-stop crying after a vaccine", "टीके के बाद लगातार रोना",
          "Breastfeed and hold the child.",
          lambda t, d: bool(VACCINE.search(t)) and _found(CRYING_NONSTOP, t, negatable=False)),
    _Rule("A14.5", TODAY, "high fever after a vaccine", "टीके के बाद तेज़ बुखार",
          "Breastfeed and hold the child; light clothing; leave the BCG site open.",
          lambda t, d: bool(VACCINE.search(t)) and _found(HIGH_FEVER, t)),
    _Rule("A14.4", TODAY, "high fever in your child", "बच्चे को तेज़ बुखार",
          "Fluids, light clothing, lukewarm sponging.",
          lambda t, d: _found(HIGH_FEVER, t)),
    _Rule("A14.4", TODAY, "fever for more than 7 days", "7 दिन से ज़्यादा बुखार",
          "Fluids, light clothing, lukewarm sponging.",
          lambda t, d: _child_fever(t) and bool(LONG_TIME_7.search(t))),
    _Rule("A14.6", TODAY, "your child losing weight or very thin", "बच्चे का वज़न घटना या बहुत दुबला होना",
          "Age-appropriate complementary feeding from 6 months; continue breastfeeding.",
          lambda t, d: _found(VERY_THIN, t, negatable=False)),
]

NEWBORN_MAX_DAYS = 60  # A4: under 2 months
CHILD_MAX_DAYS = 730  # A14: up to 2 years


def assess_child(text: str, age_days: Optional[int]) -> List[Finding]:
    """A4 (under 2 months) or A14 (2 months to 2 years) for a message about her baby."""
    if age_days is None or age_days > CHILD_MAX_DAYS:
        return []
    rules = _A4 if age_days < NEWBORN_MAX_DAYS else _A14
    return _run(rules, text or "", age_days, lambda r: False)


# Her children, read back from the profile sentence ("Her baby: Riya (girl), 2 weeks old, …").
_CHILDREN_LINE = re.compile(r"Her bab(?:y|ies): (.*)")
_AGE = re.compile(r"(\d+) (day|week|month)s? old")
_AGE_DAYS = {"day": 1, "week": 7, "month": 30}
# An age she states for the child: "mera 9 mahine ka beta", "my 3 week old", "2 महीने की बेटी".
_STATED_AGE = _rx(
    r"\b(\d+)\s*[- ]?\s*(days?|din|weeks?|hafte|hafton|months?|mahine|mahina|years?|saal)\s*[- ]?\s*(?:old|ka|ki|ke)\b"
    r"(?!\s*(?:pregnan|garbh))|(\d+)\s*(दिन|हफ्ते|हफ़्ते|महीने|महीना|साल)\s*(?:का|की|के)(?!\s*(?:गर्भ|प्रेग))"
)
_STATED_UNIT_DAYS = {
    "day": 1, "days": 1, "din": 1, "दिन": 1,
    "week": 7, "weeks": 7, "hafte": 7, "hafton": 7, "हफ्ते": 7, "हफ़्ते": 7,
    "month": 30, "months": 30, "mahine": 30, "mahina": 30, "महीने": 30, "महीना": 30,
    "year": 365, "years": 365, "saal": 365, "साल": 365,
}


def children_from_profile_text(profile_context: str) -> List[Tuple[str, Optional[int]]]:
    """[(name, age in days or None)] from the profile's children sentence."""
    m = _CHILDREN_LINE.search(profile_context or "")
    if not m:
        return []
    out = []
    for part in m.group(1).split(";"):
        name = part.split(",")[0].split("(")[0].strip().rstrip(".")
        age = _AGE.search(part)
        days = int(age.group(1)) * _AGE_DAYS[age.group(2)] if age else None
        out.append((name, days))
    return out


def stated_age_days(text: str) -> Optional[int]:
    m = _STATED_AGE.search(text or "")
    if not m:
        return None
    n, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return int(n) * _STATED_UNIT_DAYS[unit.lower()]


def child_age_for_message(
    text: str, children: List[Tuple[str, Optional[int]]], stage: Optional[str], week: Optional[int]
) -> Optional[int]:
    """
    The age in days of the child the message is about: a child she names, else an age she
    states, else her only child, else the youngest (newborn rules are the stricter). After
    delivery with no child registered, the baby is as old as the postpartum week.
    """
    text = text or ""
    for name, days in children:
        if name and days is not None and re.search(rf"\b{re.escape(name)}\b", text, re.I):
            return days
    stated = stated_age_days(text)
    if stated is not None:
        return stated
    ages = [d for _n, d in children if d is not None]
    if ages:
        return min(ages)
    if stage == "postpartum" and week is not None:
        return max(0, week - 1) * 7
    return None


# Things only a baby has: the cord, nappies.
BABY_THINGS = _rx(r"\bcord\b|\bnavel\b|\bbelly button\b|\bnappy\b|\bnappies\b|\bdiapers?\b|नाल|नाभि|डायपर")


def message_about_child(text: str, children: List[Tuple[str, Optional[int]]], stage: Optional[str]) -> bool:
    """
    The message is about her baby or child. During pregnancy "baby" can mean the pregnancy,
    so only a clearly born child counts (a name, "beta" / "son", a stated age).
    """
    text = text or ""
    named = any(n and re.search(rf"\b{re.escape(n)}\b", text, re.I) for n, _d in children)
    if stage == "pregnancy":
        # A vaccine is given to a born child (BUG-036: "bachche ka tikakaran").
        vaccinated = bool(BABY.search(text)) and bool(VACCINE.search(text))
        return named or vaccinated or bool(BORN_CHILD.search(text))
    return named or bool(BABY.search(text)) or bool(BORN_CHILD.search(text)) or bool(BABY_THINGS.search(text))


# Where one thought ends and the next begins, for telling her clauses from her child's.
_CLAUSE_SPLIT = re.compile(
    r"[.!?।,;\n]+|\s(?:but|and|so|then|lekin|magar|aur|toh|to)\s|\s(?:लेकिन|मगर|और|तो)\s",
    re.IGNORECASE,
)


def her_clauses(text: str) -> str:
    """
    The parts of a message that are about her: a clause with "I / main / मैं" is hers, one
    naming the baby (and not herself) is the child's, and one with neither belongs to the
    clause before it (hers when it opens the message).
    """
    mine: List[str] = []
    owner_is_her = True
    for clause in _CLAUSE_SPLIT.split(text or ""):
        if not clause.strip():
            continue
        if FIRST_PERSON.search(clause):
            owner_is_her = True
        elif BABY.search(clause) or BORN_CHILD.search(clause):
            owner_is_her = False
        if owner_is_her:
            mine.append(clause.strip())
    return ". ".join(mine)


@dataclass(frozen=True)
class Assessment:
    findings: List[Finding]
    # True when the clinical rules decide the physical red flags for this message (her
    # stage is known, or the child's age is); False leaves them to the general scan.
    covered: bool
    stage: Optional[str]
    week: Optional[int]


def assess_message(text: str, profile_context: str) -> Assessment:
    """All clinical rules for one of her messages: hers (A2 / A3) and her child's (A4 / A14)."""
    text = text or ""
    stage, week = stage_from_profile_text(profile_context)
    children = children_from_profile_text(profile_context)
    child_msg = message_about_child(text, children, stage)
    # About the child and not about herself ("Kabir has fever"): her own rows are skipped,
    # except those that can only be hers.
    only_child = child_msg and not FIRST_PERSON.search(text)
    findings: List[Finding] = []
    own = {"pregnancy": assess_pregnancy, "postpartum": assess_postpartum}.get(stage or "")
    if own and child_msg and not only_child:
        # About her child AND herself (BUG-036: "bachche ko bukhar aa jata hai aur main
        # kaam par nahi ja pati"): her rows read only her own clauses; the rows that can
        # only be hers still read everything.
        findings += own(her_clauses(text), week, about_child=False)
        for f in own(text, week, about_child=True):
            if (f.rule, f.label) not in {(g.rule, g.label) for g in findings}:
                findings.append(f)
    elif own:
        findings += own(text, week, about_child=only_child)
    covered = stage in ("pregnancy", "postpartum")
    if child_msg:
        age = child_age_for_message(text, children, stage, week)
        if age is not None and age <= CHILD_MAX_DAYS:
            findings += assess_child(text, age)
            covered = True
        else:
            # Her child, but no age to choose the rules by: leave it to the general scan.
            covered = False
    findings.sort(key=lambda f: 0 if f.level == NOW else 1)
    return Assessment(findings, covered, stage, week)


def is_child_rule(f: Finding) -> bool:
    return f.rule.startswith(("A4", "A14"))


def overall_level(findings: List[Finding]) -> Optional[str]:
    if any(f.level == NOW for f in findings):
        return NOW
    if findings:
        return TODAY
    return None


# Severity names used by the rest of the pipeline (banner, cards, offers, buttons).
LEVEL_TO_SEVERITY: Dict[str, str] = {NOW: "HIGH", TODAY: "MEDIUM"}

# Every label any rule can produce, with its severity and Hindi name: the banner code
# (app.escalation.policy) looks labels up here. A label shared with the general scan
# (policy.RED_FLAGS) must have the same severity there: tests/test_clinical_rules.py checks it.
_ALL_RULES = _A2 + _A3 + _A4 + _A14
LABEL_SEVERITY: Dict[str, str] = {r.label: LEVEL_TO_SEVERITY[r.level] for r in _ALL_RULES}
# Labels about the baby or child: the banner then says "your baby".
CHILD_LABELS = frozenset(r.label for r in _A4 + _A14)
LABELS_HI: Dict[str, str] = {r.label: r.label_hi for r in _ALL_RULES}


def clinical_note(findings: List[Finding], her_care: Optional[Tuple[Optional[str], Optional[str]]] = None) -> str:
    """
    Prompt note so the answer matches the rule (A19): the action and timeframe first,
    calmly, why (it needs an examination), no "common" / "normal", no diagnosis, and only
    the sheet's home-care steps while she waits.
    """
    if not findings:
        return ""
    level = overall_level(findings)
    whom = "her baby" if all(is_child_rule(f) for f in findings) else "her"
    names = ", ".join(f.label for f in findings)
    rules = ", ".join(sorted({f.rule for f in findings}))
    care = " ".join(dict.fromkeys(f.home_care for f in findings))
    model, facility = her_care or (None, None)
    if model == "public":
        now_place, today_place = f"{facility or 'her health facility'} or the nearest hospital", facility or "her health facility"
    elif model == "private":
        now_place, today_place = "her own doctor or the nearest hospital", "her own doctor or a VivaMama expert"
    else:
        now_place, today_place = "the nearest hospital", "her doctor or health facility"
    when = (
        f"{'she should take her baby' if whom == 'her baby' else 'she should go'} to {now_place} "
        "NOW (108 for transport)"
        if level == NOW
        else f"a doctor should examine {whom} TODAY, at {today_place}"
    )
    return (
        f"\n(CLINICAL RED FLAG — she reported: {names} (clinical rules {rules}). The app shows a "
        f"banner saying {when}. In her language:\n"
        f"- Start by saying, calmly, that this needs a doctor to check {whom} in person "
        f"{'now' if level == NOW else 'today'}, because it needs an examination you cannot do. "
        "Never say it is common or normal, and do not diagnose.\n"
        "- Never use the words dangerous, emergency, serious or risk of death.\n"
        f"- While she waits, only this from the clinical rules: {care}\n"
        "- Do not ask questions first and do not list other tips. Thank her for telling you, and "
        "end after the steps above with no question and no tag.)"
    )


# ---------------------------------------------------------------- her stage

# The pipeline receives the profile as text (get_user_profile_tool.format_profile_for_prompt).
# The rules need her stage and week as data, so they are read back from the stage sentence.
# Kept here (not in the profile tool, which connects to the database on import);
# tests/test_clinical_rules.py checks it against the sentences the tool writes.
_PREGNANT_WEEK = re.compile(r"who is currently PREGNANT: she is in week (\d+) of pregnancy")
_PREGNANT_NO_WEEK = re.compile(r"who is currently PREGNANT, but her pregnancy week is NOT known")
_POSTPARTUM_WEEK = re.compile(r"who is in postpartum week (\d+)")


def stage_from_profile_text(profile_context: str) -> Tuple[Optional[str], Optional[int]]:
    """
    (stage, week) from a formatted profile: ("pregnancy", 23); ("pregnancy", None) when the
    week is not known; ("postpartum", 5); (None, None) when the stage is unknown or neither.
    """
    text = profile_context or ""
    m = _PREGNANT_WEEK.search(text)
    if m:
        return "pregnancy", int(m.group(1))
    if _PREGNANT_NO_WEEK.search(text):
        return "pregnancy", None
    m = _POSTPARTUM_WEEK.search(text)
    if m:
        return "postpartum", int(m.group(1))
    return None, None


# ---------------------------------------------------------------- answer guards (A19)

# A19: escalations never use these words. The banner already carries the action, so a
# sentence using them is removed rather than reworded.
_ALARMING = _rx(
    r"\bdanger(?:ous)?\b|\bemergenc\w*|\bserious(?:ly)?\b|risk of death|\burgent(?:ly)?\b|"
    r"खतरनाक|खतरा|आपात|आपातकाल|गंभीर|⚠️"
)
# A TODAY finding must not be answered with "immediately" (that is the NOW wording).
_IMMEDIATE = _rx(r"\bimmediately\b|\bright away\b|\bat once\b|\bfauran\b|\bturant\b|तुरंत|फ़ौरन|फौरन")
_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")


def calm_answer(answer: str, level: Optional[str]) -> str:
    """
    Remove sentences that break A19 from an answer to a red flag: alarming words always;
    "immediately" wording when the level is TODAY. Never empties the answer.
    """
    if not answer or not level:
        return answer
    lines = []
    for ln in answer.split("\n"):
        kept = [
            s
            for s in _SENTENCE_END.split(ln)
            if not _ALARMING.search(s) and not (level == TODAY and _IMMEDIATE.search(s))
        ]
        if kept or not ln.strip():
            lines.append(" ".join(kept))
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out or answer


def earlier_findings(prior_turns, profile_context: str) -> List[Finding]:
    """Red flags she reported earlier in this conversation (her own messages)."""
    found: Dict[str, Finding] = {}
    for t in prior_turns or []:
        if t.get("role") != "user":
            continue
        for f in assess_message(str(t.get("content", "")), profile_context).findings:
            found.setdefault(f.label, f)
    return list(found.values())


def reminder_note(findings: List[Finding]) -> str:
    """Prompt note when a red flag from an earlier message is not repeated now (A18, A2)."""
    if not findings:
        return ""
    names = ", ".join(f.label for f in findings)
    when = "now" if overall_level(findings) == NOW else "today"
    return (
        f"\n(Earlier in this conversation she reported {names}, which needs a doctor {when} "
        "(clinical rules). Do not call her symptoms normal or common, do not contradict that "
        f"advice, and end with one short reminder to get it checked by a doctor {when}.)"
    )


# ---------------------------------------------------------------- where she gets care (A11)

# Read back from the profile sentence get_user_profile_tool._format_care_sentence writes.
_CARE = re.compile(r"Her care: (public health facility|private, with her own doctor)(?:(?:, | at )([^.;\n]+))?\.")


def care_from_profile_text(profile_context: str) -> Tuple[Optional[str], Optional[str]]:
    """("public" | "private" | None, her facility or None)."""
    m = _CARE.search(profile_context or "")
    if not m:
        return None, None
    model = "public" if m.group(1).startswith("public") else "private"
    return model, (m.group(2) or "").strip() or None

