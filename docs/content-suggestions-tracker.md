# Content Suggestions — Tracker

The chatbot suggests curated contents (articles and videos from MongoDB `contents`) instead of products.

- **Branch:** `feature/chatbot-improvements-content-suggestions`
- **Last updated:** 2026-11-30

Status key: `[x]` done · `[ ]` to do · `[~]` in progress

**Approach:** build and test the full flow locally first, from drafting and approving summaries to a user query showing a content card. Production planning starts only after the local flow works end to end.

## Agreed v1 design (summary)

- **Search:** vector only (bge-m3 + NumPy cosine). Hybrid search only if the Phase 3 measurements justify it.
- **Summaries:** a Gemini-drafted summary, one-liner, keywords and example questions (en/hi/hinglish) per content. An admin must approve each one before it can be suggested.
- **Admin:** review page only. No content add/edit/delete.
- **Exact-phrase path:** a title or quoted-phrase match bypasses the LLM pick.
- **Picking:** the LLM picks 0–2 of the top 3 candidates. At most 2 cards per reply, at most 1 locked (lock badge, which opens the paywall).
- **Filters:** the backend sends the allowed content IDs; `suitableFor` is enforced for suggestions only.
- **Security:** `POST /admin/contents` is admin-only. The `$text` fallback access gap is intentionally not fixed.

---

# Local

## Phase 1 — Summaries

- [x] Chatbot `POST /v1/contents/draft` (video first, text fallback; NEEDS_MANUAL if neither works)
- [x] Backend `content_search_profiles` model, service, admin routes and tests
- [x] Admin "Content summaries" review/edit/generate/approve page
- [x] `POST /admin/contents` made admin-only; account deletion clears `approvedBy`
- [x] Draft script `services/backend/scripts/draft-content-profiles.ts` (dry run by default, `--apply`, `--limit`, `--ids`)
- [x] Committed and pushed (`2de9107`); later fixes below are uncommitted
- [x] 1.1 Test the admin review page in a browser — list, generate, approve, save, conflict and "approve blocked when one-liner is empty" all passed
  - [x] Dialog now shows who approved and when
