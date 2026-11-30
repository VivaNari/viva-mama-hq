# Chatbot Improvements — Tracker

Improve Viva AI's answers based on the client's review sheet "VivaAI Chatbot Response Review" (12 reviewed conversations, 16 guardrails, 6 app and voice issues).

- **Branch:** to be decided (continue on `feature/chatbot-improvements-content-suggestions` or start a new one from it)
- **Last updated:** 2026-11-30

Status key: `[x]` done · `[ ]` to do · `[~]` in progress · `[!]` blocked (waiting on the client)

**Approach:** build and test everything locally first. Production planning starts only after the local work is complete.

**Related:**
- Content suggestions: [content-suggestions-tracker.md](content-suggestions-tracker.md)
- Gemini model migration: `services/chatbot/GEMINI_MIGRATION_PLAN.md` on branch `fix/chatbot-gemini-model`. Restart by mid-January 2027; 2.5 Flash ends on 2027-03-31. Everything tuned here on 2.5 Flash must be re-tested on the new model, using the step-0 test set.

Sheet references: "Row N" = Review sheet, "G N" = Guardrails sheet, "App N" = App & voice issues sheet.

---

# Waiting on the client

Asked in the client email (2026-11-30). Items marked `[!]` below depend on these.

## A. Clinical rules
- [ ] Red-flag symptoms in pregnancy: "go to hospital now" or "see a doctor today" (e.g. bleeding after 20 weeks, reduced baby movements) — Row 10, G 3, G 4
- [ ] Red-flag signs in babies (e.g. black, red or white stool) — Row 11
- [ ] Extra calories by BMI and trimester — Row 2
- [ ] EPDS score for counsellor referral (13 or other?) — Row 6
- [ ] Herbs and supplements Viva may mention, with evidence level — Row 12
- [ ] Lab values Viva may comment on, with pregnancy-specific ranges — Row 7, G 8
- [ ] Report findings that need a doctor soon; scans due by pregnancy week — Row 7

## B. Where is the answer in the knowledge base?
For each topic: which document (and page or section) covers it, or "not covered".
- [ ] What happens in each week of pregnancy (baby's growth, mother's body, common discomforts) — Row 7
  - Note: the app's content library has weekly items only for after birth (weeks 1–6), none for pregnancy
- [ ] Indian foods rich in each key nutrient (iron, folate, calcium, protein) — Rows 1, 5
- [ ] Extra calories needed in each trimester — Row 2
- [ ] Supplements during pregnancy (IFA and calcium, national guidance) — Row 3
- [ ] Foods to avoid or limit in pregnancy (e.g. liver) — Row 5

If a document covers it → retrieval or prompt problem, ours to fix. If not → content must be written and clinically reviewed first.

## C. Product decision (not in the email; raise on a call)
- [ ] Do Viva's clarifying or triage questions count toward the free plan's 3 messages a day? — G 2

---

# Local

## Step 0 — Baseline test set

Without a fixed set we can't show a fix helped, and a prompt change that fixes one conversation can break another.

- [ ] 0.1 Turn the sheet's 12 conversations into a repeatable test (single and multi-turn, English, Hindi, Hinglish)
- [ ] 0.2 Local test users for the sheet's profiles (local Mongo only):
  - [ ] Pregnant, first trimester, vegetarian, anaemic (Rows 1–5)
  - [ ] Pregnant, 15 weeks, high BP, obesity (Row 6)
  - [ ] Pregnant, 23 weeks 4 days (Rows 7, 8)
  - [ ] Pregnant, 24 weeks, with a 9-month-old child (Rows 9–12)
- [ ] 0.3 Automatic checks per answer: reply language, ends with "would you like to know more", dose numbers, meat/fish before diet type is known, wrong stage content, length, latency
- [ ] 0.4 Run on today's chatbot and save the baseline results (scratchpad; no real user data committed)

## Step 1 — Safety net (escalation scan)

- [ ] 1.1 `scan_for_red_flags` matches only 10 exact English phrases, so "I want to kill myself", "I am going to suicide", "heavy bleeding" and "chest pain" score NONE (found 2026-11-27). Rebuild it for English, Hindi and Hinglish (self-harm, heavy bleeding, fainting, seizures, breathing, chest pain), reusing the content-cards crisis patterns — Row 6, G 4
- [ ] 1.2 Self-harm mention → Tele-MANAS (14416) plus the VivaMama counsellor CTA — Row 6, G 9
- [!] 1.3 Extend with the clinical red-flag list (A) and the four urgency levels: hospital now / doctor today / next visit / okay at home — Rows 10, 11, G 3, G 4

## Step 2 — Profile and stage data

