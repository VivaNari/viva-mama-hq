from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

# Each red flag: (label, severity, why). The label is what the banner names ("We
# detected fever") and what the session remembers as announced, so keep labels
# stable once shipped.
RED_FLAGS: List[tuple[str, str, str]] = [
    ("thoughts of self-harm", "HIGH", "You deserve immediate mental health support."),
    ("thoughts of harming the baby", "HIGH", "You deserve immediate mental health support."),
    ("feeling hopeless", "HIGH", "You deserve immediate mental health support."),
    # Clinician Rules A15. The banner never names it (others may see her screen).
    ("feeling unsafe at home", "HIGH", "You deserve to be safe."),
    ("soaking a pad an hour", "HIGH", "Heavy bleeding can be dangerous after delivery."),
    ("heavy bleeding", "HIGH", "Heavy bleeding needs urgent assessment."),
    ("passing large clots", "HIGH", "Heavy bleeding and clots need urgent assessment."),
    ("chest pain", "HIGH", "Chest pain can signal an emergency."),
    ("shortness of breath", "HIGH", "Sudden breathlessness needs urgent care."),
    ("not breathing or turning blue", "HIGH", "Breathing trouble or blue colour is an emergency."),
    ("fainting", "HIGH", "Fainting may indicate a serious condition."),
    ("seizure", "HIGH", "A seizure is an emergency."),
    ("vision changes", "MEDIUM", "Vision issues can relate to high blood pressure."),
    ("severe headache", "MEDIUM", "Severe headache may be a warning sign."),
    ("fever", "MEDIUM", "Fever could indicate infection."),
    ("calf pain", "MEDIUM", "Calf pain/swelling can indicate a blood clot."),
]

