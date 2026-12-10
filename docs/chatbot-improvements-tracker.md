# Chatbot Improvements — Tracker

Fixing Viva AI's answers based on the client's review: **"VivaAI Chatbot Response Review final.xlsx"** (12 reviewed conversations, 16 guardrails, 6 app and voice issues, Clinician Rules A1–A19, Test Readings).

- **Last updated:** 2026-12-04
- **Branch:** `feature/chatbot-improvements-content-suggestions` (not committed)
- **Approach:** everything is built and tested locally first; production comes after the local work is complete
- **Details:** how each item was built, test results and client answers are in [chatbot-improvements-log.md](chatbot-improvements-log.md)

Status: ✅ done · 🟡 partly done · ⬜ to do · ⏸ waiting on someone

---

## 1. Status at a glance

| Step | What | Status | What's left |
|---|---|---|---|
| 0 | Repeatable test of the client's conversations | ✅ | — |
| 1 | Red-flag safety scan (English, Hindi, Hinglish) | ✅ | Four urgency levels move to step 9 |
| 2 | Profile and stage data ("0 weeks", which child, diet type) | 🟡 | 2.3, 2.5 |
| 3 | Answer style (plain, local, short, no "know more") | 🟡 | 3.1, 3.3, 3.5 |
| 4 | Mental-health tone (empathy, counsellor, Tele-MANAS) | ✅ | Screening moves to 9.5 |
| 5 | App knowledge (VivaMama counsellor, live prices, booking button) | ✅ | Device test of the button |
| 6 | Response time | 🟡 | 6.2b done locally; 6.2a, 6.3; prod re-test after deploy |
| 7 | Mental-health safety (self-harm → Tele-MANAS only) | ✅ | — |
| 8 | Nutrition knowledge base (ICMR-NIN) | 🟡 | 8.6, 8.7, 8.8 |
| 9 | Clinician rules (red flags, screening, calories, referrals…) | 🟡 **in progress** | Phases 1 and 2 done locally; follow-ups open |
| 10 | Reports (summaries, lab and BP cut-offs) | ✅ local | 10.1, 10.2 done locally; client items 10.1b, 10.2b |
| 11 | Voice text (read-aloud) | 🟡 | 11.1–11.3 done in code; 11.4 native Hindi speakers, 11.5 device test |
| 12 | Voice recording (mobile app) | 🟡 | 12.1, 12.2 done in code; 12.3 device test |
| — | Production | ⬜ | After local work |

---

## 2. Work order

1. ✅ Step 7 — Mental-health safety
2. 🟡 Step 8 — Nutrition knowledge base (added locally; 8.5 done; follow-ups 8.6–8.8)
3. ✅ **Phase 1 — Safety rules** (local)
   - ✅ 9.1 + 9.4 Pregnancy red flags with the calm wording (A2 + A19), together
   - ✅ 9.12 + 9.13 Never contradict her doctor; never say "government" (A18, A13)
   - ✅ 9.2 After-delivery red flags (A3)
   - ✅ 9.3 Newborn and child red flags (A4 + A14)
   - ✅ 9.9 Referral by public / private care (A11)
   - ✅ 9.10 + 9.11 Domestic violence and sensitive topics (A15, A16)
4. ✅ **Phase 2 — Guidance rules** (local)
   - ✅ 8.5 + 9.6 + 9.7 Prefer NIN for diet questions; calories (A7); herbs (A8)
   - ✅ 9.8 Feeding signs (A6)
   - ✅ 9.5 Mood screening, PHQ-2 → EPDS (A5)
5. ✅ **Phase 3 — Performance** (local): 6.2b server response time
6. ✅ **Phase 4 — Reports** (local)
   - ✅ 10.2 Lab and BP cut-offs from Test Readings (local)
   - ✅ 10.1 Report summaries (local)
7. 🟡 **Phase 5 — Voice:** code done (12.1, 12.2, 11.1–11.3); device tests 12.3, 11.5 and the native-speaker check 11.4 left
8. Along the way: small follow-ups (2.5, 3.5, 5.4 device test); full eval after each phase
9. Then production

---

## 3. Open items

### Step 9 — Clinician rules
Rules are built as fixed checks outside the AI, the same for every user, and tested in every release (A13).

