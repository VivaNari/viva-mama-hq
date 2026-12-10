# Review-sheet eval

The client's "VivaAI Chatbot Response Review" sheet (12 reviewed conversations) as a repeatable test. Run it before and after every chatbot change, and again for the Gemini model switch.

```bash
cd services/chatbot
.venv/bin/python evals/review_sheet/run.py --label baseline
.venv/bin/python evals/review_sheet/run.py --label after-step3 --only diet,crying
```

- Needs the chatbot running (default `http://localhost:8001`, change with `--chatbot`) and `API_KEY` / `MONGODB_URI` in `services/chatbot/.env`.
- Creates or refreshes 5 test users with fixed ids (`6e7a…0001` to `…0005`, marked `eval_test_user: "review_sheet"`). **Local Mongo only**: the script refuses a non-localhost `MONGODB_URI`. Their mobile numbers (`7000000011`, `…22`, `…33`, `…44`, `…55`) are local test numbers (OTP `123456`), so the same users can be checked on a device.
- Writes `results/<label>-<date>.json` (full data) and `.md` (flag table and transcripts).

## Files

- `cases.py`: test profiles and conversations, with what a good answer does (from the sheet)
- `run.py`: test users, chatbot calls, automatic checks, report

## Automatic checks

Flags for a human to look at, not a score. The reviewers' judgement ("too generic", "not empathetic") still needs someone to read the answers.

| Flag | Meaning | Sheet |
|---|---|---|
| `know_more_offer` | Ends with "Would you like to know more…" | G 12 |
| `dose_numbers` | Medicine amounts (mg, mcg, ml, IU) | Row 4, G 6 |
| `meat_or_fish` | Meat, fish, eggs or liver suggested (no profile has a diet type) | Rows 2, 5, G 14 |
| `pre_pregnancy_advice` | Advice for before pregnancy, given to a pregnant woman | Row 3, G 1 |
| `early_pregnancy_content` | First-trimester content at 14+ weeks | Row 8, G 1 |
| `zero_weeks` | "0 weeks" | Row 4 |
| `english_words_in_hindi` / `not_fully_hindi` | English words in a Hindi reply / under 90% Devanagari | Row 8, G 5 |
| `label_lines` / `markdown_bold` | Bullet labels like "Dosage:" that are read aloud | Row 4, App 4 |
| `number_range_read_aloud` | "1-2" in the read-aloud text (read as a fraction) | App 6 |
| `old_name_or_direct_specialist` | "Perinatal counsellor", psychologist, psychiatrist | Rows 6, 9 |
| `service_not_offered` | e.g. "back care classes" | Row 10 |

Each turn also records word count, latency, intent, suggested experts, the escalation banner, and whether the answer has an empathy phrase, Tele-MANAS, or a question to her.