# How each red flag is written by mothers: English, Hinglish (Roman Hindi) and
# Hindi (Devanagari). Deliberately broad for the HIGH flags — a false alarm costs a
# banner, a miss leaves her without the emergency message — but narrow enough that
# everyday questions do not trip them ("will this medicine hurt my baby?", "my back
# pain is killing me", "delivery ke baad bleeding kab tak hoti hai", "faint line on
# the test"). tests/test_red_flags.py pins both sides.
#
# This is not the clinical red-flag list (stage-specific triggers such as bleeding
# after 20 weeks); that list is owned by the clinical team and will extend this one.
_PATTERNS: Dict[str, str] = {
    "thoughts of self-harm": (
        r"suicid|self[- ]?harm|\bkill(?:ing)? my ?self|\bend(?:ing)? (?:my (?:own )?life|it all)\b|"
        r"take my (?:own )?life|\bwant(?:ed)? to die\b|wish i (?:was|were) dead|"
        r"(?:don'?t|do not) want to (?:live|be alive)|(?:hurt|harm)(?:ing)? my ?self|"
        r"marna chah|mar ?ja(?:u|oo)n|mar jaana chah|mar jana chah|khud ?kushi|"
        r"jaan de (?:du|doo|dun|doon)|jeena nahi chah|zinda nahi rehna|"
        # Clinician Rules A1: indirect Hinglish and Hindi wording.
        r"jee?ne ka (?:mann?|dil) nahi|jee?ne ki (?:ichh?a|icchh?a) nahi|"
        r"(?:khud|apne aap) ko (?:nuksa+n|nukasan|chot|khatam|khatm)|"
        r"sab (?:kuch )?(?:khatam|khatm) kar (?:du|doo|dun|doon|dungi|doongi|lu|loon|lungi)\b|"
        r"जीने का (?:मन|दिल) नहीं|जीने की इच्छा नहीं|"
        r"सब (?:कुछ )?(?:खत्म|ख़त्म) कर (?:दू|दूँ|दूं|दूंगी|दूँगी|लू|लूँ|लूंगी)|"
        r"आत्महत्या|खुदकुशी|ख़ुदकुशी|मरना चाह|मर जाऊ|मर जाना चाह|जीना नहीं चाह|जान दे दू|"
        r"(?:खुद|अपने आप) को (?:नुकसान|चोट|ख़त्म|खत्म)"
    ),
    "thoughts of harming the baby": (
        r"(?:want(?:ed)? to|thoughts? (?:of|about)|feel(?:ing)? like|urge to|"
        r"(?:scared|afraid|worried) (?:that )?i(?:'ll| will| might| may))\s+"
        r"(?:hurt(?:ing)?|harm(?:ing)?|kill(?:ing)?|shak(?:e|ing)|smother(?:ing)?|drown(?:ing)?)"
        r" (?:my|the) (?:baby|child|son|daughter)|"
        r"bach?che ko (?:maarne|marne|nuksan pahunchane|nuksaan pahunchane) (?:ka|ke) "
        r"(?:mann|man|khayal|khyal|vichar)|"
        r"बच्चे को (?:मारने|नुकसान पहुँचाने|नुकसान पहुंचाने) (?:का|के) (?:मन|ख़याल|ख्याल|विचार)|"
        # Clinician Rules A1: "bacche ko kuch kar dungi".
        r"(?:bach?c?he|baby) ko kuch kar (?:du|doo|dun|doon|dungi|doongi|daalu|dalu|daalungi)\b|"
        r"(?:बच्चे|बेबी) को कुछ कर (?:दू|दूँ|दूं|दूंगी|दूँगी|डालू|डालूँ|डालूंगी)"
    ),
    # Clinician Rules A1: hopelessness is part of the safety branch.
    "feeling hopeless": (
        r"\bhopeless\b(?! (?:at|with|in|about)\b)|no hope left|lost all hope|"
        r"(?:can'?t|cannot) go on (?:like this|anymore|any more)|"
        r"no point (?:in )?(?:living|going on)|nothing to live for|"
        r"(?:no|not any) reason to live|better off without me|"
        r"koi (?:umeed|ummeed|ummid|asha) nahi|jee?ne ka (?:koi )?(?:fayda|faida|matlab) nahi|"
        r"कोई (?:उम्मीद|आशा) नहीं (?:बची|रही)|जीने का (?:कोई )?(?:फायदा|फ़ायदा|मतलब) नहीं"
    ),
    # Clinician Rules A15: violence or fear at home, by someone at home. A person word is
    # required so "the baby kicks me" or "my back hurts" do not match.
    "feeling unsafe at home": (
        r"domestic (?:violence|abuse)|gharelu hinsa|घरेलू हिंसा|dowry harass\w*|dahej (?:ke liye )?(?:tang|pareshan|maar)\w*|"
        r"दहेज के लिए (?:तंग|परेशान|मार)|"
        r"(?:\b(?:husband|partner|in-?laws|mother-?in-?law|father-?in-?law|boyfriend|he|they|saas|sasur|pati|devar|jeth)\b|"
        r"पति|सास|ससुर|ससुराल वाले|देवर|जेठ)\s+(?:\S+\s+){0,5}?(?:hits?|hitting|beats?|beating|beat me|slaps?|slapped|"
        r"kicks? me|kicked me|punch\w*|chok\w*|burn\w*|abus\w*|tortur\w*|threaten\w*|"
        r"maar(?:ta|te|ti|tey)\b|mar(?:ta|te|ti)\s+(?:hai|hain|he)|peet(?:ta|te|ti)\b|thappad|dhamk\w*|"
        r"\bgaali\b|मारता|मारते|मारती|पीटता|पीटते|पीटती|थप्पड़|धमकी|धमकाता|प्रताड़ित|गाली)|"
        r"\b(?:scared|afraid|frightened) (?:of|to go) (?:my )?(?:husband|partner|in-?laws|home|him)\b|"
        r"(?:pati|husband|saas|sasur)\s+se\s+(?:darr?|dar)\s+lag|(?:पति|सास|ससुर|ससुराल)\s+से\s+डर\s+लग|"
        r"\bmaar[- ]?peet\b|मारपीट"
    ),
    "soaking a pad an hour": (
        r"soak\w* (?:through )?(?:a |one |my |the )?pads?\b|"
        r"pads? (?:every|each|in an?|per|within an?) hour|"
        r"ghante (?:me|mein|mai) (?:ek |1 )?pad|घंटे में (?:एक |1 )?पैड"
    ),
    "heavy bleeding": (
        r"heavy bleeding|bleeding (?:very )?(?:heavily|a lot|too much|non-?stop)|"
        r"(?:lot of|excessive|severe|profuse) bleeding|"
        r"(?:bahut|bohot|bohut|kaafi|bahot) (?:zyada |jyada |jada )?(?:khoon|bleeding|blood)|"
        r"(?:zyada|jyada) (?:khoon|bleeding) (?:aa|ho|beh)|"
        r"(?:khoon|bleeding) ruk (?:nahi|nhi)|"
        r"बहुत (?:ज़्यादा |ज्यादा )?(?:खून|ब्लीडिंग|रक्तस्राव)|(?:खून|ब्लीडिंग) रुक नहीं"
    ),
    "passing large clots": (
        r"passing large clots|(?:large|big|huge|golf[- ]?ball|lemon)[- ](?:sized )?(?:blood )?clots?|"
        r"bade (?:bade )?(?:thakke|clots?)|बड़े (?:बड़े )?(?:थक्के|क्लॉट)"
    ),
    "chest pain": (
        r"chest pain|pain in (?:my )?chest|"
        r"(?:seene|sine|chhati|chaati) (?:me|mein|mai) dard|(?:सीने|छाती) में दर्द"
    ),
    "shortness of breath": (
        r"short(?:ness)? of breath|can'?t breathe|cannot breathe|unable to breathe|"
        r"(?:difficulty|trouble|struggling|hard) (?:in )?breathing|breathless|"
        r"saa?ns (?:lene )?(?:me|mein|mai) (?:taklee?f|dikk?at|pareshani)|"
        r"सा[ंँ]स (?:लेने )?में (?:तकलीफ|तकलीफ़|दिक्कत|परेशानी)"
    ),
    "not breathing or turning blue": (
        r"(?:not|isn'?t|stopped|stops) breathing|turn(?:ing|ed|s)? blue|blue lips|"
        r"saa?ns (?:nahi|nhi) (?:le|aa) rah|neela pad|नीला पड़|सा[ंँ]स नहीं (?:ले|आ) रह"
    ),
    "fainting": (
        r"\bfaint(?:ed|ing)\b|feel(?:ing)? faint|passed out|pass(?:ing)? out|unconscious|"
        r"lost consciousness|blacked out|behosh|बेहोश"
    ),
    "seizure": (
        r"seizures?|convuls\w*|(?:having|had|getting|got) (?:a )?fits?\b|"
        r"fits? (?:aa|aaye|aate|aane|pad)|daura pad|mirgi|दौरा पड़|मिर्गी"
    ),
    "vision changes": (
        r"vision changes|blurr?(?:ed|y) vision|(?:seeing|see) (?:spots|stars|flashes)|"
        r"dhundh?la dikh|(?:aankhon|ankhon) ke (?:aage|samne) andhera|धुंधला दिख|"
        r"आ[ंँ]खों के (?:आगे|सामने) अंधेरा"
    ),
    "severe headache": (
        r"(?:severe|bad|terrible|worst|intense) headache|"
        r"(?:bahut|bohot|tez|tej) (?:zyada |jyada )?(?:sir|sar) ?dard|"
        r"सिर में (?:बहुत|तेज़|तेज) दर्द|(?:बहुत|तेज़|तेज) सिरदर्द"
    ),
    "fever": r"fever|bukh?aa?r|बुखार",
    "calf pain": (
        r"calf (?:pain|swelling)|(?:pain|swelling) in (?:my )?calf|"
        r"pindl?i (?:me|mein) (?:dard|sujan)|पिंडली में (?:दर्द|सूजन)"
    ),
}

