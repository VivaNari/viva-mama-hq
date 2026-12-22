"""
What the extraction model returns, and the proposals built from it.

Reminders she asks for ride the same path: they become proposals with
`logType: "reminder"`, checked against the backend's reminder rules
(`reminderFieldsSchema` in the same validator file) and created on her Yes.

The model fills a deliberately flat schema (one optional slot per value) because
flat schemas are what small structured-output calls get right. `to_proposals`
then turns that into the backend's `{logType, fields}` shape and applies the same
ranges the backend validator uses (services/backend/src/api/v1/validators/
mother-log/mother-log.validator.ts). The backend re-validates everything; these
checks only decide whether to propose or to ask her to re-check a number.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Literal, Optional, Tuple
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

LogKind = Literal[
    "bp",
    "sugar",
    "weight",
    "hb",
    "temperature",
    "urine_protein",
    "fetal_heart_rate",
    "water",
    "kicks",
    "medicine",
    "pumping",
    "meal",
    # Her baby's logs (BUG-016), saved to the baby's own log screens.
    "diaper",
    "baby_feed",
    "vaccine",
    "baby_growth",
]

# The kinds that are always about her baby, never about her.
BABY_KINDS = frozenset({"diaper", "baby_feed", "vaccine", "baby_growth"})


class ExtractedLog(BaseModel):
    """One thing she reported. Only the slots for its `kind` are filled."""

    kind: LogKind
    systolic: Optional[int] = Field(None, description="bp: upper number")
    diastolic: Optional[int] = Field(None, description="bp: lower number")
    value: Optional[float] = Field(
        None, description="sugar in mg/dL, hb in g/dL, urine_protein as 0-4 (plus signs)"
    )
    timing: Optional[Literal["fasting", "post_meal"]] = Field(
        None, description="sugar only: fasting, or after a meal"
    )
    weight_kg: Optional[float] = Field(None, description="weight in kg")
    temperature: Optional[float] = Field(None, description="body temperature as she said it")
    temperature_unit: Optional[Literal["F", "C"]] = None
    bpm: Optional[int] = Field(None, description="fetal_heart_rate: baby's heartbeat per minute")
    count: Optional[int] = Field(None, description="water: glasses; kicks: movements felt")
    mode: Optional[Literal["add", "set"]] = Field(
        None,
        description="water/kicks: 'add' when she reports more since last time "
        "('drank 2 glasses'), 'set' when she reports the day's total ('6 glasses today')",
    )
    medicine: Optional[str] = Field(None, description="medicine: the name as she said it")
    side: Optional[Literal["left", "right", "both"]] = Field(None, description="pumping")
    minutes: Optional[int] = Field(None, description="pumping duration")
    ml: Optional[int] = Field(None, description="pumping quantity in ml")
    meal_time: Optional[Literal["breakfast", "lunch", "evening_snack", "dinner"]] = None
    foods: List[str] = Field(default_factory=list, description="meal: foods as she said them")
    # ── Baby logs ──
    child_name: Optional[str] = Field(
        None, description="baby logs: the baby's name if she says it ('Riya ne potty ki' -> Riya)"
    )
    diaper_kind: Optional[Literal["wet", "dirty", "both"]] = Field(
        None, description="diaper: wet = pee/susu, dirty = potty/poop/latrine, both"
    )
    diaper_count: Optional[int] = Field(None, description="diaper: how many times, default 1")
    milk_source: Optional[Literal["breastmilk", "formula"]] = Field(
        None, description="baby_feed: breastmilk (breastfeeding, expressed milk) or formula"
    )
    delivery_method: Optional[
        Literal["direct", "paladai", "katori", "cup", "spoon", "bottle"]
    ] = Field(
        None,
        description="baby_feed: direct = at the breast; or paladai/katori/cup/spoon/bottle",
    )
    vaccine_names: List[str] = Field(
        default_factory=list, description="vaccine: each vaccine she names, as she said it"
    )
    vaccine_dose: Optional[int] = Field(
        None, description="vaccine: dose number if she says it ('penta 2' -> 2)"
    )
    visit_weeks: Optional[int] = Field(
        None, description="vaccine: the visit by age in weeks ('6 week vaccines' -> 6)"
    )
    visit_months: Optional[int] = Field(
        None, description="vaccine: the visit by age in months ('9 mahine ke teeke' -> 9)"
    )
    visit_birth: bool = Field(False, description="vaccine: the vaccines given at birth")
    length_cm: Optional[float] = Field(None, description="baby_growth: length/height in cm")
    head_cm: Optional[float] = Field(None, description="baby_growth: head circumference in cm")


class ExtractedReminder(BaseModel):
    """A reminder she asked Viva to set."""

    category: Literal["medicine", "meals", "exercise", "tests", "other"] = Field(
        description="medicine: tablets/supplements; meals: eating; exercise: walk/yoga; "
        "tests: checking BP/sugar or other readings; other: anything else"
    )
    detail: Optional[str] = Field(
        None, description="other only: what to remind her about, in her words, short"
    )
    time: Optional[str] = Field(
        None, description="clock time as 24-hour HH:MM if she gave one ('9:30 pm' -> '21:30')"
    )
    part_of_day: Optional[Literal["morning", "afternoon", "evening", "night"]] = Field(
        None, description="only when she gives a part of the day but no clock time"
    )
    frequency: Literal["daily", "alternateDays", "weekly", "custom", "once"] = Field(
        "daily",
        description="once for a single day; custom with weekdays for named weekdays "
        "('every Monday and Thursday')",
    )
    weekdays: List[int] = Field(
        default_factory=list, description="custom: 0=Sunday, 1=Monday ... 6=Saturday"
    )
    date: Optional[str] = Field(None, description="once: the day as YYYY-MM-DD, if she named one")
    end_weeks: Optional[int] = Field(None, description="'for 4 weeks' -> 4; omit if ongoing")


class ExtractionResult(BaseModel):
    """Everything loggable in one message, and any reminders she asked for."""

    logs: List[ExtractedLog] = Field(default_factory=list)
    reminders: List[ExtractedReminder] = Field(default_factory=list)
    past_day: bool = Field(
        False, description="true if she is reporting an earlier day (yesterday, last week)"
    )
    has_question: bool = Field(
        False, description="true if the message also asks Viva something to answer"
    )


# ── Normalisation ─────────────────────────────────────────────────────────────

_MEDICINE_PRESETS = [
    ("iron_folic_acid", re.compile(r"iron|ifa|folic|आयरन|लौह", re.I)),
    ("calcium", re.compile(r"calcium|कैल्शियम", re.I)),
    ("vitamin_d", re.compile(r"vitamin\s*d|vit\s*d|विटामिन\s*डी", re.I)),
    ("insulin", re.compile(r"insulin|इंसुलिन", re.I)),
]

_FOODS = {
    "dal": ["dal", "daal", "dhal", "lentil", "दाल"],
    "rice": ["rice", "chawal", "chaawal", "चावल"],
    "vegetables": ["vegetable", "veg", "sabzi", "sabji", "subzi", "सब्ज़ी", "सब्जी"],
    "roti": ["roti", "chapati", "chapatti", "phulka", "paratha", "रोटी"],
    "curd": ["curd", "dahi", "yogurt", "yoghurt", "raita", "दही"],
    "fruit": ["fruit", "fal", "banana", "apple", "फल"],
    "egg": ["egg", "anda", "अंडा"],
    "paneer": ["paneer", "पनीर"],
    "khichdi": ["khichdi", "khichri", "खिचड़ी"],
    "poha": ["poha", "पोहा"],
    "nuts": ["nut", "nuts", "badam", "almond", "seeds", "dry fruit", "मेवा", "बादाम"],
}

# The quick-pick times behind Morning / Afternoon / Evening / Night (backend
# REMINDER_QUICK_TIMES), used when she gives a part of the day but no clock time.
QUICK_TIMES = {"morning": "08:00", "afternoon": "13:00", "evening": "18:00", "night": "21:00"}

_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
IST = ZoneInfo("Asia/Kolkata")

# Backend ranges (mother-log.validator.ts).
_RANGES = {
    "systolic": (60, 250),
    "diastolic": (40, 150),
    "sugar": (20, 500),
    "weight": (30, 200),
    "hb": (2, 20),
    "temperature_f": (90, 110),
    "urine_protein": (0, 4),
    "bpm": (60, 220),
    "glasses": (0, 30),
    "kicks": (0, 200),
    "minutes": (1, 120),
    "ml": (0, 500),
    # Baby logs: the backend's child-log validators.
    "diaper_count": (1, 10),
    "feed_minutes": (1, 180),
    "feed_ml": (1, 500),
    "baby_weight": (0.5, 30),
    "baby_length": (30, 130),
    "baby_head": (20, 65),
}

# Her words for a vaccine to the schedule's family; the backend picks the dose.
# MMR is checked before MR so "MMR" is not read as measles-rubella.
_VACCINE_FAMILIES = [
    ("bcg", re.compile(r"\bbcg\b|बीसीजी", re.I)),
    ("opv", re.compile(r"\bopv\b|polio|पोलियो", re.I)),
    ("hepatitis_b", re.compile(r"hep(?:atitis)?\s*-?\s*b\b|हेपेटाइटिस\s*बी", re.I)),
    ("hepatitis_a", re.compile(r"hep(?:atitis)?\s*-?\s*a\b|हेपेटाइटिस\s*ए", re.I)),
    ("pentavalent", re.compile(r"penta|पेंटा", re.I)),
    ("rotavirus", re.compile(r"rota|रोटा", re.I)),
    ("pcv", re.compile(r"\bpcv\b|pneumo|न्यूमो", re.I)),
    ("ipv", re.compile(r"\bf?ipv\b", re.I)),
    ("mmr", re.compile(r"\bmmr\b", re.I)),
    ("mr", re.compile(r"\bmr\b|measles|khasra|खसरा", re.I)),
    ("je", re.compile(r"\bje\b|japanese|encephalitis", re.I)),
    ("vitamin_a", re.compile(r"vit(?:amin)?\s*a\b|विटामिन\s*ए", re.I)),
    ("dpt", re.compile(r"\bdpt\b|\bdtwp\b|\bdtap\b", re.I)),
    ("hib", re.compile(r"\bhib\b", re.I)),
    ("influenza", re.compile(r"\bflu\b|influenza", re.I)),
    ("varicella", re.compile(r"varicella|chicken\s*pox|chickenpox", re.I)),
]


def vaccine_families(names: List[str]) -> List[str]:
    """Her vaccine names to schedule families ("polio drops" -> "opv"); unknown ones dropped."""
    out: List[str] = []
    for name in names:
        for family, pattern in _VACCINE_FAMILIES:
            if pattern.search(name):
                if family not in out:
                    out.append(family)
                break
    return out


def _in_range(value: Optional[float], key: str) -> bool:
    if value is None:
        return False
    low, high = _RANGES[key]
    return low <= value <= high


def medicine_ref(name: str) -> Dict[str, str]:
    """A preset key when the name is a known one, else the name as she said it."""
    for preset, pattern in _MEDICINE_PRESETS:
        if pattern.search(name):
            return {"presetKey": preset}
    return {"name": name.strip()[:60]}


def map_foods(foods: List[str]) -> List[str]:
    """Her words for foods to the meal log's food keys; unknown foods are dropped."""
    keys: List[str] = []
    for food in foods:
        lowered = food.lower()
        for key, words in _FOODS.items():
            if key not in keys and any(word in lowered for word in words):
                keys.append(key)
    return keys


