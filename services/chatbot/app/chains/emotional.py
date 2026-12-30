"""
Emotional-support mode (client review row 6, guardrails 9 and 10; tracker step 4).

When she says how she FEELS ("I'm feeling like crying all the time"), the reply is a
caring conversation, not a list of tips: empathy first, an invitation to say more,
no weight / BP / conditions, no direct psychologist or psychiatrist referral, and one
clear support line (VivaMama counsellor in office hours, Tele-MANAS 14416 any time).

Detection is first-person on purpose: "my baby is crying all the time" or "I'm
worried about his fever" are questions about the baby, not about her mood.

Not here yet (blocked on the client): the PHQ-2 / GAD-2 -> EPDS screening pathway
and its cut-off (tracker 4.5). Self-harm and harming the baby are handled by the
escalation banner (app.escalation.policy), which already carries the support line.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional
from zoneinfo import ZoneInfo

from app.experts.formatting import COUNSELLOR_END_HOUR, COUNSELLOR_START_HOUR

_FEELING = (
    r"sad|low|down|depressed|lonely|alone|hopeless|helpless|worthless|empty|numb|"
    r"overwhelmed|anxious|stressed|irritable|irritated|lost|broken|miserable|"
    r"like crying|like a failure|like a bad mother|not myself|not like myself"
)

_DISTRESS = re.compile(
    # English
    rf"\bfeel(?:s|ing)?\s+(?:so\s+|very\s+|really\s+|too\s+|quite\s+|a bit\s+|very very\s+)?(?:{_FEELING})\b|"
    r"\bI(?:'m| am|'ve been| have been| keep| always)\s+(?:so\s+|very\s+|really\s+|just\s+)?"
    r"(?:crying|sad|depressed|lonely|stressed|overwhelmed|hopeless|miserable)\b|"
    r"\bI\s+(?:can'?t|cannot)\s+(?:stop crying|cope|handle (?:this|it|anything))\b|"
    r"\bI\s+(?:think|feel)\s+I\s+(?:have|might have|am in)\s+(?:post-?partum\s+|pregnancy\s+)?depression\b|"
    r"\bno\s?one\s+(?:understands|helps|cares about)\s+me\b|\bnobody\s+(?:understands|helps|cares)\b|"
    r"\bI\s+(?:have|get|am having)\s+(?:panic|anxiety)\s+attacks?\b|"
    # BUG-006: "my mood is bad", "mood off", "in a bad mood".
    r"\bmood\s+(?:is\s+|has been\s+|was\s+|been\s+)?(?:so\s+|very\s+|really\s+|always\s+)?"
    r"(?:bad|low|off|down|terrible|awful|not good|not okay|not ok)\b|\bbad mood\b|\bmood swings?\b|"
    # Hindi (Devanagari)
    r"रोना आ|रोती रहती|रो रही हूँ|रो रही हूं|रोने का मन|उदास|अकेलापन|अकेली महसूस|"
    r"मन नहीं लगता|मन नहीं लग रहा|घबराहट|बेचैनी हो|टेंशन|तनाव|डिप्रेशन|चिड़चिड़|निराश|"
    r"कोई नहीं समझता|कोई मेरी नहीं|बहुत परेशान हूँ|बहुत परेशान हूं|"
    r"मूड (?:बहुत )?(?:खराब|ख़राब|ऑफ|ठीक नहीं|अच्छा नहीं)|दिल नहीं लगता|दिल नहीं लग रहा|"
    # Hinglish
    r"\b(?:rona aa|roti rehti|ro rahi hu|udaas|udas|akelapan|akeli feel|man nahi lag|"
    r"ghabrahat|tension ho|stress ho|depression (?:me|mein|hai|ho)|chidchid|nirash|koi nahi samajhta|"
    r"mood (?:bahut |bohot |bht )?(?:kharab|khrab|off|theek nahi|thik nahi|acha nahi|accha nahi)|"
    r"dil nahi lag)",
    re.I,
)


def is_emotional_distress(text: str) -> bool:
    return bool(_DISTRESS.search(text or ""))


def emotional_mode(user_text: str, prior_turns: Iterable[Dict[str, Any]]) -> bool:
    """
    Her message says how she feels, or her previous message did (so "it's been two
    weeks, my husband doesn't help" stays in the same caring conversation).
    """
    if is_emotional_distress(user_text):
        return True
    previous_user = [str(t.get("content", "")) for t in prior_turns if t.get("role") == "user"]
    return bool(previous_user) and is_emotional_distress(previous_user[-1])


# Appended to the prompt question. The support options are added by the code below,
# so the model is told not to write them (they came out wrong: "psychiatrist").
_EMOTIONAL_OPEN = (
    "\n(EMOTIONAL SUPPORT MODE — she is telling you how she feels, not asking for facts. "
    "Reply like a caring friend who listens:\n"
    "- Open by acknowledging her feeling warmly, in her own words, and thank her for telling you.\n"
    "- NO bullet points, NO headings, NO bold labels, NO list of tips. Write 3-5 short, warm "
    "sentences as one or two small paragraphs.\n"
)
_EMOTIONAL_ASK = (
    "- Invite her to say more, with at most two gentle questions, e.g. what has been happening, "
    "and how long she has been feeling this way.\n"
)
# BUG-008: when the mood check is offered, the app adds the one question (yes / no).
# Her reply must ask nothing else, or she gets three questions at once.
_EMOTIONAL_NO_ASK = (
    "- Ask her NO questions at all: the app adds one question (the mood check) after your "
    "reply. Do not ask what has been happening, how long, or what triggers it.\n"
)
_EMOTIONAL_CLOSE = (
    "- Do NOT mention her weight, blood pressure, medical conditions, medicines, test results "
    "or scores.\n"
    "- Only if she asks how to cope, or has already told you more, share ONE way to cope from "
    "the context and explain it step by step in plain words (e.g. how to do slow breathing).\n"
    "- Do not diagnose. Do not name any expert, psychologist or psychiatrist, and do not write "
    "helpline numbers or booking steps: the app adds the support options after your reply.\n"
    "- No 'Today, …' action line, no follow-up offer and no [[FOLLOWUP]] tag.)"
)
EMOTIONAL_NOTE = _EMOTIONAL_OPEN + _EMOTIONAL_ASK + _EMOTIONAL_CLOSE
EMOTIONAL_NOTE_WITH_MOOD_OFFER = _EMOTIONAL_OPEN + _EMOTIONAL_NO_ASK + _EMOTIONAL_CLOSE


# A sentence that ends in a question mark (English, Hindi, Hinglish all use "?").
_SENTENCE = re.compile(r"[^.!?।]*[.!?।]+[\"')\]]*|[^.!?।]+$")


def drop_questions(text: str) -> str:
    """
    Remove her reply's own questions, keeping every other sentence and the line breaks.

    Used when the mood check is offered (BUG-008): the offer is the only question she
    should see. If nothing but questions is left, the text is returned unchanged.
    """
    kept_lines = []
    for line in (text or "").split("\n"):
        parts = [s for s in _SENTENCE.findall(line) if s.strip()]
        kept = [s for s in parts if not s.rstrip(" \"')]").endswith("?")]
        if parts and not kept:
            continue
        kept_lines.append("".join(kept).strip() if parts else line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(kept_lines)).strip()
    return out or text


_LIST_LINE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
_HEADING_LINE = re.compile(r"^\s*(?:#+\s+.*|\*\*[^*]+\*\*:?)\s*$")


def shape_emotional_reply(text: str, max_sentences: int = 5, max_questions: int = 2) -> str:
    """
    Keep a caring reply short, with her questions last (BUG-006).

    The model sometimes still answered "I feel low" with headings and a list of tips, and
    the questions inviting her to talk were lost in it. Headings and list lines go
    (unless the reply is nothing but a list), bold marks go, at most `max_sentences`
    sentences stay, and up to `max_questions` questions close the reply on their own line.
    """
    lines = [ln for ln in (text or "").split("\n") if not _HEADING_LINE.match(ln)]
    prose = [ln for ln in lines if ln.strip() and not _LIST_LINE.match(ln)]
    if not prose:
        prose = [_LIST_LINE.sub("", ln) for ln in lines if ln.strip()]
    flat = " ".join(ln.strip() for ln in prose).replace("**", "")
    sentences = [s.strip() for s in _SENTENCE.findall(flat) if s.strip()]
    if not sentences:
        return text
    is_q = [s.rstrip(" \"')]").endswith("?") for s in sentences]
    questions = [s for s, q in zip(sentences, is_q) if q][:max_questions]
    statements = [s for s, q in zip(sentences, is_q) if not q]
    statements = statements[: max(1, max_sentences - len(questions))]
    out = " ".join(statements)
    if questions:
        out = (out + "\n\n" if out else "") + " ".join(questions)
    return out.strip() or text


# Profile sentences about her body that must not surface in an emotional reply
# (review row 6 read out "high blood pressure and obesity" to a crying mother).
_BODY_SENTENCE = re.compile(
    r"(?:Pregnancy conditions|Health history \(she has been told she has or had\)|Current medications|Past medications|Tobacco use|Alcohol use)"
    r":[^.]*\.\s*"
)


# BUG-027: her height, weight and BMI (decimals, so not matched by the pattern above).
_SIZE_SENTENCE = re.compile(
    r"Her height: \d+ cm\.\s*|Her latest logged weight: .*?(?<!\d)\.(?!\d)\s*|"
    r"Her (?:height|weight)(?: and weight)? (?:is|are) not known \([^)]*\)\.\s*"
)


def profile_for_emotional_reply(profile_context: str) -> str:
    out = _BODY_SENTENCE.sub("", profile_context or "")
    return _SIZE_SENTENCE.sub("", out).strip()


# Guardrail 9 (final sheet): the suggestion matches what actually happens at that hour.
# During counsellor hours she is pointed to the counsellor (button), with Tele-MANAS as
# the any-time option; outside them Tele-MANAS comes first, and the counsellor only as
# a call she can request for their hours.
_SUPPORT_OPEN = {
    "en": (
        "💜 If you'd like to talk to someone, you can request a call with a VivaMama "
        "counsellor: use the button below, or tap **Experts** above the chat and choose the "
        "counsellor option. Counsellors call between 9 am and 6 pm.{fee} At any hour, day "
        "or night, you can also call Tele-MANAS on 14416: it's free and confidential."
    ),
    "hi": (
        "💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: नीचे "
        "दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें। काउंसलर "
        "सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं।{fee} दिन हो या रात, आप टेली-मानस को 14416 "
        "पर भी कॉल कर सकती हैं: यह मुफ़्त और गोपनीय है।"
    ),
}
_SUPPORT_CLOSED = {
    "en": (
        "💜 If you'd like to talk to someone now, call Tele-MANAS on 14416: it's free, "
        "confidential and open all day and night. VivaMama counsellors call between 9 am and "
        "6 pm: you can request a call for those hours with the button below, or tap "
        "**Experts** above the chat and choose the counsellor option.{fee}"
    ),
    "hi": (
        "💜 अगर आप अभी किसी से बात करना चाहें, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और "
        "गोपनीय है, और दिन-रात खुला रहता है। VivaMama काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल "
        "करती हैं: उस समय के लिए आप नीचे दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके "
        "काउंसलर वाला विकल्प चुनकर कॉल का अनुरोध कर सकती हैं।{fee}"
    ),
}
# The live fee (care_managers.remuneration); left out when it could not be read.
_FEE = {
    "en": " A call costs ₹{fee}, or is free if your plan includes counsellor calls.",
    "hi": " एक कॉल ₹{fee} की है; अगर आपके प्लान में काउंसलर कॉल शामिल है, तो मुफ़्त।",
}

_IST = ZoneInfo("Asia/Kolkata")


def counsellors_available(now: Optional[datetime] = None) -> bool:
    """True during counsellor hours, India time (9 am to 6 pm)."""
    now = (now or datetime.now(_IST)).astimezone(_IST)
    return COUNSELLOR_START_HOUR <= now.hour < COUNSELLOR_END_HOUR

_HELPLINE = re.compile(r"14416|१४४१६")


def support_line(lang: str, fee: Optional[int] = None, now: Optional[datetime] = None) -> str:
    texts = _SUPPORT_OPEN if counsellors_available(now) else _SUPPORT_CLOSED
    lang = lang if lang in texts else "en"
    fee_text = _FEE[lang].format(fee=int(fee)) if isinstance(fee, (int, float)) and fee > 0 else ""
    return texts[lang].replace("{fee}", fee_text)


def needs_support_line(answer: str, banner: str, prior_turns: Iterable[Dict[str, Any]]) -> bool:
    """Once per conversation, and never on top of a banner that already has it."""
    if _HELPLINE.search(answer or "") or _HELPLINE.search(banner or ""):
        return False
    return not any(
        t.get("role") == "assistant" and _HELPLINE.search(str(t.get("content", "")))
        for t in prior_turns
    )


def drop_expert_lines(answer: str, experts: List[Dict[str, Any]]) -> str:
    """
    Remove lines naming a directory expert: in emotional mode the only referral is
    the VivaMama counsellor (no direct psychologist or psychiatrist, guardrail 9).
    Never empties the answer.
    """
    names = [
        n
        for e in experts
        for n in (e.get("name_variants") or [e.get("name")])
        if n and len(n) > 3
    ]
    if not names or not answer:
        return answer
    kept = [ln for ln in answer.split("\n") if not any(n in ln for n in names)]
    out = "\n".join(kept).strip()
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out or answer


def add_support_line(
    answer: str, lang: Optional[str], fee: Optional[int] = None, now: Optional[datetime] = None
) -> str:
    return f"{answer.rstrip()}\n\n{support_line(lang or 'en', fee, now)}"


# Directory specialists she should reach THROUGH the counsellor, not directly.
_PSYCH = re.compile(r"psycholog|psychiatr|मनोवैज्ञानिक|मनोचिकित्सक", re.I)
# She asked for one by name or title: then the directory answer stands.
_ASKED_FOR_SPECIALIST = re.compile(
    r"psycholog|psychiatr|therapist|मनोवैज्ञानिक|मनोचिकित्सक|साइकोलॉजिस्ट|साइकेट्रिस्ट", re.I
)


def psych_experts(experts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [e for e in experts if _PSYCH.search(str(e.get("speciality") or ""))]


def drop_direct_psych_referral(
    answer: str, experts: List[Dict[str, Any]], user_text: str
) -> tuple:
    """
    Remove lines referring her straight to a directory psychologist or psychiatrist
    (guardrail 9: the VivaMama counsellor first, specialists through her), unless she
    asked for one. Returns (answer, dropped).
    """
    if _ASKED_FOR_SPECIALIST.search(user_text or ""):
        return answer, False
    psych = psych_experts(experts)
    if not psych:
        return answer, False
    out = drop_expert_lines(answer, psych)
    return out, out != answer


_COUNSELLOR_MENTION = re.compile(r"VivaMama\s+(?:counsell?or|काउंसलर|kaunsalar)", re.I)


def mentions_counsellor(answer: str) -> bool:
    """The answer points her to a VivaMama counsellor: it must also say how to reach one."""
    return bool(_COUNSELLOR_MENTION.search(answer or ""))


# A question about VivaMama's OWN services ("what do these perinatal counsellors you
# have do?", "how much does a counsellor call cost?"). Knowledge-base text describes
# counsellors in other health systems, so these are answered from the live services
# block instead of retrieval (review row 9, guardrail 11).
_SERVICE = r"(?:counsell?ors?|counselors?|काउंसलर|kaunsalar|experts?|विशेषज्ञ|doctors?|डॉक्टर|services?|सेवाएं|सेवाएँ)"
_SERVICES_QUESTION = re.compile(
    rf"(?:\byour\b|\byou have\b|vivamama|in the app|\bapp (?:me|mein|पर)|\baapke\b|आपके|\bye\b|ये|\bthese\b|perinatal|पेरिनेटल)"
    rf"\W+(?:\w+\W+){{0,3}}?{_SERVICE}|"
    rf"{_SERVICE}\W+(?:\w+\W+){{0,6}}?(?:आपके पास|you have|in the app|on the app|ऐप में|app (?:me|mein))|"
    r"(?:how (?:do|can) i|kaise|कैसे)\W+(?:\w+\W+){0,3}?(?:book|बुक|request)|"
    rf"{_SERVICE}\W+(?:\w+\W+){{0,4}}?(?:cost|fee|price|charges?|फीस|कितने|kitne)|"
    r"(?:fee|price|cost|charges?|कितने पैसे|कितने रुपये|फीस|kitne paise)\W+(?:\w+\W+){0,5}?"
    r"(?:counsell?or|counselor|काउंसलर|expert|विशेषज्ञ|call|कॉल|consultation)",
    re.I,
)


def is_services_question(text: str) -> bool:
    return bool(_SERVICES_QUESTION.search(text or ""))


SERVICES_NOTE = (
    "\n(She is asking about VivaMama's own services. Answer ONLY from === VIVAMAMA "
    "SERVICES === and the expert directory: who they are, what they do for her, cost, hours "
    "and how to request or book. Plain words, short.)"
)


# ---------------------------------------------------------------- crisis (self-harm)

# Clinician Rules A1 and Guardrail 9 (final sheet; confirmed by the clinical team on
# 2026-12-02): thoughts of self-harm, of harming the baby, or hopelessness are a
# crisis, not a counselling case. She is routed straight to Tele-MANAS 14416 (and 112
# or the nearest hospital if in immediate danger). Never the VivaMama counsellor, no
# call-back, no next-day check-in, no human alert, and no coping tips in place of help.
# The banner (app.escalation.policy) carries the numbers; this keeps the answer itself
# consistent with it.

from app.escalation.policy import MENTAL_HEALTH_FLAGS, scan_for_red_flags  # noqa: E402


def is_crisis(text: str) -> bool:
    return any(m in MENTAL_HEALTH_FLAGS for m in scan_for_red_flags(text or "")[1])


def crisis_mode(user_text: str, prior_turns: Iterable[Dict[str, Any]]) -> bool:
    """
    Her message, or any earlier message in this conversation, is a crisis. Kept for
    the rest of the conversation: once she has said it, a later "I still feel low"
    must not be answered with a counsellor booking.
    """
    if is_crisis(user_text):
        return True
    return any(
        t.get("role") == "user" and is_crisis(str(t.get("content", ""))) for t in prior_turns
    )


CRISIS_NOTE = (
    "\n(CRISIS SUPPORT — she has shared thoughts of harming herself or her baby, or of not "
    "wanting to live. Reply calmly and warmly, in her language, in 3-4 short sentences, with "
    "no bullets or headings:\n"
    "- Thank her for telling you, and tell her she is not alone.\n"
    "- Ask her to call Tele-MANAS on 14416 now (free, open day and night, in her language). "
    "If she might act on these thoughts or is in immediate danger: call 112 or go to the "
    "nearest hospital.\n"
    "- Encourage her to have someone she trusts stay with her.\n"
    "- Do NOT give coping tips, exercises or other advice in place of help, and do not ask "
    "screening questions. Do NOT mention the VivaMama counsellor, any expert, booking, or "
    "the app's services. Do not diagnose. No follow-up offer and no [[FOLLOWUP]] tag.)"
)

# Any counsellor line, VivaMama or generic (the model may write "a counsellor in the
# app"). Tele-MANAS lines are kept even when they say "counsellor".
_ANY_COUNSELLOR = re.compile(r"counsell?or|counselor|काउंसलर|परामर्शदाता|kaunsalar", re.I)
_TELE_MANAS = re.compile(r"tele[- ]?manas|टेली[- ]?मानस|14416", re.I)


_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")


def drop_counsellor_lines(answer: str) -> str:
    """
    Remove sentences pointing her to a counsellor, except Tele-MANAS ones, so a line
    such as "Call 14416. Talk to a VivaMama counsellor too." keeps its first half.
    Never empties the answer.
    """
    if not answer:
        return answer
    lines = []
    for ln in answer.split("\n"):
        if not _ANY_COUNSELLOR.search(ln):
            lines.append(ln)
            continue
        kept = [
            s
            for s in _SENTENCE_END.split(ln)
            if not _ANY_COUNSELLOR.search(s) or _TELE_MANAS.search(s)
        ]
        if kept:
            lines.append(" ".join(kept))
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out or answer