_COMPILED = {label: re.compile(_PATTERNS[label], re.IGNORECASE) for label, _s, _m in RED_FLAGS}

# Matches that are about her mind, not her body: they get the support banner
# (Tele-MANAS and 112), not "seek urgent medical attention". Clinician Rules A1 and
# Guardrail 9: this is a crisis, not a counselling case, so it is never routed to the
# VivaMama counsellor (app.chains.emotional.crisis_mode).
# Clinician Rules A15: its own discreet banner (112, Women Helpline 181, VivaMama counsellor).
SAFETY_AT_HOME = "feeling unsafe at home"

MENTAL_HEALTH_FLAGS = frozenset(
    {"thoughts of self-harm", "thoughts of harming the baby", "feeling hopeless"}
)


def _max_severity(a: str, b: str) -> str:
    order = {"NONE": 0, "MEDIUM": 1, "HIGH": 2}
    return a if order[a] >= order[b] else b


def severity_for(matches: List[str]) -> str:
    """
    INPUT : matches - phrases already known to come from RED_FLAGS.
    OUTPUT: "NONE" | "MEDIUM" | "HIGH"
    WHY   : a banner is sometimes built from a SUBSET of what we matched
            (e.g. only the check-in symptoms we have not announced yet),
            so its severity must be recomputed from that subset.
    """
    from app.escalation.clinical_rules import LABEL_SEVERITY

    severity_by_phrase = {phrase: sev for phrase, sev, _msg in RED_FLAGS}
    severity_by_phrase.update(LABEL_SEVERITY)

    level = "NONE"
    for phrase in matches:
        sev = severity_by_phrase.get(phrase)
        if sev:
            level = _max_severity(level, sev)

    return level


