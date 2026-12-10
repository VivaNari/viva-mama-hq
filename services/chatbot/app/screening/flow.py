"""
Clinician Rule A5: the mood check, as a fixed flow outside the model.

  offer (low mood noticed) → her consent → PHQ-2 (2 questions)
  PHQ-2 below 3            → supportive steps; result saved
  PHQ-2 3 or more          → offer the EPDS (10 questions) → result by score:
      item 10 above 0      → self-harm path (A1): Tele-MANAS banner, no counsellor
      13 or more           → see someone today, by care model (A11)
      items 3-5 total 6+   → acknowledge her worry, same referral
      10-12                → watch mood and sleep, check again in 2 weeks, referral if she wishes
      0-9                  → supportive steps
Results are explained kindly and never labelled ("depression" is never said).

State lives in session memory between turns (`memory.get/set_screening_state`). Each
step is one short templated reply, so a screening turn makes no model call. The
result goes back to the core server (`screening_result`), which saves it on the user;
the profile then says when she was last checked, so she is not asked again within
two weeks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Dict, Iterable, Optional, Tuple

from app.screening.instruments import (
    CUTOFFS,
    EPDS,
    EPDS_ANXIETY_ITEMS,
    EPDS_SELF_HARM_ITEM,
    PHQ2,
    Instrument,
    version,
)

RECHECK_DAYS = 14


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# ---------------------------------------------------------------- when to offer

# Signs of low mood she may give without naming it (A5): sleep, appetite, no joy in the baby.
LOW_MOOD_SIGNS = _rx(
    r"\bcan'?t sleep even when (?:the )?baby sleeps\b|\b(?:no|lost (?:my )?) appetite\b|\bdon'?t feel like eating\b|"
    r"\bdon'?t (?:enjoy|feel (?:anything|connected|close)) (?:for |to |with )?(?:my |the )?baby\b|"
    r"\bnot enjoying (?:my |the )?baby\b|\bno interest in (?:anything|my baby)\b|\bnothing makes me happy\b|"
    r"\bbaby (?:ke saath|se) (?:mann|man|pyaar) nahi\b|\bkuch acha nahi lagta\b|\bbhookh nahi lagti\b|"
    r"बच्चे (?:के साथ|से) (?:मन|प्यार) नहीं|कुछ अच्छा नहीं लगता|भूख नहीं लगती|नींद नहीं आती"
)
# She asks for a check herself.
ASKS_FOR_CHECK = _rx(
    r"\b(?:check|test|screen)\w*\b.{0,20}\b(?:my )?(?:mood|depression|mental health)\b|"
    r"\bam i (?:depressed|having (?:post-?partum )?depression)\b|\bdo i have (?:post-?partum )?depression\b|"
    r"\bdepression (?:test|check)\b|\bmood check\b|डिप्रेशन (?:तो नहीं|है क्या)|मूड (?:चेक|जांच)"
)

_LAST_CHECK = re.compile(r"Mood check: last completed on (\d{4}-\d{2}-\d{2})")


def checked_recently(profile_context: str, today: Optional[date] = None) -> bool:
    m = _LAST_CHECK.search(profile_context or "")
    if not m:
        return False
    try:
        last = date.fromisoformat(m.group(1))
    except ValueError:
        return False
    return ((today or date.today()) - last).days < RECHECK_DAYS


def should_offer(
    text: str,
    prior_turns: Iterable[Dict[str, Any]],
    profile_context: str,
    stage: Optional[str],
    emotional: bool,
    state: Optional[Dict[str, Any]],
) -> bool:
    """
    Offer the mood check when low mood shows: she asks for it, gives a low-mood sign,
    or is still talking about how she feels on a second turn (the first emotional
    answer listens first). Once per session, not within two weeks of the last one,
    and only in pregnancy or after delivery.
    """
    if state or stage not in ("pregnancy", "postpartum"):
        return False
    if checked_recently(profile_context):
        return False
    if ASKS_FOR_CHECK.search(text or "") or LOW_MOOD_SIGNS.search(text or ""):
        return True
    if not emotional:
        return False
    from app.chains.emotional import is_emotional_distress

    earlier = [str(t.get("content", "")) for t in prior_turns if t.get("role") == "user"]
    return bool(earlier) and is_emotional_distress(earlier[-1])


# Added to the model's question so its answer does not end with a question of its own.
OFFER_NOTE = (
    "\n(MOOD CHECK OFFER: the app adds one question after your answer, so ask her NO questions "
    "yourself — not what has been happening, not how long — and make no offer. Acknowledge what "
    "she told you warmly in 2-3 sentences, using her details (e.g. how long, sleep, crying).)"
)

_OFFER = {
    "en": (
        "If you are okay with it, I can ask you 2 short questions about how you have been "
        "feeling. It helps me understand how best to support you. Shall we do it? (yes / no)"
    ),
    "hi": (
        "अगर आप ठीक समझें, तो मैं आपसे 2 छोटे सवाल पूछ सकती हूँ कि आप कैसा महसूस कर रही हैं। "
        "इससे मुझे समझने में मदद मिलेगी कि मैं आपका साथ कैसे दूँ। क्या हम करें? (हाँ / नहीं)"
    ),
}


def offer_text(lang: str) -> str:
    return _OFFER["hi" if lang == "hi" else "en"]


def new_offer_state(lang: str, stage: Optional[str], care: Optional[str]) -> Dict[str, Any]:
    return {"step": "consent", "lang": "hi" if lang == "hi" else "en", "stage": stage, "care": care}


# ---------------------------------------------------------------- reading her answer

_DIGITS = {"1": 0, "2": 1, "3": 2, "4": 3, "१": 0, "२": 1, "३": 2, "४": 3}
_WORDS = {
    "one": 0, "two": 1, "three": 2, "four": 3, "first": 0, "second": 1, "third": 2, "fourth": 3,
    "ek": 0, "do": 1, "teen": 2, "char": 3, "chaar": 3, "एक": 0, "दो": 1, "तीन": 2, "चार": 3,
}
_STOP = _rx(
    r"^\s*(?:stop|cancel|skip|quit|exit|enough|later|not now|i don'?t want|no more|band karo|bas|rehne do|"
    r"baad mein|nahi karna|रुको|बंद करो|बस|रहने दो|बाद में|नहीं करना)\b"
)
_PUNCT = re.compile(r"[^\w\sऀ-ॿ]")


def _norm(s: str) -> str:
    return " ".join(_PUNCT.sub(" ", (s or "").lower()).split())


def parse_choice(reply: str, options: Tuple[Tuple[str, int], ...]) -> Optional[int]:
    """The 0-based option she chose, or None."""
    text = _norm(reply)
    if not text:
        return None
    m = re.match(r"^(?:option\s+)?([1-4१-४])(?:\s|$)", text)
    if m:
        return _DIGITS[m.group(1)]
    if text in _WORDS:
        return _WORDS[text]
    labels = [_norm(label) for label, _ in options]
    if text in labels:
        return labels.index(text)
    found = [i for i, label in enumerate(labels) if label and label in text]
    # The longest label wins ("not at all" inside "no not at all"); a tie is unclear.
    if found:
        found.sort(key=lambda i: len(labels[i]), reverse=True)
        if len(found) == 1 or len(labels[found[0]]) > len(labels[found[1]]):
            return found[0]
    return None


# ---------------------------------------------------------------- texts

_T = {
    "en": {
        "q": "**Question {n} of {total}**",
        "reply": "Reply with the number (1-4), or say stop.",
        "again": "Sorry, I didn't catch that. Please reply with a number from 1 to 4, or say stop.",
        "declined": "That's completely okay. I'm here whenever you want to talk.",
        "stopped": "That's okay, we can stop here. I'm here whenever you want to talk.",
        "epds_offer": (
            "Thank you for answering. It sounds like the past two weeks have been hard. Would you "
            "be okay answering 10 more short questions about the past 7 days? It takes about 3 "
            "minutes. (yes / no)"
        ),
        "source": "_(Edinburgh Postnatal Depression Scale, Cox, Holden & Sagovsky, 1987)_",
        "steps": (
            "A few things that can help: rest when you can, share the work at home with family, "
            "talk to someone you trust about how you feel, and try slow breathing for a few minutes "
            "(breathe in counting to 4, out counting to 6)."
        ),
        "support": "Thank you for answering. From your answers, you seem to be coping, even if some days are hard.",
        "anytime": "If things change, you can talk to me any time.",
        "watch": (
            "Thank you for answering. Your answers show the past week has been a bit difficult. "
            "Keep an eye on your mood and sleep, and I can ask these questions again in 2 weeks."
        ),
        "watch_phq": (
            "That's okay. Your answers show the past two weeks have been hard. Keep an eye on your "
            "mood and sleep, and I can check in with you again in 2 weeks."
        ),
        "sooner": "If you would like to talk to someone sooner: {place}.",
        "refer": (
            "Thank you for answering so honestly. Your answers show that the past week has been "
            "really hard for you, and you deserve support with this. Please talk to someone today: "
            "{place}."
        ),
        "worry_too": "You have also been carrying a lot of worry, and they can help with that too.",
        "worry": (
            "Thank you for answering. Your answers show you have been carrying a lot of worry this "
            "past week. You don't have to manage it alone, and talking to someone can really help: "
            "{place}."
        ),
        "self_harm": (
            "Thank you for trusting me with this. You said that thoughts of harming yourself have "
            "come to you. You don't have to carry this alone: please call Tele-MANAS on 14416 now. "
            "It is free, open all the time, and they can help right away."
        ),
        "public": "your nearest Ayushman Arogya Mandir, or Tele-MANAS on 14416 (free, open all the time)",
        "private": (
            "a VivaMama counsellor (tap the button below to request a call), or Tele-MANAS on "
            "14416 (free, open all the time)"
        ),
        "unknown": (
            "a VivaMama counsellor (tap the button below to request a call), your nearest Ayushman "
            "Arogya Mandir, or Tele-MANAS on 14416 (free, open all the time)"
        ),
    },
    "hi": {
        "q": "**सवाल {n} / {total}**",
        "reply": "जवाब में नंबर (1-4) लिखें, या 'बस' लिखें।",
        "again": "माफ़ कीजिए, मैं समझ नहीं पाई। कृपया 1 से 4 में से कोई नंबर लिखें, या 'बस' लिखें।",
        "declined": "बिल्कुल ठीक है। जब भी आप बात करना चाहें, मैं यहाँ हूँ।",
        "stopped": "ठीक है, हम यहीं रुक जाते हैं। जब भी आप बात करना चाहें, मैं यहाँ हूँ।",
        "epds_offer": (
            "जवाब देने के लिए धन्यवाद। लगता है पिछले दो हफ़्ते आपके लिए मुश्किल रहे हैं। क्या आप "
            "पिछले 7 दिनों के बारे में 10 और छोटे सवालों के जवाब देना चाहेंगी? इसमें लगभग 3 मिनट "
            "लगेंगे। (हाँ / नहीं)"
        ),
        "source": "_(एडिनबर्ग पोस्टनेटल डिप्रेशन स्केल, Cox, Holden & Sagovsky, 1987)_",
        "steps": (
            "कुछ बातें जो मदद कर सकती हैं: जब हो सके आराम करें, घर के काम में परिवार की मदद लें, "
            "किसी भरोसेमंद इंसान से अपने मन की बात करें, और कुछ मिनट धीरे-धीरे साँस लें (4 गिनने तक "
            "साँस अंदर, 6 गिनने तक बाहर)।"
        ),
        "support": "जवाब देने के लिए धन्यवाद। आपके जवाबों से लगता है कि आप संभाल रही हैं, भले ही कुछ दिन मुश्किल हों।",
        "anytime": "अगर कुछ बदले, तो आप कभी भी मुझसे बात कर सकती हैं।",
        "watch": (
            "जवाब देने के लिए धन्यवाद। आपके जवाबों से लगता है कि पिछला हफ़्ता थोड़ा मुश्किल रहा है। "
            "अपने मन और नींद का ध्यान रखें, और 2 हफ़्ते बाद मैं ये सवाल फिर से पूछ सकती हूँ।"
        ),
        "watch_phq": (
            "ठीक है। आपके जवाबों से लगता है कि पिछले दो हफ़्ते मुश्किल रहे हैं। अपने मन और नींद का "
            "ध्यान रखें, और 2 हफ़्ते बाद मैं फिर से आपका हाल पूछूँगी।"
        ),
        "sooner": "अगर आप पहले किसी से बात करना चाहें: {place}।",
        "refer": (
            "इतनी ईमानदारी से जवाब देने के लिए धन्यवाद। आपके जवाबों से लगता है कि पिछला हफ़्ता आपके "
            "लिए सच में बहुत मुश्किल रहा है, और आपको इसमें साथ मिलना चाहिए। कृपया आज ही किसी से बात "
            "करें: {place}।"
        ),
        "worry_too": "आप काफ़ी चिंता भी महसूस कर रही हैं, और वे इसमें भी मदद कर सकते हैं।",
        "worry": (
            "जवाब देने के लिए धन्यवाद। आपके जवाबों से लगता है कि पिछले हफ़्ते आप काफ़ी चिंता में रही "
            "हैं। आपको इसे अकेले नहीं संभालना है, किसी से बात करने से सच में मदद मिल सकती है: {place}।"
        ),
        "self_harm": (
            "मुझ पर भरोसा करके बताने के लिए धन्यवाद। आपने बताया कि आपके मन में खुद को नुकसान "
            "पहुँचाने के विचार आए हैं। आपको यह अकेले नहीं सहना है: कृपया अभी टेली-मानस को 14416 पर "
            "फ़ोन करें। यह मुफ़्त है, हर समय खुला है, और वे तुरंत मदद कर सकते हैं।"
        ),
        "public": "अपना नज़दीकी आयुष्मान आरोग्य मंदिर, या टेली-मानस 14416 (मुफ़्त, हर समय खुला)",
        "private": "VivaMama काउंसलर (कॉल के लिए नीचे का बटन दबाएँ), या टेली-मानस 14416 (मुफ़्त, हर समय खुला)",
        "unknown": (
            "VivaMama काउंसलर (कॉल के लिए नीचे का बटन दबाएँ), अपना नज़दीकी आयुष्मान आरोग्य मंदिर, या "
            "टेली-मानस 14416 (मुफ़्त, हर समय खुला)"
        ),
    },
}


def _place(t: Dict[str, str], care: Optional[str]) -> str:
    if care == "public":
        return t["public"]
    if care == "private":
        return t["private"]
    return t["unknown"]


def question_text(inst: Instrument, i: int, lang: str, with_intro: bool) -> str:
    t = _T[lang]
    item = inst.items[i]
    head = t["q"].format(n=i + 1, total=len(inst.items))
    parts = []
    if with_intro:
        parts.append(inst.intro + (" " + t["source"] if inst.name == "EPDS" else ""))
    parts.append(f"{head}\n{item.text}")
    parts.append("\n".join(f"{n}. {label}" for n, (label, _) in enumerate(item.options, 1)))
    parts.append(t["reply"])
    return "\n\n".join(parts)


# ---------------------------------------------------------------- one turn


@dataclass
class ScreeningTurn:
    # None: this message is not part of the check; answer it normally.
    answer: Optional[str]
    # The state to keep (None clears it).
    state: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]] = None
    banner_flags: Tuple[str, ...] = ()
    suggest_counsellor: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


def _done_state() -> Dict[str, Any]:
    # Kept for the session so she is not offered again after declining or finishing.
    return {"step": "done"}


def _result(tool: str, score: int, outcome: str, st: Dict[str, Any], **kw: Any) -> Dict[str, Any]:
    return {
        "tool": tool,
        "score": score,
        "outcome": outcome,
        "stage": st.get("stage"),
        "language": st.get("lang"),
        "version": version(st.get("lang") or "en"),
        "completed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **kw,
    }


def _finish_phq2(score: int, st: Dict[str, Any]) -> ScreeningTurn:
    lang = st["lang"]
    t = _T[lang]
    if score >= CUTOFFS[lang]["phq2_positive"]:
        return ScreeningTurn(t["epds_offer"], {**st, "step": "epds_offer", "phq2": score})
    answer = f"{t['support']}\n\n{t['steps']}\n\n{t['anytime']}"
    return ScreeningTurn(answer, _done_state(), _result("PHQ-2", score, "support", st))


def _finish_epds(answers: list, st: Dict[str, Any]) -> ScreeningTurn:
    lang = st["lang"]
    t = _T[lang]
    cut = CUTOFFS[lang]
    total = sum(answers)
    anxiety = sum(answers[i] for i in EPDS_ANXIETY_ITEMS)
    self_harm = answers[EPDS_SELF_HARM_ITEM] > 0
    care = st.get("care")
    place = _place(t, care)
    counsellor = care != "public"
    kw = {"anxiety_score": anxiety, "self_harm": self_harm, "phq2_score": st.get("phq2")}
    if self_harm:
        # A1: Tele-MANAS only; the crisis banner carries the numbers. No counsellor button.
        return ScreeningTurn(
            t["self_harm"], _done_state(), _result("EPDS", total, "self_harm", st, **kw),
            banner_flags=("thoughts of self-harm",),
        )
    if total >= cut["epds_refer"]:
        answer = t["refer"].format(place=place)
        if anxiety >= cut["epds_anxiety"]:
            answer += " " + t["worry_too"]
        return ScreeningTurn(answer, _done_state(), _result("EPDS", total, "refer", st, **kw),
                             suggest_counsellor=counsellor)
    if anxiety >= cut["epds_anxiety"]:
        return ScreeningTurn(t["worry"].format(place=place), _done_state(),
                             _result("EPDS", total, "refer_anxiety", st, **kw), suggest_counsellor=counsellor)
    if total >= cut["epds_watch"]:
        answer = f"{t['watch']}\n\n{t['steps']}\n\n{t['sooner'].format(place=place)}"
        return ScreeningTurn(answer, _done_state(), _result("EPDS", total, "watch", st, **kw),
                             suggest_counsellor=counsellor)
    answer = f"{t['support']}\n\n{t['steps']}\n\n{t['anytime']}"
    return ScreeningTurn(answer, _done_state(), _result("EPDS", total, "support", st, **kw))


def handle(reply: str, state: Optional[Dict[str, Any]]) -> Optional[ScreeningTurn]:
    """
    One message while a check is open. None when no check is open (or it is finished),
    so the normal pipeline answers. A turn with `answer=None` closes the check and lets
    the normal pipeline answer her message.
    """
    if not state or state.get("step") in (None, "done"):
        return None
    from app.chains.emotional import is_crisis
    from app.chains.followup import is_affirmative, is_negative

    st = dict(state)
    lang = st.get("lang") or "en"
    t = _T[lang]
    step = st["step"]

    # Thoughts of self-harm in her own words always go to the crisis path (A1).
    if is_crisis(reply):
        return ScreeningTurn(None, _done_state())

    if step in ("consent", "epds_offer"):
        if is_affirmative(reply):
            inst = PHQ2[lang] if step == "consent" else EPDS[lang]
            nxt = {**st, "step": "phq2" if step == "consent" else "epds", "i": 0, "answers": [], "retry": 0}
            return ScreeningTurn(question_text(inst, 0, lang, with_intro=True), nxt)
        if step == "epds_offer" and (is_negative(reply) or _STOP.search(reply)):
            phq2 = int(st.get("phq2") or 0)
            care = st.get("care")
            answer = f"{t['watch_phq']}\n\n{t['steps']}\n\n{t['sooner'].format(place=_place(t, care))}"
            return ScreeningTurn(answer, _done_state(), _result("PHQ-2", phq2, "watch", st),
                                 suggest_counsellor=care != "public")
        if is_negative(reply) or _STOP.search(reply):
            return ScreeningTurn(t["declined"], _done_state())
        # She moved on to something else: answer that, and do not ask again.
        if step == "epds_offer":
            phq2 = int(st.get("phq2") or 0)
            return ScreeningTurn(None, _done_state(), _result("PHQ-2", phq2, "watch", st))
        return ScreeningTurn(None, _done_state())

    inst = PHQ2[lang] if step == "phq2" else EPDS[lang]
    i = int(st.get("i", 0))
    # Her answer first: a Hindi option ("बस कभी-कभार") can start with a stop word.
    choice = parse_choice(reply, inst.items[i].options)
    if choice is None and _STOP.search(reply):
        return ScreeningTurn(t["stopped"], _done_state())
    if choice is None:
        if int(st.get("retry", 0)) >= 1:
            # Twice not an answer: she is asking something else. Close the check.
            return ScreeningTurn(None, _done_state())
        return ScreeningTurn(t["again"] + "\n\n" + question_text(inst, i, lang, with_intro=False),
                             {**st, "retry": 1})
    answers = list(st.get("answers", [])) + [inst.items[i].options[choice][1]]
    if i + 1 < len(inst.items):
        nxt = {**st, "i": i + 1, "answers": answers, "retry": 0}
        return ScreeningTurn(question_text(inst, i + 1, lang, with_intro=False), nxt)
    if step == "phq2":
        return _finish_phq2(sum(answers), st)
    return _finish_epds(answers, st)