| # | Rule | Status |
|---|---|---|
| 9.1 | A2 Pregnancy red flags (11 symptoms) → Now / Today / next visit / home care, by week and in combination | ✅ local |
| 9.2 | A3 Mother after delivery red flags (7 symptoms) | ✅ local |
| 9.3 | A4 Newborn (8) and A14 child 2 months–2 years (6) red flags | ✅ local |
| 9.4 | A19 Calm escalation wording (Now / Today / next-visit templates; no "urgent", "emergency", "dangerous") | ✅ local |
| 9.5 | A5 Mood screening: consent → PHQ-2 → EPDS if ≥ 3 → referral by score | ✅ local (chatbot + backend save) |
| 9.5a | Hindi PHQ-2 / EPDS is our draft, not validated: Dr Harsha to review the wording | ⏸ client |
| 9.5b | Hindi cut-off: the Hindi EPDS studies suggest about 9 (not 13). Clinical team to decide; one value in `instruments.CUTOFFS` | ⏸ client |
| 9.5c | Screen at least once in pregnancy and once after delivery even without low-mood signs (a proactive offer); today the offer comes only when low mood shows or she asks | ⬜ |
| 9.5d | Test the backend save end to end (chat → `mood_screenings` on the user → "Mood check: last completed on …" in the profile) | ⬜ |
| 9.6 | A7 Calories by trimester and BMI, shown as food portions and a sample day | ✅ local |
| 9.7 | A8 Herbs: approved list only, food amounts, evidence level | ✅ local |
| 9.7a | The model doesn't always state the evidence level for shatavari (said "traditionally used… generally considered safe" instead of "limited or mixed evidence") | ⬜ |
| 9.8 | A6 Feeding: signs of effective feeding instead of a latch score | ✅ local |
| 9.9 | A11 Referral by public / private care (`care_model` from onboarding), 108 for transport | ✅ local |
| 9.10 | A15 Domestic violence: 112, Women Helpline 181, VivaMama counsellor | ✅ local |
| 9.11 | A16 Sensitive topics: MTP, contraception, formula, sex determination | ✅ local |
| 9.12 | A18 Never contradict her doctor; new red flags always escalated | ✅ local |
| 9.13 | A13 Never say "government" or name a private body | ✅ local |
| 9.14 | A17 Low-literacy voice screening | Out of scope for now |

### Step 6 — Response time
| # | Item | Status |
|---|---|---|
| 6.2b | Warm up Gemini and MCP at start; reuse one MCP subprocess; fetch context in parallel with retrieval | ✅ local (first question 22.6 → 3.7 s; median 4.3 → 3.3 s) |
| 6.2a | Typing animation: show the reply in about 1.5 s, don't lock input | ⏸ discuss with client |
| 6.1 | Measure the backend's share of the time (from the "Chat turn timing" log) | 🟡 |
| 6.2 | Streaming the reply, only if still needed after 6.2a / 6.2b | ⬜ |
| 6.3 | Consistent answer length | ⬜ |
| 6.4 | Vertex rate limits (429 "Resource exhausted"), seen 5 times on 2026-12-08 | ✅ local: report triage and analysis wait out a 429 (2 s, then 5 s) within their time limits; a typed BP or Hb is read with fixed patterns when the log reader fails, so it still gets the recheck step or the banner. Not fixable by quota: Gemini 2.5 Flash on Vertex uses a shared regional pool (no per-project limit to raise); the global endpoint is ruled out (data in India). If 429s show on production, the option is Provisioned Throughput in asia-south1 (paid). Note: the local chatbot uses the production Vertex project (`vivamama-prod-100`), so heavy local testing shares production's capacity |