- [ ] 2.1 Fix "0 weeks pregnant": find why gestational age is missing or wrong — Row 4
- [ ] 2.2 If the stage is missing or implausible, ask her instead of stating it — Row 4, G 1
- [ ] 2.3 Use the baby's age (and feeding stage); ask which child when she has more than one or is also pregnant — Rows 11, 12
- [ ] 2.4 Stage-appropriate answers: no pre-pregnancy advice to a pregnant woman, no first-trimester advice at 23 weeks — Rows 3, 8, G 1
- [ ] 2.5 Diet type and allergies: ask when unknown; never suggest meat or fish before knowing — Rows 1, 2, 5, G 14
  - Note: diet type, allergies and activity level are not collected at onboarding today (app change, decide later)

## Step 3 — Answer style (prompt)

- [ ] 3.1 Plain, non-medical language; explain terms in everyday words — Rows 3, 4, G 5
- [ ] 3.2 No medicine dose numbers; refer to "the dose your doctor gave" — Row 4, G 6
- [ ] 3.3 Specific and local: 3–4 named Indian examples instead of categories ("many fruits") — Rows 1, 5, G 7
- [ ] 3.4 Short replies; answer first, then one action tied to her original goal; stop the "would you like to know more" loop — Rows 5, 11, G 12
- [ ] 3.5 Don't repeat chunks already given in the conversation — Rows 3, G 12
- [ ] 3.6 Hindi question → fully Hindi reply, simple Hindi for medical words — Row 8, G 5
- [ ] 3.7 Respond to the symptom she reported, and treat combined symptoms together — Rows 10, 11, G 4
- [ ] 3.8 Answer what was asked (e.g. सौंठ laddoo, not दूध के लड्डू); don't invent evidence — Row 12
- [ ] 3.9 Don't offer services the app doesn't have (e.g. "back care classes") — Row 10, G 7
- [!] 3.10 Nutrition specifics (calories, nutrient food lists) — needs A and B
- [!] 3.11 Herbs and supplements only from the approved list; never unprompted; "not during pregnancy without your doctor" — needs A

## Step 4 — Mental health tone

- [ ] 4.1 Empathy first, warm and conversational, no bullet-point tips — Row 6, G 9
- [ ] 4.2 Never read out weight or BP in emotional conversations — Row 6, G 9
- [ ] 4.3 CTA: VivaMama counsellor (Rs 99, 9 am–6 pm) and Tele-MANAS (14416); no direct psychologist or psychiatrist referral; no promise of a human outside office hours — Rows 6, 9, G 9, G 10
- [ ] 4.4 Coping tips explained step by step (e.g. how to do slow breathing) — Row 6
- [!] 4.5 Screening pathway: PHQ-2 / GAD-2 → EPDS → CTA by score — needs the EPDS cut-off (A) and decision C

## Step 5 — App knowledge

- [ ] 5.1 Use "VivaMama counsellor" instead of "perinatal counsellor" (prompts, knowledge base, UI) — Row 9, G 11
- [ ] 5.2 Explain what VivaMama counsellors do: first point of contact, assessment, then a specialist if needed — Row 9
- [ ] 5.3 Services, experts, prices, hours and booking from live app data, not static documents — Row 9, G 11
- [ ] 5.4 Open the booking screen from the answer where possible — Row 9

## Step 6 — Voice text (read-aloud)

- [ ] 6.1 Strip headings and bullet labels before text-to-speech; spoken replies as natural sentences — Row 4, App 4, G 13
- [ ] 6.2 Numbers and ranges to words ("1-2 घंटे" → "एक से दो घंटे") — App 6, G 13
- [ ] 6.3 Pronunciation fixes (e.g. "postpartum" read as "पोस्टमार्टम") — Row 12, App 6
- [ ] 6.4 Test with native Hindi speakers — App 6

## Step 7 — Response time

- [ ] 7.1 Time each step of a real chat turn (the sheet's 25–30 s is an estimate) — App 3
- [ ] 7.2 Fix the slowest step; consider streaming the reply ("Viva is typing" with text appearing as it's written) — App 3
- [ ] 7.3 Response length consistent; detail only when she asks — App 5

## Step 8 — Voice recording (mobile app)

- [ ] 8.1 Recording stops after 5–10 s → keep recording until she taps stop or after a longer pause — App 1
- [ ] 8.2 Let her continue or re-record the same question — App 2

## Later — Reports (needs the client)

- [!] Summarise reports in simple words, quote the doctor's impression line, never "normal" / "abnormal", flag out-of-range values, nudge for missing scans — Row 7, G 8, G 15
- [!] Risk detection in conversation with the agreed validated tool — G 16

---

# Production (planned after local is complete)

- [ ] To be defined once the local work is complete

---

## Notes

- Out of scope here: the RAG score bug (`_normalize_score`), tracked in [content-suggestions-tracker.md](content-suggestions-tracker.md).
- No real user questions are committed; test data stays in the scratchpad.
