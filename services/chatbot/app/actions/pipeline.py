"""
The logging step that runs before the answer pipeline.

It decides one of three things for a message (a reminder she asks for counts
as a log here: it is proposed and confirmed the same way):
- nothing to log: the normal pipeline answers it, untouched;
- a log and nothing else: a short templated reply plus proposals, no RAG or
  answer generation (`handled_fully`);
- a log and a question ("bp 150/100, is that high?"): proposals ride along with
  the normal answer.

When one value is missing ("sugar is 110" without fasting/after a meal) Viva asks
once and keeps her message in session memory; the next message is read together
with it. If the gap is still not filled she is not asked again.
"""

from __future__ import annotations

import asyncio
import re
import logging
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional

from app.actions import replies
from app.language import template_language
from app.actions.extractor import extract_logs
from app.actions.fallback import fallback_extract
from app.actions.prefilter import may_contain_log
from app.actions.schemas import BABY_KINDS, to_proposals
from app.attachments import test_readings as tr
from app.attachments.critical_values import glucose_level
from app.escalation.clinical_rules import (
    FIRST_PERSON,
    care_from_profile_text,
    children_from_profile_text,
    message_about_child,
    stage_from_profile_text,
)
from app.escalation.policy import format_escalation_banner
from app.guardrails.input_guard import check_prompt_injection
from app.memory.redis_memory import RedisSessionMemory

logger = logging.getLogger(__name__)

# BP, Hb and urine protein follow the clinical team's "Test Readings" sheet, as on a
# report she uploads (app.attachments.test_readings, tracker 10.2). Home BP readings
# follow Dr Harsha's protocol: one reading of 140/90 or above -> rest 10-15 minutes and
# take 2 readings; their average decides. Sugar (home fasting / after-meal readings) and
# fever are not in the sheet and keep the earlier rules.
FEVER_F = 100.4


@dataclass
class LogActionOutcome:
    proposals: List[Dict[str, Any]] = field(default_factory=list)
    # The reply to send when `handled_fully`; otherwise None.
    reply: Optional[str] = None
    handled_fully: bool = False
    # Escalation banner for a dangerous value, "" when none.
    banner: str = ""
    # Fixed next-step lines (Test Readings), "" when none. Added under the reply or the answer.
    advice: str = ""


@dataclass
class LogAssessment:
    level: str = "NONE"  # NONE | MEDIUM | HIGH
    matches: List[str] = field(default_factory=list)
    advice: List[str] = field(default_factory=list)  # action keys, in order
    ask_bp_recheck: bool = False  # one high home reading: ask her to rest and recheck
    bp_recheck_done: bool = False  # the recheck she was asked for has come in


_ORDER = {"NONE": 0, "MEDIUM": 1, "HIGH": 2}