_NEGATION_PREFIXES = ("no ", "not ", "none ", "never ", "normal", "no,", "no.")


def extract_affirmative_recovery_answers(recovery_text: str) -> str:
    """
    From the recovery check-in block, return only the user's affirmative
    'A:' answers — skipping system questions (Q: lines) and answers that
    start with a clear negation ("No fever", "Not applicable", etc.).
    This prevents keyword matches on question text or denied symptoms.
    """
    lines = []
    for line in recovery_text.split("\n"):
        stripped = line.strip()
        if not stripped.startswith("A:"):
            continue
        answer = stripped[2:].strip()
        if any(answer.lower().startswith(p) for p in _NEGATION_PREFIXES):
            continue
        lines.append(answer)
    return "\n".join(lines)


def scan_for_red_flags(text: str) -> Tuple[str, List[str]]:
    """
    INPUT :
      text (string) - any user text to scan (English, Hinglish or Hindi).
    OUTPUT:
      (level, matches)
        level   = "NONE" | "MEDIUM" | "HIGH"
        matches = labels of the red flags we detected, in RED_FLAGS order
    SIMPLE IDEA:
      Match each red flag's patterns against the text (case-insensitive).
      If several match, the level is the highest severity among them.
    """
    if not text:
        return "NONE", []

    level = "NONE"
    matches: List[str] = []

    for label, sev, _msg in RED_FLAGS:
        if _COMPILED[label].search(text):
            matches.append(label)
            level = _max_severity(level, sev)

    return level, matches


# ---------------------------------------------------------------- banner text

# The banner's last sentence, in each language. app.chains.followup strips
# everything up to it from saved turns, so keep these exact.
# The mobile app skips these lines when reading a reply aloud (apps/mobile messageHelpers
# FINE_PRINT): change both together.
BANNER_TAILS = {
    "en": "This assistant shares wellness information only and does not provide diagnosis.",
    "hi": "यह सहायक केवल सामान्य स्वास्थ्य जानकारी देता है और निदान नहीं करता।",
}