@dataclass
class Proposals:
    """The backend-shaped proposals, plus what is missing or looks wrong."""

    logs: List[Dict[str, Any]] = field(default_factory=list)
    # (kind, field) pairs she still has to tell us, e.g. ("sugar", "timing").
    missing: List[Tuple[str, str]] = field(default_factory=list)
    # Kinds whose number is outside the accepted range.
    out_of_range: List[str] = field(default_factory=list)


def reminder_proposal(
    reminder: ExtractedReminder, now: datetime
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    A backend reminder proposal, or the reason there is none: "time" when she has
    to say when, "past" when the day or time she named has already gone.
    """
    time = reminder.time if reminder.time and _HHMM.match(reminder.time) else None
    if time is None and reminder.part_of_day:
        time = QUICK_TIMES[reminder.part_of_day]
    if time is None:
        return None, "time"

    frequency = reminder.frequency
    weekdays = sorted({d for d in reminder.weekdays if 0 <= d <= 6})
    # "Every Monday": the backend's weekly repeats on the start day, so a named
    # weekday is a custom set of days.
    if frequency == "weekly" and weekdays:
        frequency = "custom"
    if frequency == "custom" and not weekdays:
        frequency = "weekly"

    fields: Dict[str, Any] = {"category": reminder.category, "time": time, "frequency": frequency}
    if reminder.category == "other":
        fields["detail"] = (reminder.detail or "Reminder").strip()[:80] or "Reminder"
    if frequency == "custom":
        fields["weekdays"] = weekdays

    if frequency == "once":
        today = now.strftime("%Y-%m-%d")
        now_hhmm = now.strftime("%H:%M")
        if reminder.date and _DATE.match(reminder.date):
            date = reminder.date
        else:
            # No day named: today if the time is still ahead, else tomorrow.
            date = today if time > now_hhmm else (now + timedelta(days=1)).strftime("%Y-%m-%d")
        if date < today or (date == today and time <= now_hhmm):
            return None, "past"
        fields["date"] = date
    elif reminder.end_weeks and 1 <= reminder.end_weeks <= 52:
        fields["endWeeks"] = reminder.end_weeks

    return {"logType": "reminder", "fields": fields}, None


def to_proposals(result: ExtractionResult, now: Optional[datetime] = None) -> Proposals:
    """Turn extracted logs and reminders into backend proposals, or note what is missing."""
    out = Proposals()
    now = now or datetime.now(IST)

    for reminder in result.reminders:
        proposal, problem = reminder_proposal(reminder, now)
        if proposal:
            out.logs.append(proposal)
        elif problem == "time":
            out.missing.append(("reminder", "time"))
        else:
            out.out_of_range.append("reminder")

    for log in result.logs:
        kind = log.kind

        if kind == "bp":
            if log.systolic is None or log.diastolic is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.systolic, "systolic") and _in_range(log.diastolic, "diastolic"):
                out.logs.append(
                    {
                        "logType": "bp",
                        "fields": {"systolic": log.systolic, "diastolic": log.diastolic},
                    }
                )
            else:
                out.out_of_range.append(kind)

        elif kind == "sugar":
            if log.value is None:
                out.missing.append((kind, "value"))
            elif not _in_range(log.value, "sugar"):
                out.out_of_range.append(kind)
            elif log.timing is None:
                out.missing.append((kind, "timing"))
            else:
                out.logs.append(
                    {
                        "logType": "sugar",
                        "fields": {"value": int(round(log.value)), "timing": log.timing},
                    }
                )

        elif kind == "weight":
            if log.weight_kg is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.weight_kg, "weight"):
                out.logs.append(
                    {"logType": "weight", "fields": {"weightKg": round(log.weight_kg, 1)}}
                )
            else:
                out.out_of_range.append(kind)

        elif kind == "hb":
            if log.value is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.value, "hb"):
                out.logs.append({"logType": "hb", "fields": {"value": round(log.value, 1)}})
            else:
                out.out_of_range.append(kind)

        elif kind == "temperature":
            if log.temperature is None:
                out.missing.append((kind, "value"))
                continue
            # A number under 50 can only be Celsius, whatever she called it.
            celsius = log.temperature_unit == "C" or log.temperature < 50
            value_f = log.temperature * 9 / 5 + 32 if celsius else log.temperature
            if _in_range(value_f, "temperature_f"):
                out.logs.append({"logType": "temperature", "fields": {"valueF": round(value_f, 1)}})
            else:
                out.out_of_range.append(kind)

        elif kind == "urine_protein":
            if log.value is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.value, "urine_protein"):
                out.logs.append(
                    {"logType": "urine_protein", "fields": {"value": int(round(log.value))}}
                )
            else:
                out.out_of_range.append(kind)

        elif kind == "fetal_heart_rate":
            if log.bpm is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.bpm, "bpm"):
                out.logs.append({"logType": "fetal_heart_rate", "fields": {"bpm": log.bpm}})
            else:
                out.out_of_range.append(kind)

        elif kind in ("water", "kicks"):
            key = "glasses" if kind == "water" else "count"
            if log.count is None:
                out.missing.append((kind, "value"))
            elif _in_range(log.count, "glasses" if kind == "water" else "kicks"):
                out.logs.append(
                    {"logType": kind, "fields": {key: log.count}, "mode": log.mode or "add"}
                )
            else:
                out.out_of_range.append(kind)

        elif kind == "medicine":
            if not log.medicine or not log.medicine.strip():
                out.missing.append((kind, "name"))
            else:
                out.logs.append(
                    {
                        "logType": "medicine_dose",
                        "fields": {},
                        "medicineRef": medicine_ref(log.medicine),
                    }
                )

        elif kind == "pumping":
            if log.minutes is None:
                out.missing.append((kind, "minutes"))
            elif not _in_range(log.minutes, "minutes") or (
                log.ml is not None and not _in_range(log.ml, "ml")
            ):
                out.out_of_range.append(kind)
            else:
                out.logs.append(
                    {
                        "logType": "pumping",
                        "fields": {
                            # Both sides unless she named one; volume 0 when not measured.
                            "side": log.side or "both",
                            "minutes": log.minutes,
                            "ml": log.ml if log.ml is not None else 0,
                        },
                    }
                )

        elif kind in BABY_KINDS:
            _baby_proposal(log, out)

        elif kind == "meal":
            foods = map_foods(log.foods)
            if not foods:
                out.missing.append((kind, "foods"))
            elif log.meal_time is None:
                out.missing.append((kind, "meal_time"))
            else:
                out.logs.append(
                    {"logType": "meal", "fields": {"mealTime": log.meal_time, "foods": foods}}
                )

    return out


def _baby_proposal(log: ExtractedLog, out: Proposals) -> None:
    """A baby log in the backend's shape, or what is missing. `childName` is a hint."""
    proposal: Optional[Dict[str, Any]] = None
    kind = log.kind

    if kind == "diaper":
        count = log.diaper_count or 1
        if log.diaper_kind is None:
            out.missing.append((kind, "kind"))
            return
        if not _in_range(count, "diaper_count"):
            out.out_of_range.append(kind)
            return
        proposal = {"logType": "diaper", "fields": {"kind": log.diaper_kind, "count": count}}

    elif kind == "baby_feed":
        method = log.delivery_method
        source = log.milk_source or "breastmilk"
        if source == "breastmilk" and method is None and log.ml is None:
            method = "direct"  # "maine feed karaya": at the breast
        if method == "direct":
            if log.minutes is None:
                out.missing.append((kind, "minutes"))
                return
            if not _in_range(log.minutes, "feed_minutes"):
                out.out_of_range.append(kind)
                return
            fields: Dict[str, Any] = {
                "milkSource": "breastmilk",
                "deliveryMethod": "direct",
                "side": log.side or "both",
                "minutes": log.minutes,
            }
        else:
            if log.ml is None:
                out.missing.append((kind, "ml"))
                return
            if not _in_range(log.ml, "feed_ml"):
                out.out_of_range.append(kind)
                return
            fields = {"milkSource": source, "ml": log.ml}
            if method:
                fields["deliveryMethod"] = method
        proposal = {"logType": "baby_feed", "fields": fields}

    elif kind == "vaccine":
        families = vaccine_families(log.vaccine_names)
        fields = {}
        if log.visit_birth:
            fields["visit"] = {"unit": "birth"}
        elif log.visit_weeks is not None:
            fields["visit"] = {"unit": "week", "n": log.visit_weeks}
        elif log.visit_months is not None:
            fields["visit"] = {"unit": "month", "n": log.visit_months}
        if families:
            fields["vaccines"] = [
                {"family": f, **({"dose": log.vaccine_dose} if log.vaccine_dose else {})}
                for f in families
            ]
        if not fields:
            out.missing.append((kind, "which"))
            return
        proposal = {"logType": "vaccine", "fields": fields}

    elif kind == "baby_growth":
        fields = {}
        for slot, key, range_key in (
            (log.weight_kg, "weight_kg", "baby_weight"),
            (log.length_cm, "length_cm", "baby_length"),
            (log.head_cm, "head_circumference_cm", "baby_head"),
        ):
            if slot is None:
                continue
            if not _in_range(slot, range_key):
                out.out_of_range.append(kind)
                return
            fields[key] = round(slot, 1)
        if not fields:
            out.missing.append((kind, "value"))
            return
        proposal = {"logType": "baby_growth", "fields": fields}

    if proposal is not None:
        if log.child_name and log.child_name.strip():
            proposal["childName"] = log.child_name.strip()[:40]
        out.logs.append(proposal)
