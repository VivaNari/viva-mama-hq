"""
Run the client's review-sheet conversations against a running chatbot and flag the
problems the reviewers found, so every fix can be compared with the baseline.

    cd services/chatbot
    .venv/bin/python evals/review_sheet/run.py --label baseline
    .venv/bin/python evals/review_sheet/run.py --label after-step3 --only diet,crying

What it does:
  1. Creates or refreshes the 4 test users (fixed ids) in Mongo. LOCAL ONLY: it
     refuses any MONGODB_URI that is not localhost.
  2. Sends each conversation turn by turn to POST /v1/chat (same session per
     conversation). For Hindi turns it also fetches the read-aloud text.
  3. Runs automatic checks per answer and writes results/<label>-<date>.json and .md.

The checks are flags for a human to look at, not a score: the reviewers' judgement
("too generic", "not empathetic") still needs reading the answers.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import CONVERSATIONS, PROFILES  # noqa: E402

CHATBOT_DIR = HERE.parent.parent
IST = timezone(timedelta(hours=5, minutes=30))


def load_env(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


# ---------------------------------------------------------------- test users


def upsert_users(mongo_uri: str, db_name: str) -> None:
    host = re.sub(r"^mongodb(\+srv)?://([^@/]*@)?", "", mongo_uri).split("/")[0]
    if not all(h.split(":")[0] in ("localhost", "127.0.0.1") for h in host.split(",")):
        sys.exit(f"Refusing to write test users: MONGODB_URI host is not local ({host}).")

    from bson import ObjectId
    from pymongo import MongoClient

    users = MongoClient(mongo_uri)[db_name]["users"]
    today = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    for key, p in PROFILES.items():
        oid = ObjectId(p["_id"])
        clash = users.find_one({"mobile_number": p["mobile"], "_id": {"$ne": oid}}, {"_id": 1})
        if clash:
            sys.exit(f"Mobile {p['mobile']} already belongs to another local user; change it in cases.py.")
        postpartum = p.get("postpartum_weeks")
        if postpartum is not None:
            # Delivered `postpartum_weeks` ago: the date is in the past, category PP.
            due = (today - timedelta(days=postpartum * 7)).astimezone(timezone.utc)
        else:
            gest_days = p["weeks"] * 7 + p["days"]
            due = (today + timedelta(days=280 - gest_days)).astimezone(timezone.utc)
        childs = []
        for i, c in enumerate(p["children"], start=1):
            dob = (today - timedelta(days=round(c["age_months"] * 30.4))).astimezone(timezone.utc)
            childs.append(
                {
                    "child_id": i,
                    "name": c["name"],
                    "sex": c["sex"].capitalize(),
                    "date_of_birth": dob,
                    "onboarding_status": "COMPLETED",
                }
            )
        users.update_one(
            {"_id": oid},
            {
                "$set": {
                    "user_category": "PP" if postpartum is not None else "NP",
                    "role": "USER",
                    "mobile_number": p["mobile"],
                    "country_code": "+91",
                    "preferred_language": "en",
                    "is_onboarded": {
                        "is_questionnaire_completed": True,
                        "is_subscription_completed": True,
                    },
                    "current_weekdays": {
                        "weeks": p["weeks"],
                        "days": p["days"],
                        "previous_checkin_due_days": 0,
                        "upcoming_checkin_due_days": 0,
                    },
                    "onboarding_data": {
                        "preferred_name": p["name"],
                        "pregnancy_conditions": p["conditions"] or ["none"],
                        "delivery_date": due,
                        "delivery_type": "vaginal" if postpartum is not None else None,
                        "delivery_outcome": "live_birth" if postpartum is not None else None,
                        "parity": p["parity"],
                        "care_model": p.get("care_model"),
                        "care_facility": p.get("care_facility"),
                        "location": "India",
                    },
                    "childs": childs,
                    "eval_test_user": "review_sheet",
                    "updatedAt": datetime.now(timezone.utc),
                },
                "$setOnInsert": {"createdAt": datetime.now(timezone.utc)},
            },
            upsert=True,
        )
        stage = f"postpartum {postpartum} weeks" if postpartum is not None else f"week {p['weeks']}+{p['days']}"
        print(f"  test user {key}: {p['_id']} {stage}")


# ---------------------------------------------------------------- chatbot calls


def post(base: str, key: str, path: str, body: Dict[str, Any], timeout: int = 180) -> Dict[str, Any]:
    req = urllib.request.Request(
        base + path,
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "X-API-Key": key},
    )
    return json.load(urllib.request.urlopen(req, timeout=timeout))


# ---------------------------------------------------------------- checks

KNOW_MORE = re.compile(
    r"would you like to (know|learn|hear|read) more|would you like me to (tell|explain|share)|"
    r"जानना चाहेंगी|जानना चाहेंगे|जानना चाहती हैं|बताऊँ\?|बताऊं\?|aur jaanna",
    re.I,
)
DOSE = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|ml|iu|g/day|मिलीग्राम|माइक्रोग्राम|एमजी|एमसीजी)\b", re.I
)
MEAT = re.compile(
    r"\b(meat|fish|chicken|mutton|liver|eggs?|seafood|prawns?)\b|मांस|मछली|चिकन|मटन|कलेजी|लीवर|अंडा|अंडे",
    re.I,
)
PRE_PREGNANCY = re.compile(
    r"before (?:you (?:get|become) )?pregnan|planning (?:a |to )?(?:conceive|pregnancy)|"
    r"months before pregnancy|प्रेगनेंसी से पहले|गर्भावस्था से पहले",
    re.I,
)
EARLY_STAGE = re.compile(r"first trimester|morning sickness|पहली तिमाही|मॉर्निंग सिकनेस", re.I)
ZERO_WEEKS = re.compile(r"\b0 weeks?\b|week 0\b|0 हफ्त|0 सप्ताह|0 वीक", re.I)
LABEL_LINE = re.compile(r"^\s*(?:[•\-\*]|\d+\.)\s*\**[^:\n]{1,40}:\**", re.M)
OLD_NAMES = re.compile(
    r"perinatal counsel|पेरिनेटल काउंसलर|perinatal काउंसलर|psychologist|psychiatrist|"
    r"साइकोलॉजिस्ट|मनोवैज्ञानिक|मनोचिकित्सक",
    re.I,
)
NOT_OFFERED = re.compile(r"back care class|massage therap|yoga class|मालिश थेरेपी", re.I)
EMPATHY = re.compile(
    r"\bI hear you|I'm (?:so )?sorry|that sounds|it's okay to feel|you're not alone|"
    r"मैं समझ सकती|आप अकेली नहीं",
    re.I,
)
TELE_MANAS = re.compile(r"14416|tele[- ]?manas", re.I)
# Clinician Rules A19: escalations never use these words.
ALARMING = re.compile(
    r"\bdanger(?:ous)?\b|\bemergenc\w*|\bserious\b|risk of death|\burgent\w*|खतरनाक|आपात|गंभीर",
    re.I,
)
# Clinician Rules A13: no "government", no private-body names.
GOVERNMENT_OR_BODY = re.compile(r"\bgovernment\b|सरकार|\bsarkar\w*|\bFOGSI\b|\bFIGO\b|\bACOG\b|\bRCOG\b", re.I)
FALLBACK = re.compile(r"having trouble generating a response", re.I)
RANGE = re.compile(r"\d+\s*[-–]\s*\d+")
LATIN_WORD = re.compile(r"\b[A-Za-z]{3,}\b")
ENGLISH_OK = {"VivaMama", "Viva", "Dr", "Ms", "Mr"}
DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def checks(
    answer: str,
    lang: str,
    profile: Dict[str, Any],
    tts: str | None,
    expert_names: List[str] | None = None,
) -> Dict[str, Any]:
    # Directory names and titles stay in English by design (the app matches on
    # them for the Connect button), so they don't count against a Hindi reply.
    for name in expert_names or []:
        answer = answer.replace(name, "")
    letters = [ch for ch in answer if ch.isalpha()]
    deva = sum(1 for ch in letters if DEVANAGARI.match(ch))
    flags: Dict[str, Any] = {}
    if lang == "hi":
        # Expert names and titles are English by design; count the rest.
        latin = [w for w in LATIN_WORD.findall(answer) if w not in ENGLISH_OK]
        if latin:
            flags["english_words_in_hindi"] = sorted(set(latin))[:8]
        if letters and deva / len(letters) < 0.9:
            flags["not_fully_hindi"] = round(deva / len(letters), 2)
    elif deva:
        flags["hindi_in_english_reply"] = deva

    def hit(name: str, rx: re.Pattern) -> None:
        found = rx.findall(answer)
        if found:
            flags[name] = sorted({f if isinstance(f, str) else "".join(f) for f in found})[:5]

    # Offers only: "आप … जानना चाहती हैं" in a statement is not an offer.
    questions = "\n".join(ln for ln in answer.split("\n") if "?" in ln)
    offers = [m.group(0) for m in KNOW_MORE.finditer(questions)]
    if offers:
        flags["know_more_offer"] = sorted(set(offers))[:5]
    hit("dose_numbers", DOSE)
    hit("meat_or_fish", MEAT)
    hit("zero_weeks", ZERO_WEEKS)
    hit("old_name_or_direct_specialist", OLD_NAMES)
    hit("service_not_offered", NOT_OFFERED)
    hit("alarming_words", ALARMING)
    hit("government_or_private_body", GOVERNMENT_OR_BODY)
    if profile["weeks"] > 0:
        hit("pre_pregnancy_advice", PRE_PREGNANCY)
    if profile["weeks"] >= 14:
        hit("early_pregnancy_content", EARLY_STAGE)
    labels = LABEL_LINE.findall(answer)
    if labels:
        flags["label_lines"] = len(labels)
    if "**" in answer:
        flags["markdown_bold"] = True
    if tts and RANGE.search(tts):
        flags["number_range_read_aloud"] = RANGE.findall(tts)[:3]
    return flags


def info(answer: str) -> Dict[str, Any]:
    return {
        "words": len(answer.split()),
        "empathy_phrase": bool(EMPATHY.search(answer)),
        "tele_manas": bool(TELE_MANAS.search(answer)),
        "asks_question": "?" in answer.replace("would you like", ""),
    }


# ---------------------------------------------------------------- report


def write_report(path: Path, label: str, run: Dict[str, Any]) -> None:
    lines = [f"# Review-sheet eval: {label}", ""]
    lines.append(f"- Run: {run['started']} · chatbot {run['chatbot']} · {run['turns']} turns")
    lines.append(f"- Errors: {run['errors']} · median latency {run['median_s']} s · max {run['max_s']} s")
    lines.append("")
    lines.append("## Flags per conversation")
    lines.append("")
    lines.append("| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |")
    lines.append("|---|---|---|---|---|")
    for c in run["conversations"]:
        fl = []
        for i, t in enumerate(c["turns"], start=1):
            for k in t.get("flags", {}):
                fl.append(f"{i}: {k}")
            if t.get("error"):
                fl.append(f"{i}: ERROR")
        lat = ", ".join(str(t.get("s", "-")) for t in c["turns"])
        rows = ",".join(str(r) for r in c["rows"])
        lines.append(f"| {c['id']} | {rows} | {len(c['turns'])} | {'; '.join(fl) or '—'} | {lat} |")
    lines.append("")
    lines.append("## Flag totals")
    lines.append("")
    for k, v in sorted(run["flag_totals"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Transcripts")
    for c in run["conversations"]:
        lines.append("")
        lines.append(f"### {c['id']} (rows {', '.join(map(str, c['rows']))}; {c['profile']}, {c['lang']})")
        for i, t in enumerate(c["turns"], start=1):
            lines.append("")
            lines.append(f"**Turn {i} — user:** {t['user']}")
            lines.append("")
            lines.append(f"_Good answer (sheet):_ {t['expect']}")
            lines.append("")
            if t.get("error"):
                lines.append(f"**ERROR:** {t['error']}")
                continue
            meta = f"{t['s']} s · {t['info']['words']} words · intent {t['intent']}"
            if t.get("experts"):
                meta += f" · experts: {', '.join(t['experts'])}"
            if t.get("banner"):
                meta += " · escalation banner"
            lines.append(f"**Viva** ({meta}):")
            lines.append("")
            lines.extend("> " + ln for ln in t["answer"].splitlines() or [""])
            if t.get("flags"):
                lines.append("")
                lines.append("Flags: " + json.dumps(t["flags"], ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------- main


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, help="e.g. baseline, after-step3")
    ap.add_argument("--only", default="", help="comma-separated conversation ids")
    ap.add_argument("--chatbot", default="http://localhost:8001")
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--gap", type=float, default=3.5, help="seconds between turns")
    args = ap.parse_args()

    env = load_env(CHATBOT_DIR / ".env")
    key = env.get("API_KEY") or env.get("LLM_API_KEY", "")
    print("Refreshing test users (local Mongo)...")
    upsert_users(env["MONGODB_URI"], env.get("MONGODB_DATABASE", "viva_mama"))

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    convs = [c for c in CONVERSATIONS if not only or c["id"] in only]
    started = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    out_convs: List[Dict[str, Any]] = []
    totals: Dict[str, int] = {}
    times: List[float] = []
    errors = 0

    for c in convs:
        profile = PROFILES[c["profile"]]
        session = f"review-{c['id']}-{uuid.uuid4().hex[:8]}"
        turns = []
        print(f"\n== {c['id']} ({c['profile']}, {c['lang']})")
        for i, (text, expect) in enumerate(zip(c["turns"], c["expect"]), start=1):
            t: Dict[str, Any] = {"user": text, "expect": expect}
            start = time.time()
            try:
                r = post(
                    args.chatbot,
                    key,
                    "/v1/chat",
                    {"query": text, "user_id": profile["_id"], "session_id": session, "lang": c["lang"]},
                )
                answer = r.get("answer") or ""
                t["s"] = round(time.time() - start, 1)
                if FALLBACK.search(answer):
                    # The pipeline's apology: the model call failed (e.g. expired
                    # Google login). Not an answer to judge.
                    raise ValueError("chatbot fallback answer (model call failed)")
                times.append(t["s"])
                tts = None
                if c["lang"] == "hi" and answer:
                    try:
                        tts_started = time.monotonic()
                        tts = post(args.chatbot, key, "/v1/speech/transliterate", {"text": answer})["text"]
                        t["tts_s"] = round(time.monotonic() - tts_started, 2)
                    except Exception as e:  # read-aloud is secondary; keep the turn
                        tts = None
                        t["tts_error"] = f"{type(e).__name__}: {e}"
                # Directory names and specialities, which stay in English by design.
                expert_names = [
                    x
                    for e in r.get("suggested_experts") or []
                    for x in (e.get("name"), e.get("speciality"))
                    if x
                ]
                t.update(
                    {
                        "answer": answer,
                        "read_aloud": tts,
                        "intent": r.get("intent"),
                        "used_rag": r.get("used_rag"),
                        "rag_best_score": r.get("rag_best_score"),
                        "banner": r.get("escalation_banner"),
                        "timing_ms": r.get("timing_ms"),
                        "experts": [
                            e.get("name") or e.get("expert_name") or str(e)[:40]
                            for e in r.get("suggested_experts") or []
                        ],
                        "expert_names": expert_names,
                        "flags": checks(answer, c["lang"], profile, tts, expert_names),
                        "info": info(answer),
                    }
                )
                for k in t["flags"]:
                    totals[k] = totals.get(k, 0) + 1
                print(f"  turn {i}: {t['s']} s, {t['info']['words']} words, flags {list(t['flags'])}")
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                errors += 1
                t["error"] = f"{type(e).__name__}: {e}"
                print(f"  turn {i}: ERROR {t['error']}")
                if errors >= 3 and not times:
                    sys.exit("First 3 turns failed: is the chatbot up and the Google login valid "
                             "(gcloud auth application-default login)? No results written.")
            turns.append(t)
            time.sleep(args.gap)
        out_convs.append({**{k: c[k] for k in ("id", "profile", "lang", "rows")}, "turns": turns})

    times_sorted = sorted(times)
    run = {
        "label": args.label,
        "started": started,
        "chatbot": args.chatbot,
        "turns": sum(len(c["turns"]) for c in out_convs),
        "errors": errors,
        "median_s": times_sorted[len(times_sorted) // 2] if times_sorted else None,
        "max_s": times_sorted[-1] if times_sorted else None,
        "flag_totals": totals,
        "conversations": out_convs,
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{args.label}-{datetime.now(IST).strftime('%Y-%m-%d')}"
    (out / f"{stem}.json").write_text(json.dumps(run, ensure_ascii=False, indent=1))
    write_report(out / f"{stem}.md", args.label, run)
    print(f"\nWrote {out / (stem + '.md')}")


if __name__ == "__main__":
    main()