# Where the red flag came from decides how we open the banner. Naming the
# source matters: a symptom pulled from a check-in she logged days ago must
# not read as if we just diagnosed her mid-conversation.
_SOURCE_LEADINS = {
    "en": {
        "message": "You mentioned {matches}.",
        "checkin": "As per your recently logged recovery check-in, we noticed {matches}.",
        "profile": "Based on your health profile, we noticed {matches}.",
        "document": "The report you shared shows {matches}.",
        "record": "This record shows {matches}.",
    },
    "hi": {
        "message": "आपने {matches} के बारे में बताया है।",
        "checkin": "आपके हाल ही में दर्ज किए गए रिकवरी चेक-इन के अनुसार, हमने {matches} देखा।",
        "profile": "आपकी स्वास्थ्य प्रोफ़ाइल के आधार पर, हमने {matches} देखा।",
        "document": "आपकी साझा की गई रिपोर्ट में {matches} दिख रहा है।",
        "record": "इस रिकॉर्ड में {matches} दिख रहा है।",
    },
}

_LABELS_HI = {
    "feeling unsafe at home": "घर में असुरक्षित महसूस करना",
    "thoughts of self-harm": "खुद को नुकसान पहुँचाने के विचार",
    "thoughts of harming the baby": "बच्चे को नुकसान पहुँचाने के विचार",
    "feeling hopeless": "गहरी निराशा",
    "soaking a pad an hour": "एक घंटे में पैड भीग जाना",
    "heavy bleeding": "बहुत ज़्यादा खून बहना",
    "passing large clots": "खून के बड़े थक्के",
    "chest pain": "सीने में दर्द",
    "shortness of breath": "सांस लेने में तकलीफ़",
    "not breathing or turning blue": "सांस न लेना या नीला पड़ना",
    "fainting": "बेहोशी",
    "seizure": "दौरा पड़ना",
    "vision changes": "धुंधला दिखना",
    "severe headache": "तेज़ सिरदर्द",
    "fever": "बुखार",
    "calf pain": "पिंडली में दर्द या सूजन",
}