### Step 8 — Nutrition knowledge base
| # | Item | Status |
|---|---|---|
| 8.5 | Prompt rule: prefer ICMR-NIN for diet questions; re-run the diet conversation | ✅ local |
| 8.6 | Ask the clinical team how to present the NIN sample chart before 14 weeks (it includes +350 kcal the 1st trimester doesn't need) | ⏸ client |
| 8.7 | Before production: fix the PDF loader or upgrade pypdf, upload the NIN files to the docs bucket, find the 4 documents missing from the index | ⬜ |
| 8.8 | Dr Harsha to check the household measures added to the NIN sample day (e.g. rice 100 g ≈ 2 katoris cooked, dal 30 g ≈ 1 katori cooked) | ⏸ client |

### Step 10 — Reports
| # | Item | Status |
|---|---|---|
| 10.1 | Report summaries: plain words, quote the doctor's line, never "normal" / "abnormal", scan reminders by week (A9, A10, A12) | ✅ local |
| 10.1a | Live check: lab report and scan report (low fluid, low-lying placenta), English and Hindi, with follow-up questions | ✅ local |
| 10.1b | Clinical team: lab values the report flags H / L on tests outside Test Readings: "today" banner (A12 wording) or a next-visit line (built: neither, they are listed as outside the range); review the Hindi scan lines | ⏸ client |
| 10.2 | Lab and BP cut-offs from "Test Readings" as fixed checks (Hb, glucose, TSH, BP incl. home readings, urine albumin, Rh; no comment on HIV / syphilis / hepatitis B) | ✅ local |
| 10.2a | Live check with the chatbot running: a report with low Hb / high BP, home BP recheck in chat, typed Hb for a pregnant user | ✅ local |
| 10.2b | Clinical team to confirm 5 assumptions not in the sheet (section 4) and review the Hindi next-step lines (with 9.1a) | ⏸ client |

### Step 11 — Voice text
| # | Item | Status |
|---|---|---|
| 11.1 | Strip headings and labels before speech | ✅ code (headings and heading-only bold lines not read, except a line that says see a doctor / hospital / 108 / 112 / 181 / 14416; a bullet's bold label dropped when its sentence says it, otherwise a short pause; a value keeps its name; the banner's "wellness information only" line and the report disclaimer not read; all stay on screen) |
| 11.2 | Numbers and ranges to words ("1-2 घंटे" → "एक से दो घंटे") | ✅ code ("1-2" → "1 से 2" / "1 to 2", the voice says the numbers as words; dates and phone numbers untouched; BP "146/94" → "146 बटा 94" / "146 over 94"; g/dL, mg/dL, °F, %, kg, ml, cm in words; mmHg not read) |
| 11.3 | Pronunciation fixes ("postpartum") | ✅ code (Hindi: postpartum / पोस्टपार्टम → प्रसव के बाद; IFA, ANM, PHC, ORS, TSH, BP letter by letter; ASHA → आशा; Hb → हीमोग्लोबिन. English: IFA, ANM, PHC, ORS, TSH letter by letter; Hb → haemoglobin) |
| 11.4 | Test with native Hindi speakers (with 9.1a): "बटा" for BP, "प्रसव के बाद", and the list in 11.3 | ⏸ client |
| 11.5 | Device test of read-aloud: a report reply, a banner reply and a Hindi reply with ranges, on Android and iPhone | ⬜ |

### Step 12 — Voice recording (mobile)
| # | Item | Status |
|---|---|---|
| 12.1 | Recording stops after 5–10 s → record until she taps stop | ✅ code (continuous listening on Android 13+ and iOS; older Android restarts the recognizer at each pause; ends on her stop, 10 s of silence, or 2 minutes). Device test pending (12.3) |
| 12.2 | Let her continue or re-record the same question | ✅ code (the mic stays next to send and adds to the text; a clear (×) button empties the box to say it again) |
| 12.3 | Device test: Android 12 and 13+ phone, iPhone; English and Hindi; a 20–30 s question with pauses; continue and re-record | ⬜ |

### Smaller follow-ups from earlier steps
| # | Item | Status |
|---|---|---|
| 2.3 | Newborn facts still leak into answers about older babies (knowledge base is newborn material) | 🟡 |
| 2.5 | Diet type: match the client's Option A exactly (ask only; include eggetarian, likes and dislikes)? | ⬜ decide |
| 3.1 | Some technical words still come from knowledge-base documents | 🟡 |
| 3.3 | Named Indian foods: better with NIN; re-check after 8.5 | 🟡 |
| 3.5 | Repeats in long conversations (history keeps only 200 characters per answer) | 🟡 |
| 4.4 | Step-by-step coping tips: not tested yet | 🟡 |
| 5.4 | Device test of the counsellor call button (credit and payment paths) | ⬜ |
| 9.1a | Hindi A19 banner text: review by a native Hindi speaker (with 11.4) | ⬜ |
| 9.1b | Red flags also fire on general questions ("what causes bleeding in pregnancy?"): accepted for now, review with the client | ⏸ |
| 9.1c | Report value Hb below 7 shows the "now" banner; Test Readings say "doctor today" → fix in 10.2 | ✅ local |
| 9.9a | A11 "if not mapped, ask once and save": needs an app change to save her facility from chat; not done | ⬜ later |
| 9.9b | Report and log banners (attachments, BP logs) still use the general destination, not her facility | ✅ local (reports in 10.1; typed values: the profile is fetched only when a banner is due) |
| 9.9c | A "now" answer sometimes says "checked … today" in the model's text (row 10) | ⬜ |
| 9.11a | An English question from the postpartum test user (Meera, `lang: en`) was answered in Hinglish (contraception). Check the language choice | ✅ local |
| 3.6 | Live check 2026-12-08 (Hinglish, Aisha at 15 weeks, back pain): the answer gave breastfeeding posture advice to a pregnant user, opened with "Kamar dard hona common hai", and said to keep taking calcium / vitamin D supplements. Stage and supplement wording in Hinglish answers | ⬜ |
| 9.3a | A message about her and her child together ("I have fever and Kabir has cough") lets the child rule count her fever too (errs towards escalating) | Known limit |

---

## 4. Waiting on the client

| Item | Status |
|---|---|
| Week-by-week pregnancy content (not in the knowledge base) | Dr Harsha is preparing it |
| Do clarifying and screening questions count toward the free plan's 3 messages a day? | Raise on a call |
| How to present the NIN sample chart before 14 weeks (8.6) | To ask |
| Check the household measures added to the NIN sample day (8.8) | To ask |
| Review our Hindi PHQ-2 and EPDS draft (9.5a) and decide the Hindi cut-off, about 9 in the Hindi studies vs 13 (9.5b) | To ask |
| Report summaries (10.1b): lab values the report flags high or low on tests outside Test Readings (e.g. MCV, platelets above 1 lakh, liver tests): A12 says "today" for anything marked abnormal; built as listed-only (no banner) to avoid a doctor-today banner on most blood counts. Confirm, and review the Hindi scan reminder lines | To ask |
| Test Readings gaps (10.2b): (1) BP 160+ with the lower number below 110: today (as the sheet) or now? (2) urine albumin 2+ without high BP: today? (3) stage unknown: non-pregnant Hb cut-offs? (4) child Hb outside 6–23 months: only "below 7 → today"? (5) "140/90 again on another day": say it, or check her earlier logs? | To ask |

---

## 5. Decisions

| Date | Decision |
|---|---|
| 2026-12-02 | Self-harm → Tele-MANAS 14416 only (112 / hospital if in danger). No counsellor, no call-back, no check-in, no human alert. Overrides Review row 6 |
| 2026-12-02 | Nutrition answers come from ICMR-NIN "Dietary Guidelines for Indians" |
| 2026-12-02 | Baby red flags: build from what was given; stool colour after 2 months has no rule |
| 2026-12-02 | Guideline column (A13) not needed; low-literacy screening (A17) not raised |
| 2026-12-04 | ORS and zinc wording (A14.3) is correct as written |
| 2026-12-04 | UNICEF micronutrient (MMS) document stays in the knowledge base; not raised |
| 2026-12-04 | Public / private referral uses `care_model` from onboarding |
| 2026-12-04 | Typing animation change: discuss with the client first |
| 2026-12-04 | Work order as in section 2; voice work last |

---

## 6. Done (summary)

Details and results for each item: [chatbot-improvements-log.md](chatbot-improvements-log.md).

- **Step 0 — Test set:** the client's conversations replayed against the local chatbot with 4 test users and automatic checks (`services/chatbot/evals/review_sheet/`).
- **Step 1 — Safety scan:** red flags detected in English, Hindi and Hinglish; banners in Hindi for Hindi messages.
- **Step 2 — Profile:** "0 weeks" fixed (app date limits; impossible weeks treated as unknown); a 6+ month baby is not a newborn; asks which child when unclear; diet type treated as unknown.
- **Step 3 — Answer style:** plain words, local foods, no dose numbers, one next step, no "know more" offers, fully Hindi replies, no services the app doesn't offer; code checks remove doses, citation markers, meat before diet type, old counsellor name.
- **Step 4 — Mental-health tone:** empathy mode, no BP or weight, no direct psychologist referral, support line with live fee.
- **Step 5 — App knowledge:** "VivaMama counsellor" everywhere; live prices and hours; services questions answered from app data; "Request a call" button under the answer.
- **Step 6 — Response time (measured):** chatbot ~4 s locally, ~8 s on production; ~20 s of the 25–30 s is the app's typing animation; the first question after a restart is slow (12–30 s).
- **Step 7 — Mental-health safety:** self-harm → Tele-MANAS only, in the banner and the answer, for the rest of the conversation; support line changes with the hour (counsellor 9 am–6 pm, Tele-MANAS otherwise).
- **Step 9.1 + 9.4 — Pregnancy red flags and calm wording (local):** the client's A2 rows as fixed checks by week and in combination (bleeding at any stage → now; vomiting with dizziness after 20 weeks → today…); banners in the A19 wording ("Please see a doctor now / today", 108, "You did the right thing by telling me"); alarming words removed from answers; a red flag from an earlier message is remembered.
- **Step 9.12 + 9.13 — Her doctor decides; neutral wording (local):** when she quotes her doctor, Viva supports the advice and suggests discussing doubts at the next visit (a new red flag is still escalated); "government" and private-body names (FOGSI, FIGO…) are rewritten out of answers; the prompt no longer tells the model to say "contact emergency services".
- **Step 9.2 — After-delivery red flags (local):** the client's A3 rows (soaking a pad, clots, fever with chills, stitches, headache / vision and swelling in the first 6 weeks, breast lump with fever, not passing urine); a message about the baby is left to the baby rules; postpartum test user added to the eval.
- **Step 9.3 — Newborn and child red flags (local):** the client's A4 rows for babies under 2 months (any fever → now; not feeding, fast breathing, very sleepy, yellow palms or soles, black / red / white stool, no urine → now…) and A14 rows for 2 months to 2 years (danger signs, fast breathing, dehydration → now; cough with fever, blood in stool, long diarrhoea or fever → today…); the child's age comes from the profile or what she says; banners say "your baby".
- **Step 9.9 — Referral by care choice (local):** her public / private care from onboarding is now in the profile; banners send a public user to her facility ("PHC Rampur or the nearest hospital") and a private user to her own doctor (or a VivaMama expert for "today"); 108 always; private hospitals are never named.
- **Step 9.10 + 9.11 — Safety at home and sensitive topics (local):** violence or fear at home (English, Hinglish, Hindi) → a discreet banner (112, Women Helpline 181, VivaMama counsellor) that never names what she said, a supportive answer that never advises confronting anyone, kept for the conversation; abortion → her doctor or facility, no methods (pill names removed); sex determination → declined, not allowed in India; contraception → brief options, choose with her provider; formula → breastfeeding first, no brand names.
- **Step 8 — Nutrition (local):** ICMR-NIN guidelines and a clean diet-chart text added to the local index (19,309 chunks); direct diet questions now answer from NIN.

- **Step 12 — Voice recording (code):** the mic listens until she taps stop (continuous on Android 13+ and iOS; older Android restarts at each pause; ends after 10 s of silence or 2 minutes); the mic stays next to send to add more; a clear button to say it again.
- **Step 11.1–11.3 — Voice text (code):** headings, labels and fine print not read out; ranges, BP and units spoken as words; pronunciation list for Hindi and English.
- **Step 10.1 — Report summaries (local):** the doctor's impression quoted word for word; Viva's own sentences that judge a result (normal, common, can indicate, "is high", Hindi सामान्य / कम है …) dropped; no ultrasound measurements; low or high fluid, low-lying placenta, growth lag or a finding the doctor marks abnormal / unclear → "today", sent to her facility or her own doctor (A11); the scan due for her week (dating, NT, anomaly) as a next step.
- **Step 10.2 — Lab and BP cut-offs (local):** the clinical team's Test Readings as fixed checks for reports, saved records and values typed in chat: Hb by trimester / after delivery / child, 75 g glucose, TSH by trimester, BP (home readings: rest and recheck, the average decides), urine albumin, Rh; pregnancy ranges replace printed ones; HIV / syphilis / hepatitis B never commented on; a fixed "What to do next" section.

**Tests:** chatbot 560 passed, mobile 627/627 (2026-12-08) · earlier: chatbot 434 passed · backend chat 20/20 · mobile 606/606.

---

## 7. Reference

- **Eval:** `services/chatbot/evals/review_sheet/run.py --label <name> [--only <conversation>]`; results in `services/chatbot/evals/review_sheet/results/`
- **Sheet references:** "Row N" = Review sheet, "G N" = Guardrails, "App N" = App & voice issues, "A N" = Clinician Rules
- **Related:** [content-suggestions-tracker.md](content-suggestions-tracker.md); Gemini model migration plan (`services/chatbot/GEMINI_MIGRATION_PLAN.md` on `fix/chatbot-gemini-model`, restart by mid-January 2027; everything here must be re-tested on the new model)
- **Notes:** the RAG score bug (`_normalize_score`) is tracked in the content-suggestions tracker. No real user questions are committed; test data stays in the scratchpad.