def assess_logs(
    proposals: List[Dict[str, Any]],
    who: Optional[tr.Who] = None,
    text: str = "",
    bp_recheck_pending: bool = False,
) -> LogAssessment:
    """Test Readings on the values she typed: banner level, labels and next steps."""
    who = who or tr.Who()
    out = LogAssessment()

    def raise_to(level: str, label: str) -> None:
        if level == "NONE":
            return
        if _ORDER[level] > _ORDER[out.level]:
            out.level = level
        out.matches.append(label)

    def advise(key: Optional[str]) -> None:
        if key and key not in out.advice:
            out.advice.append(key)

    readings = [
        (p["fields"]["systolic"], p["fields"]["diastolic"])
        for p in proposals
        if p.get("logType") == "bp" and {"systolic", "diastolic"} <= set(p.get("fields", {}))
    ]
    bp_high = any(tr.bp_class(s, d) != "ok" for s, d in readings)
    if readings:
        danger = [(s, d) for s, d in readings if tr.bp_class(s, d) == "danger"]
        symptoms = tr.bp_symptoms(text) if bp_high else []
        high = [(s, d) for s, d in readings if tr.bp_class(s, d) != "ok"]
        if danger:
            for s, d in danger:
                raise_to("HIGH", f"blood pressure {s}/{d}")
        elif symptoms:
            s, d = high[0]
            raise_to("HIGH", f"blood pressure {s}/{d} with {', '.join(symptoms)}")
        elif len(readings) >= 2:
            # The average of her 2 repeat readings decides.
            last = readings[-2:]
            avg_s = round(sum(s for s, _ in last) / 2)
            avg_d = round(sum(d for _, d in last) / 2)
            out.bp_recheck_done = bp_recheck_pending
            if tr.bp_class(avg_s, avg_d) != "ok":
                raise_to("MEDIUM", f"average blood pressure {avg_s}/{avg_d}")
                advise("bp_again")
            else:
                advise("bp_ok_after_recheck" if bp_recheck_pending else "bp_ok")
        elif bp_high:
            if bp_recheck_pending:
                s, d = readings[0]
                out.bp_recheck_done = True
                raise_to("MEDIUM", f"blood pressure {s}/{d} again after resting")
                advise("bp_again")
            else:
                out.ask_bp_recheck = True
                advise("bp_recheck")
        elif bp_recheck_pending:
            out.bp_recheck_done = True
            advise("bp_ok_after_recheck")

    for proposal in proposals:
        fields = proposal.get("fields", {})
        log_type = proposal.get("logType")
        if log_type == "hb" and "value" in fields:
            r = tr.hb(fields["value"], tr.Who("mother", who.stage, who.week))
            if r.level in tr.BANNER_LEVEL:
                raise_to(tr.BANNER_LEVEL[r.level], f"haemoglobin {fields['value']} g/dL")
            advise(r.action)
        elif log_type == "sugar" and "value" in fields:
            raise_to(glucose_level(fields["value"]), f"blood sugar {fields['value']} mg/dL")
        elif log_type == "temperature" and fields.get("valueF", 0) >= FEVER_F:
            raise_to("MEDIUM", f"fever {fields['valueF']}°F")
    # Protein in urine is graded against BP, as on a report: read it after BP.
    for proposal in proposals:
        fields = proposal.get("fields", {})
        if proposal.get("logType") == "urine_protein" and "value" in fields:
            r = tr.urine_albumin(int(fields["value"]), bp_high)
            if r.level in tr.BANNER_LEVEL:
                raise_to(tr.BANNER_LEVEL[r.level], f"urine protein {fields['value']}+")
            advise(r.action)
    return out


def _banner(a: LogAssessment, lang: str = "en", care=None) -> str:
    if a.level == "NONE":
        return ""
    return format_escalation_banner(a.level, a.matches, lang=lang, care=care)


def _advice(a: LogAssessment, lang: str) -> str:
    if a.level == "HIGH":
        return ""  # the banner is the next step
    return "\n\n".join(tr.action_text(k, lang) for k in a.advice)


def danger_banner(proposals: List[Dict[str, Any]], who: Optional[tr.Who] = None) -> str:
    """A red-flag banner for dangerous values she reported, or ""."""
    return _banner(assess_logs(proposals, who))


_HERS_EVEN_ABOUT_BABY = frozenset({"kicks", "fetal_heart_rate", "pumping"})
# Kept when the message is about her child: her own logs that involve the baby, and the
# baby's own logs (BUG-016).
_KEPT_ABOUT_BABY = _HERS_EVEN_ABOUT_BABY | BABY_KINDS


# Her own: "my bp", "mera sugar". Without a baby word such a message is not read as her child's.
_HER_OWN = re.compile(r"\bmy\b|\bmera\b|\bmeri\b|\bmere\b|मेरा|मेरी|मेरे", re.IGNORECASE)


def _may_be_about_child(text: str) -> bool:
    """Cheap check before her profile is read: a baby word, or no "I" / "my" (a name)."""
    text = text or ""
    if message_about_child(text, [], None):
        return True
    return not FIRST_PERSON.search(text) and not _HER_OWN.search(text)