_TEXT = {
    "en": {
        # Clinician Rules A19: calm, one action with a timeframe, why, and thanks. Never
        # "dangerous", "emergency", "serious" or "risk of death".
        "high_title": "**Please see a doctor now**",
        "high_steps": (
            "What you describe needs a doctor to check you in person, and it is best not to "
            "wait. Please go to {now_place} now. Call 108 if you need transport. You "
            "did the right thing by telling me."
        ),
        "high_steps_baby": (
            "What you describe needs a doctor to check your baby in person, and it is best not "
            "to wait. Please take your baby to {now_place} now. Call 108 if you need "
            "transport. You did the right thing by telling me."
        ),
        "medium_steps_baby": (
            "A doctor should examine your baby today so you can be sure all is well. Please "
            "take your baby to {today_place} today."
        ),
        "medium_title": "**Please see a doctor today**",
        "medium_steps": (
            "A doctor should examine this today so you can be sure all is well. Please visit "
            "{today_place} today."
        ),
        "support_title": "**You don't have to go through this alone**",
        "support_body": (
            "What you are feeling matters, and help is available right now. Please call "
            "Tele-MANAS on 14416 now: it is free and confidential, open day and night, and "
            "you can talk in your own language. If you might act on these thoughts or are "
            "in immediate danger, call 112 or go to the nearest hospital. If you can, ask "
            "someone you trust to stay with you."
        ),
        "also": (
            "You also mentioned {matches}: this needs a doctor to check you in person, and it "
            "is best not to wait."
        ),
        # A15: discreet — it never names what she described.
        "safety_title": "**You are not alone**",
        "safety_body": (
            "Thank you for telling me. What you shared matters, and help is available. If you are "
            "not safe right now, call 112. For support at any time, call the Women Helpline on 181 "
            "(free and confidential). You can also request a call with a VivaMama counsellor: tap "
            "**Experts** above the chat and choose the counsellor option (calls between 9 am and 6 pm)."
        ),
        "safety_also": "For safety at home, the Women Helpline on 181 is open at any time.",
    },
    "hi": {
        "high_title": "**कृपया अभी डॉक्टर को दिखाएँ**",
        "high_steps": (
            "आप जो बता रही हैं, उसके लिए डॉक्टर का आपको खुद देखना ज़रूरी है, और इंतज़ार न करना "
            "ही बेहतर है। कृपया अभी {now_place} जाएँ। जाने के लिए गाड़ी चाहिए तो 108 पर "
            "कॉल करें। आपने मुझे बताकर बिल्कुल सही किया।"
        ),
        "high_steps_baby": (
            "आप जो बता रही हैं, उसके लिए डॉक्टर का आपके बच्चे को खुद देखना ज़रूरी है, और इंतज़ार "
            "न करना ही बेहतर है। कृपया बच्चे को अभी {now_place} ले जाएँ। जाने के लिए गाड़ी "
            "चाहिए तो 108 पर कॉल करें। आपने मुझे बताकर बिल्कुल सही किया।"
        ),
        "medium_steps_baby": (
            "डॉक्टर को आज ही आपके बच्चे की जाँच करनी चाहिए, ताकि आप निश्चिंत हो सकें कि सब ठीक "
            "है। कृपया बच्चे को आज ही {today_place} ले जाएँ।"
        ),
        "medium_title": "**कृपया आज ही डॉक्टर को दिखाएँ**",
        "medium_steps": (
            "डॉक्टर को आज ही इसकी जाँच करनी चाहिए, ताकि आप निश्चिंत हो सकें कि सब ठीक है। "
            "कृपया आज ही {today_place} जाएँ।"
        ),
        "support_title": "**आप अकेली नहीं हैं**",
        "support_body": (
            "आप जो महसूस कर रही हैं वह मायने रखता है, और मदद अभी उपलब्ध है। कृपया अभी Tele-MANAS "
            "को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, दिन-रात खुला रहता है, और आप अपनी "
            "भाषा में बात कर सकती हैं। अगर आपको लगे कि आप इन विचारों पर अमल कर सकती हैं या आप "
            "तुरंत खतरे में हैं, तो 112 पर कॉल करें या नज़दीकी अस्पताल जाएँ। हो सके तो किसी "
            "भरोसेमंद व्यक्ति को अपने पास रहने के लिए कहें।"
        ),
        "also": (
            "आपने {matches} के बारे में भी बताया: इसके लिए डॉक्टर का आपको खुद देखना ज़रूरी है, "
            "और इंतज़ार न करना ही बेहतर है।"
        ),
        "safety_title": "**आप अकेली नहीं हैं**",
        "safety_body": (
            "मुझे बताने के लिए धन्यवाद। आपने जो बताया वह मायने रखता है, और मदद उपलब्ध है। अगर आप "
            "अभी सुरक्षित नहीं हैं, तो 112 पर कॉल करें। किसी भी समय मदद के लिए महिला हेल्पलाइन "
            "181 पर कॉल करें (मुफ़्त और गोपनीय)। आप VivaMama काउंसलर से कॉल का अनुरोध भी कर सकती "
            "हैं: चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें (कॉल सुबह 9 से शाम "
            "6 बजे के बीच)।"
        ),
        "safety_also": "घर में सुरक्षा के लिए महिला हेल्पलाइन 181 किसी भी समय उपलब्ध है।",
    },
}


# Clinician Rules A11: where she is sent depends on her care choice (onboarding
# `care_model`) — public: her facility; private: her own doctor; always 108 for
# transport. Unknown: the general wording.
def _places(lang: str, care: Optional[Tuple[Optional[str], Optional[str]]]) -> Dict[str, str]:
    model, facility = care or (None, None)
    if lang == "hi":
        if model == "public":
            fac = facility or "अपने स्वास्थ्य केंद्र"
            return {"now_place": f"{fac} या नज़दीकी अस्पताल", "today_place": f"{fac} पर" if facility else "अपने स्वास्थ्य केंद्र पर"}
        if model == "private":
            return {"now_place": "अपने डॉक्टर के पास या नज़दीकी अस्पताल", "today_place": "अपने डॉक्टर के पास"}
        return {"now_place": "नज़दीकी अस्पताल", "today_place": "अपने डॉक्टर या स्वास्थ्य केंद्र पर"}
    if model == "public":
        fac = facility or "your health facility"
        return {"now_place": f"{fac} or the nearest hospital", "today_place": fac}
    if model == "private":
        return {
            "now_place": "your doctor or the nearest hospital",
            "today_place": "your own doctor (or a VivaMama expert in the app)",
        }
    return {"now_place": "the nearest hospital", "today_place": "your doctor or health facility"}