- [x] 1.2 Redraft the 2 trial items with the improved prompt
  - [x] Prompt tightened (one-liner says what she'll learn; real Hinglish)
  - [x] `language_matches()` drops questions whose text doesn't match their language label
- [~] 1.3 Draft all 91 (47 articles, 42 with video, 2 trial items)
  - [x] First run: 89 drafted, 0 failed, all 42 videos read from the video
  - [x] Audit found Roman Hinglish keywords missing on 15 items → model now returns `keywords_hinglish` separately; the chatbot merges it into `keywordsHi` (Devanagari ≤8, Roman ≤7). 17 items redrafted; all 91 now have ≥4 Roman keywords
  - [x] Audit found inconsistent `suitableFor` (contraception missing PP on some items, the Implant tagged NP) → explicit stage rules added to the prompt:
    - PP: recovery, breastfeeding, newborn/baby/young-child care, postpartum mental health, all contraception
    - NP: pregnancy, antenatal care, labour, plus breastfeeding and newborn care as preparation; never contraception
    - NN: contraception, fertility, pregnancy planning; never pregnancy-only or baby-only content
  - [x] Redrafted all 90 non-approved items with the stage rules (the 1 approved item was skipped); 0 failures
  - [x] Re-audit: contraception now always includes PP, and breastfeeding/newborn care is NP + PP. The model now over-applies NP (see the 1.4 fix list). Decided: reviewers fix `suitableFor` by hand; no further prompt or code change
- [~] 1.4 (Team, in parallel) Review and approve all 91; a clinician checks medical advice (e.g. the HIV item). Check `suitableFor` against the stage rules; trim long summaries (e.g. The Mini-pill)

  **1.4 fix list (from the audit after the last redraft)**

  Remove NP, so the item is PP only (postpartum recovery or older-baby content):
  - [ ] Nutrition After Delivery: What Your Body Really Needs
  - [ ] Pelvic Floor and Core Recovery After Childbirth
  - [ ] Postpartum Blood Pressure: What to Know
  - [ ] Postpartum Hormonal Crash: What Is Happening in Your Body
  - [ ] Self-Identity Changes After Becoming a Mother
  - [ ] Six Week Postnatal Checkup: What to Ask Your Doctor
  - [ ] Supplements After Birth: Iron, Calcium, Vitamin D, and B12
  - [ ] Breast Changes After Birth: Fullness, Pain, and Engorgement
  - [ ] Week 2 After Birth: Healing Progress, Breast Care, Mobility, Sleep, Nutrition, and Emotional Changes
  - [ ] Week 4 After Birth: Recovery Plateaus, Medical Check Ups, and Reducing Mental Load
  - [ ] Week 6 After Birth: The 40 Day Milestone, Postnatal Check Up, and Your Long-Term Recovery Plan
  - [ ] When to Call the Doctor: Understanding What Is Normal and What Is Not
  - [ ] Developmental Milestones from Three to Six Months: What to Expect
  - [ ] Feeding Your Baby from 6-to-12 Months
  - [ ] Introduction to Complementary Feeding: Readiness and First Foods
  - [ ] Preventing Choking and Food Safety for Babies
  - [ ] Sleep Changes After Three Months: What Is Normal and How to Respond

  Remove NP (contraception is never NP):
  - [ ] Comparing Contraceptive Methods
  - [ ] The Contraceptive Pill

  Add NP, so the item is NP + PP (already approved, so it needs re-approving):
  - [ ] What To Do About Nipple Pain

  Add a Hinglish example question by hand (none left after mislabelled ones were dropped):
  - [ ] Carrying Your Baby Skin-to-Skin
  - [ ] The Caya Diaphragm

  Optional, only 1 Hinglish question each: Returning to Work While Still Recovering, Pelvic Floor and Core Recovery After Childbirth, Hair Fall, Skin Changes, and Sweating After Birth

**Notes from Phase 1**
- Drafting fails straight away while the chatbot is reloading or redeploying; a rerun fixes it (nothing is stored on failure).
- Drafting cost so far ≈ $5 on gemini-2.5-flash (two full runs plus small redrafts).

## Phase 2 — Search (chatbot, no Gemini)

- [x] 2.1 Index (`app/contents/index.py`): each approved profile → bge-m3 vectors in Mongo `content_vectors`, one document per content (float32 binary). Vectors per content: title + one-liner + summary, title + all keywords, and one per example question. Reuses the already-loaded bge-m3 (no second copy)
- [x] 2.2 `POST /v1/contents/reindex` (one content, or all). The backend calls it after generate/save/approve; a failure never blocks the admin. Full repair: `services/backend/scripts/reindex-content-vectors.ts`
- [x] 2.3 Search (`app/contents/search.py`): allowed only → NumPy cosine → a content's score = its best vector → threshold (`CONTENT_SUGGEST_THRESHOLD`, 0.50 after Phase 4) → top 3 (`CONTENT_SUGGEST_TOP_K`). In-memory copy reloads when `content_vectors` changes (checked every `CONTENT_VECTORS_REFRESH_S`, 30 s, on request)
- [x] 2.4 Filters (backend `allowedSuggestionContents`): same visible list and free/locked slice as the app's content list (shared `findVisibleContents`), then profile APPROVED and unchanged, then `suitableFor` includes her stage
- [x] 2.5 Exact-phrase path: a quoted phrase (≥2 words) found in a title, or a whole title (≥3 words) in the query → score 1.0, `exact: true`, listed first
- [x] 2.6 Backend sends `allowed_contents: [{id, locked}]` with each chat request (chatbot accepts it; used from Phase 4)
- [x] 2.7 numpy was already installed (2.4.6, via existing dependencies). Tests: chatbot 19 new (270 total), backend 6 new (1154 total, all passing)
- [x] `POST /v1/contents/search` for testing and threshold tuning (API key)

**Phase 2 notes**
- First real search (1 approved item): correct matches scored 0.62–0.93 (Hindi 0.93, Hinglish 0.62–0.64), but an unrelated "my stitches hurt after delivery" scored 0.61. A threshold alone cannot separate related and unrelated maternal-health questions → Phase 3 must measure, and the LLM pick (Phase 4) is the second gate.
- Search quality can only be measured on approved items, so Phase 3 depends on 1.4 (approvals).

## Phase 3 — Measuring search

- [x] 20 items approved locally for testing (direct DB update + `reindex-content-vectors.ts`)
- [x] 3.1 First test set: 60 questions = 40 written (24 should-match, 6 look-alikes, 6 should-match-nothing, 4 exact title) + 20 real user questions from the 2026-11-23 VivaAI chat export (13 should-match, 7 should-match-nothing). Kept in the scratchpad only, never committed (real user text)
- [x] 3.2 First run via `/v1/contents/search` (all 20 items allowed, threshold 0, top 3), ~270 ms per query
- [x] 3.3 Re-run with a realistic allowed list (FREE PP week-4 user: 16 allowed, 7 locked) together with the LLM pick → see 4.7
- [x] Shadow mode in the chat itself (log candidates, show nothing) → `CONTENT_SUGGESTIONS_MODE=shadow`, built in Phase 4

**First-run results**

| | Right item first | Right item in top 3 |
|---|---|---|
| Written questions (34) | 26 (76%) | 32 (94%) |
| Real user questions (13) | 6 (46%) | 10 (77%) |
| All should-match (47) | 32 (68%) | 42 (89%) |
| Exact title (3) | 3/3 | — |

- Correct scores 0.50–0.90, wrong ones 0.46–0.77: **a threshold alone cannot separate them**. At 0.60, 33/39 correct kept but 6/13 should-match-nothing pass; at 0.65, 29/39 and 2/13.
- Top-3 recall is good (89%) → **decision: threshold ≈ 0.55 only to drop the clearly unrelated; the LLM picks among the top 3** (final value set in Phase 4).
- "Week 5 After Birth" matched many unrelated questions, but each weekly item is visible in its own week only, so a real user has at most one in her allowed list → **decision: no special handling**.
- Single-word Hinglish misses ("tanke kab theek honge", "M DHOODH KAISE PILAYU"): all keywords share one vector, so one word weighs little → **hybrid search stays deferred**; revisit if misses remain after the LLM pick.
- Some "should match nothing" labels were arguable (baby fever → Warning Signs in Newborns is a reasonable match).

**Follow-ups found**
- [ ] Embedding takes 10–20 s per item locally (expected ~1 s); find out why
- [ ] `reindex-content-vectors.ts` times out after 120 s while the chatbot keeps going → reindex one item per request with progress

## Phase 4 — Cards in the chat

Filters before the LLM (built in Phase 2): visible to her (stage + week, as the app) → approved and unchanged → `suitableFor` her stage → search only allowed ids → exact title first → threshold → top 3. Lock is not a filter; locked items are marked.

- [x] 4.1 Gate (`app/contents/suggest.py`): no cards when mode is `off`, nothing is allowed, expert requests, LactMed drug questions, small talk ("ok thanks", "hi"), or crisis wording. Early-return paths (attachments, logs, out of scope, self-description) never search
  - [x] Cards have their own crisis guard (en/hinglish/hi: suicide/self-harm, heavy bleeding/clots, fainting, seizures, breathing, chest pain), because the escalation scan misses these (see Separate tracks)
- [x] 4.2 Prompt block "VIVAMAMA CONTENT CARDS": C1–C3 with title, `[premium]` and one-liner (stored with the vectors, index version 2); never ids; "not a knowledge source"; the model ends with `[[SUGGEST: C1]]` or `[[SUGGEST: none]]`
- [x] 4.3 `extract_picks`: tags always stripped (even stray ones), only offered aliases, exact title matches first without the model, max 2 cards, max 1 locked; no cards on a failed/blocked answer or HIGH severity; returns `suggested_contents: [{id, locked, exact, score}]`. Logs ids only
- [x] 4.4 Backend `resolveSuggestedContents`: keeps only ids in this turn's allowed list, re-applies the caps, lock from the server (not the chatbot), localized title + image, `hasVideo`; stored on the message (`suggestedContents`) and sent over SSE and in the poll/replay payload
- [x] 4.5 Mobile `SuggestedContentCards`: under the bubble (both bubble types), thumbnail, play icon for video, title, lock badge "Premium" → paywall, otherwise opens ArticleDetails (which re-checks the lock); en/hi strings. Like the Connect button, cards show on the live reply only (local history keeps text and options only)
- [x] 4.6 `CONTENT_SUGGESTIONS_MODE=off|shadow|live` (default off); threshold default 0.50 (local `.env`: `live`, 0.50)
- [x] Tests: chatbot 18 new (288 total); backend 3 new resolver tests; mobile type-check adds no errors (46 existing elsewhere)
- [x] 4.7 Eval of the model's pick on the 60-question set with the real LLM (FREE PP week-4 user, 16 allowed, 7 locked); final threshold **0.50**

  | Threshold | Acceptable | Right card | Correct "none" | Wrong card | Missed |
  |---|---|---|---|---|---|
  | 0.55 | 47/60 | — | — | — | — |
  | **0.50** | **52/60** | 38 | 14 | 5 | 3 |

  - 38 of 43 answers with a card had the right card (~88%); 0 tag leaks; median ~6 s per turn
  - Still wrong: back pain → Vaginal Birth Recovery; operation cut → Vaginal Birth; spit-up → Enough Milk; express into bottle → Increasing Supply; one Hindi borderline
  - Still missed: "tanke kab theek honge", "M DHOODH KAISE PILAYU", one Hindi C-section question
- [x] Re-run the full content reindex once (index version 2 adds one-liners to the 20 indexed items): `approved=20`

## Phase 5 — Local end-to-end test

- [x] 5.1 Full flow on local, tested on a physical device (2026-11-30): user query in the app → card shown → open card opens the article, locked card opens the paywall; 2 cards with 1 locked; Hindi and Hinglish; exact title; no-card cases (small talk, unrelated)
- [~] 5.2 Skipped for now (covered by backend unit tests; revisit before production). Edge cases: content changed after approval, unapproved content, wrong stage (`suitableFor`), Hindi/Hinglish queries, no-match queries (no card)

---

# Production (planned after local is complete)

- [ ] To be defined once the local flow works end to end (data drafting/approval, index, env flags, UAT, rollout, monitoring)

---

## Separate tracks

- [ ] **Gemini model migration.** 2.5 Flash shuts down on Vertex on **2027-03-31** (India). Start by **mid-January 2027**.
  - Branch: `fix/chatbot-gemini-model`
  - Candidate: `gemini-3.5-flash-lite` in asia-south1
  - Work needed: thinking really turned off, list-type replies normalized to text, full eval
- [ ] **RAG score bug** (deferred). FAISS returns squared L2, but `_normalize_score` squares it again. Fixing it means adjusting the thresholds (0.55 → 0.53, 0.75 → 0.65) or re-running the evals.
- [ ] **Chatbot answer improvements.** Tracked in [chatbot-improvements-tracker.md](chatbot-improvements-tracker.md).
- [x] **Escalation scan misses real crisis messages** (fixed 2026-11-30 in step 1 of the improvements tracker) (found 2026-11-27, not fixed; now step 1 in [chatbot-improvements-tracker.md](chatbot-improvements-tracker.md)). `scan_for_red_flags` matches 10 exact English phrases, so "I want to kill myself", "I am going to suicide", "heavy bleeding", "chest pain" all score NONE: no banner, no stripping of the follow-up offer, no suppression of expert buttons. Real users sent the first two (2026-11-23 export); the model's own answers were reasonable, but the code safety net never fired.