def _about_her_child(text: str, profile_text: str) -> bool:
    """The message is about her child (named, "baby", "beta") and not also about herself."""
    stage, _week = stage_from_profile_text(profile_text)
    children = children_from_profile_text(profile_text)
    return message_about_child(text, children, stage) and not FIRST_PERSON.search(text or "")


def _match_child(said: Optional[str], names: List[str]) -> Optional[str]:
    """Her child whose name she gave, ignoring case and a trailing "ji"/"baby"."""
    if not said:
        return None
    said = re.sub(r"\b(ji|baby|beti|beta)\b", "", said, flags=re.I).strip().lower()
    for name in names:
        if said and (said == name.lower() or said in name.lower().split()):
            return name
    return None


def _named_child(text: str, names: List[str]) -> Optional[str]:
    """The one child named in the message, if exactly one is."""
    found = [n for n in names if re.search(rf"\b{re.escape(n)}\b", text or "", re.I)]
    return found[0] if len(found) == 1 else None


async def run_log_actions(
    user_text: str,
    session_id: str,
    memory: RedisSessionMemory,
    request_id: str,
    profile_loader: Optional[Callable[[], Awaitable[str]]] = None,
) -> LogActionOutcome:
    """
    Read `user_text` for loggable values and decide how to reply. `profile_loader` gives
    her formatted profile, read only when a value's cut-off depends on her stage (Hb).
    """
    loop = asyncio.get_event_loop()
    pending = await loop.run_in_executor(None, memory.get_pending_log, session_id)

    if not pending and not may_contain_log(user_text):
        return LogActionOutcome()

    # The normal pipeline refuses injection attempts; never extract from one.
    is_injection, _ = check_prompt_injection(user_text)
    if is_injection:
        return LogActionOutcome()

    profile_text: Optional[str] = None

    async def load_profile() -> str:
        nonlocal profile_text
        if profile_text is None:
            try:
                profile_text = (await profile_loader()) if profile_loader else ""
            except Exception:  # noqa: BLE001 - only sharpens the check and the banner
                profile_text = ""
        return profile_text

    # A reply to "fasting or after a meal?" is read together with the message
    # that prompted the question.
    text = f"{pending}\n{user_text}" if pending else user_text
    result = await extract_logs(text, request_id)
    if result is None:
        # Tracker 6.4: the model failed (429, timeout). BP and Hb still get the fixed step.
        result = fallback_extract(text)
        if result is not None:
            logger.warning(f"[{request_id}] Log extraction fell back to fixed patterns")

    async def clear_pending() -> None:
        if pending:
            await loop.run_in_executor(None, memory.clear_pending_log, session_id)

    if result is None:
        await clear_pending()
        return LogActionOutcome()

    # BUG-019 (UAT S-07): "Riya has a fever of 100.5" is her child's reading, not hers.
    # Offered as her temperature, it also put her own "today" banner on a newborn's
    # fever. Her child's logs are not kept from chat, so her child's readings are left
    # to the normal answer (child rules: a newborn's fever is "now"). Kicks, the baby's
    # heartbeat in pregnancy and pumping stay: they are her own logs.
    if (
        any(log.kind not in _KEPT_ABOUT_BABY for log in result.logs)
        and _may_be_about_child(user_text)
        and _about_her_child(user_text, await load_profile())
    ):
        result = result.model_copy(
            update={"logs": [log for log in result.logs if log.kind in _KEPT_ABOUT_BABY]}
        )
        if not result.logs and not result.reminders:
            await clear_pending()
            return LogActionOutcome()

    proposals = to_proposals(result)

    # BUG-016: a baby log is saved to one of her children. One child: that one. Several:
    # the one she named, else ask once which. None (still pregnant): nothing to save it to.
    if any(p["logType"] in BABY_KINDS for p in proposals.logs) or any(
        m[0] in BABY_KINDS for m in proposals.missing
    ):
        names = [n for n, _d in children_from_profile_text(await load_profile()) if n]
        if not names:
            proposals.logs = [p for p in proposals.logs if p["logType"] not in BABY_KINDS]
            proposals.missing = [m for m in proposals.missing if m[0] not in BABY_KINDS]
            if not proposals.logs and not proposals.missing and not proposals.out_of_range:
                await clear_pending()
                if result.has_question:
                    return LogActionOutcome()
                return LogActionOutcome(reply=replies.no_child_reply(user_text), handled_fully=True)
        else:
            named = _named_child(text, names)
            for p in proposals.logs:
                if p["logType"] not in BABY_KINDS:
                    continue
                match = _match_child(p.get("childName"), names) or named
                if match is None and len(names) == 1:
                    match = names[0]
                if match is None:
                    proposals.missing.insert(0, ("baby", "child"))
                    break
                p["childName"] = match
            if ("baby", "child") in proposals.missing:
                proposals.logs = [p for p in proposals.logs if p["logType"] not in BABY_KINDS]
    # Reminders are about the future; "yesterday" only ever closes logs.
    log_items = [p for p in proposals.logs if p["logType"] != "reminder"]
    log_missing = [m for m in proposals.missing if m[0] != "reminder"]
    reminders_only = bool(proposals.logs) and not log_items

    if result.past_day and (log_items or log_missing):
        await clear_pending()
        if result.has_question:
            return LogActionOutcome()
        return LogActionOutcome(reply=replies.past_day_reply(user_text), handled_fully=True)

    lang = template_language(user_text)  # BUG-009: Hinglish gets the Hindi text
    who = tr.Who()

    if profile_loader and any(p["logType"] == "hb" for p in proposals.logs):
        # Stage unknown: the stricter cut-offs apply.
        who = tr.who_from_profile(await load_profile())
    has_bp = any(p["logType"] == "bp" for p in proposals.logs)
    recheck_pending = bool(
        has_bp and await loop.run_in_executor(None, memory.get_bp_recheck, session_id)
    )
    assessment = assess_logs(proposals.logs, who, text, recheck_pending)
    if assessment.ask_bp_recheck:
        await loop.run_in_executor(None, memory.set_bp_recheck, session_id, True)
    elif assessment.bp_recheck_done or (has_bp and assessment.level == "HIGH"):
        await loop.run_in_executor(None, memory.set_bp_recheck, session_id, False)
    care = None
    if assessment.level != "NONE" and profile_loader:
        # A11 (tracker 9.9b): "today" / "now" to her facility or her own doctor.
        care = care_from_profile_text(await load_profile())
    banner = _banner(assessment, lang, care)
    advice = _advice(assessment, lang)

    if proposals.missing:
        if pending:
            # Asked once already and still not filled: let it go and answer normally.
            await clear_pending()
            return LogActionOutcome(proposals=proposals.logs, banner=banner, advice=advice)
        kind, missing_field = proposals.missing[0]
        await loop.run_in_executor(None, memory.set_pending_log, session_id, user_text)
        if (kind, missing_field) == ("baby", "child"):
            names = [n for n, _d in children_from_profile_text(await load_profile()) if n]
            question = replies.which_child_reply(user_text, names)
        else:
            question = replies.ask_reply(user_text, kind, missing_field)
        reply = (
            f"{replies.propose_reply(user_text, reminders_only)}\n\n{question}"
            if proposals.logs
            else question
        )
        if advice:
            reply = f"{reply}\n\n{advice}"
        return LogActionOutcome(
            proposals=proposals.logs, reply=reply, handled_fully=True, banner=banner
        )

    await clear_pending()

    if proposals.out_of_range and not proposals.logs:
        if result.has_question:
            return LogActionOutcome()
        return LogActionOutcome(
            reply=replies.recheck_reply(user_text, proposals.out_of_range[0]), handled_fully=True
        )

    if not proposals.logs:
        return LogActionOutcome()

    if result.has_question:
        return LogActionOutcome(proposals=proposals.logs, banner=banner, advice=advice)

    reply = replies.propose_reply(user_text, reminders_only)
    return LogActionOutcome(
        proposals=proposals.logs,
        reply=f"{advice}\n\n{reply}" if advice else reply,
        handled_fully=True,
        banner=banner,
    )