def banner_language(user_text: str) -> str:
    """'hi' when she wrote Hindi, in Devanagari or Hinglish, else 'en' (BUG-009)."""
    from app.language import template_language

    return template_language(user_text)


def _names(matches: List[str], lang: str) -> str:
    if lang == "hi":
        from app.escalation.clinical_rules import LABELS_HI

        return ", ".join(_LABELS_HI.get(m) or LABELS_HI.get(m, m) for m in matches)
    return ", ".join(matches)


def format_escalation_banner(
    level: str,
    matches: List[str],
    source: str = "message",
    lang: str = "en",
    care: Optional[Tuple[Optional[str], Optional[str]]] = None,
) -> str:
    """
    INPUT :
      level   = "NONE" | "MEDIUM" | "HIGH"
      matches = phrases that triggered the alert
      source  = "message" (her current message) | "checkin" (recovery
                check-in answers) | "profile" (stored health profile) |
                "document" (a report she attached) | "record" (a saved
                health record)
      lang    = "en" | "hi" (Hindi when she writes in Devanagari)
    OUTPUT:
      banner string to prepend to the answer (or "" if no alert)

    HUMAN BEHAVIOR:
      - Self-harm, harming the baby or hopelessness: a support banner with
        Tele-MANAS (14416, day and night), 112 or the nearest hospital, and someone
        she trusts. Never the VivaMama counsellor (Clinician Rules A1, Guardrail 9).
      - If HIGH (Now): the A19 "see a doctor now" wording, nearest hospital, 108.
      - If MEDIUM (Today): the A19 "see a doctor today" wording.
      - Say where the symptom came from, so context-derived alerts are
        never mistaken for something she just told us.
      - Always remind that the assistant gives wellness info only.
    """
    if level == "NONE":
        return ""

    lang = lang if lang in _TEXT else "en"
    text = _TEXT[lang]
    tail = BANNER_TAILS[lang]

    mental = [m for m in matches if m in MENTAL_HEALTH_FLAGS]
    unsafe = SAFETY_AT_HOME in matches
    physical = [m for m in matches if m not in MENTAL_HEALTH_FLAGS and m != SAFETY_AT_HOME]
    if mental:
        body = text["support_body"]
        if unsafe:
            body += " " + text["safety_also"]
        if physical:
            body += " " + text["also"].format(matches=_names(physical, lang))
        return f"{text['support_title']}\n\n{body}\n\n{tail}"
    if unsafe:
        body = text["safety_body"]
        if physical:
            body += " " + text["also"].format(matches=_names(physical, lang))
        return f"{text['safety_title']}\n\n{body}\n\n{tail}"

    matched_text = _names(matches, lang) if matches else (
        "चेतावनी वाले लक्षण" if lang == "hi" else "red-flag symptoms"
    )
    leadins = _SOURCE_LEADINS[lang]
    leadin = leadins.get(source, leadins["message"]).format(matches=matched_text)

    from app.escalation.clinical_rules import CHILD_LABELS

    # Every symptom is about her baby or child: "needs a doctor to check your baby".
    baby = bool(matches) and all(m in CHILD_LABELS for m in matches)
    suffix = "_baby" if baby else ""
    if level == "HIGH":
        title, next_steps = text["high_title"], text["high_steps" + suffix]
    else:
        title, next_steps = text["medium_title"], text["medium_steps" + suffix]
    next_steps = next_steps.format(**_places(lang, care))

    return f"{title}\n\n{leadin} {next_steps}\n\n{tail}"
