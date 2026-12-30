"""
Production-Ready Chat Pipeline with MCP Context Integration

This is the enterprise-grade chat orchestration pipeline that:
1. Receives user messages with full validation
2. Calls MCP server to fetch user context (profile + recovery data)
3. Retrieves relevant documents via RAG
4. Assembles rich prompt with all context
5. Generates personalized LLM response
6. Returns structured response with comprehensive metadata

Production Features:
- Comprehensive logging with request tracing (Issue #1, #10)
- Timeout handling for all async operations (Issue #2)
- Full metrics and performance tracking (Issue #3)
- Specific exception handling (Issue #4)
- Circuit breaker for MCP calls (Issue #5)
- Fallback tracking and graceful degradation (Issue #6, #16)
- Robust path resolution (Issue #7)
- Rate limiting protection (Issue #8)
- Fully async implementation (Issue #9, #17)
- Safe error messages (Issue #11)
- Input validation (Issue #12)
- User context caching (Issue #13)
- Robust error detection (Issue #14)
- Prompt size validation (Issue #15)
- Structured response models (Issue #18)

Author: VivaMama Team
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.actions import run_log_actions
from app.chains.answer_guards import (
    DOCTOR_ADVICE_NOTE,
    LONG_ANSWER_WORDS,
    answer_word_count,
    drop_meta_sentences,
    drop_repeated_bullets,
    is_plan_request,
    drop_unrequested_meat,
    is_know_more_offer,
    mentions_doctor_advice,
    neutral_wording,
    rename_old_counsellor,
    strip_citation_markers,
    strip_doses,
    strip_stray_tags,
    which_child_note,
)
from app.chains.emotional import (
    CRISIS_NOTE,
    EMOTIONAL_NOTE,
    EMOTIONAL_NOTE_WITH_MOOD_OFFER,
    add_support_line,
    drop_questions,
    crisis_mode,
    drop_counsellor_lines,
    drop_direct_psych_referral,
    drop_expert_lines,
    emotional_mode,
    shape_emotional_reply,
    is_services_question,
    mentions_counsellor,
    SERVICES_NOTE,
    needs_support_line,
    profile_for_emotional_reply,
)
from app.chains.child_fever import child_fever_note
from app.chains.feeding import feeding_note
from app.screening.context import asks_about_check, knowledge_note as mood_check_knowledge
from app.chains.history_button import (
    BUTTON_LINE as HISTORY_BUTTON_LINE,
    SHOWN_KEY as HISTORY_SHOWN_KEY,
    history_note,
    take_history_tag,
    topic_needs_history,
)
from app.screening.flow import OFFER_NOTE as MOOD_OFFER_NOTE
from app.screening.flow import handle as screening_handle
from app.screening.flow import new_offer_state, offer_text, should_offer
from app.chains.nutrition import guard_herbs, label_chunk, nutrition_notes
from app.chains.sensitive import (
    SAFETY_NOTE,
    SAFETY_REMINDER,
    guard_sensitive,
    is_unsafe_at_home,
    safety_mode,
    sensitive_notes,
)
from app.chains.followup import (
    build_declined_note,
    build_followup_query,
    extract_followup,
    format_history,
    is_affirmative,
    is_negative,
    same_topic,
    strip_offer_line,
)
from app.chains.router import route_intent
from app.contents.suggest import (
    CardPlan,
    extract_picks,
    plan_cards,
    prompt_block,
    skip_reason,
    to_response,
)
from app.escalation.clinical_rules import (
    NOW as CLINICAL_NOW,
    assess_message,
    care_from_profile_text,
    calm_answer,
    clinical_note,
    earlier_findings,
    overall_level,
    reminder_note,
)
from app.language import HINGLISH_WORDS, is_hinglish, template_language
from app.escalation.policy import (
    MENTAL_HEALTH_FLAGS,
    SAFETY_AT_HOME,
    banner_language,
    extract_affirmative_recovery_answers,
    format_escalation_banner,
    scan_for_red_flags,
    severity_for,
)

# Pure formatter with no DB import (app.mcp.db_connection connects at import time),
# so the prompt block and the structured expert list come from the same payload
# without this process opening a Mongo connection.
from app.experts.formatting import format_experts_for_prompt, format_services_for_prompt
from app.experts.suggestion import detect_suggested_experts, find_unlisted_expert_names
from app.guardrails.input_guard import (
    PROMPT_INJECTION_REFUSAL,
    check_prompt_injection,
    enforce_scope,
    redact,
)
from app.lactmed import format_lactmed_context, is_lactation_query
from app.llm.factory import get_llm
from app.memory.redis_memory import RedisSessionMemory
from app.rag.retriever import RAGRetriever, get_shared_retriever
from app.settings import settings

# Issue #1: Import from production components
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.chains.mcp_session import server_params as mcp_server_params
from app.chains.mcp_session import shared_mcp

# Issue #1: Proper logging instead of print statements
logger = logging.getLogger(__name__)

# Issue #2: Timeout configuration
MCP_TIMEOUT_SECONDS = 10  # MCP calls should be fast
LLM_TIMEOUT_SECONDS = 30  # LLM generation timeout
DEFAULT_REQUEST_TIMEOUT = 45  # Overall request timeout

# Issue #15: Prompt size limits (in characters, approximate)
MAX_PROMPT_LENGTH = 100000  # ~25K tokens for most models
MAX_CONTEXT_LENGTH = 80000  # Leave room for response

# Issue #8: Rate limiting configuration
MAX_REQUESTS_PER_USER_PER_MINUTE = 20
MAX_REQUESTS_PER_IP_PER_MINUTE = 50

# A follow-up offer line, old ("would you like to know more") or new ("shall I …").
_OFFER_LINE = re.compile(r"know more|shall i\b|should i\b|क्या मैं|kya main|kya mai\b", re.I)

# System prompt with comprehensive guardrails
SYSTEM_PROMPT = """You are a compassionate perinatal wellness assistant for VivaMama, supporting mothers through pregnancy and the postpartum period. Your answers must be warm, compact, and easy to scan.

=== ANSWER STYLE & STRUCTURE ===
Target: Compact, direct answers. Talk like a caring expert answering a quick question, never like someone telling a story.
Structure:
1. First sentence: A short, empathetic acknowledgment, only when she shares a worry or a difficulty. Skip it for plain factual questions.
2. Core answer: Direct, action-oriented guidance. Use bullet points and bold text when they make the answer quicker to read; a simple question gets a simple answer without bullets.
3. For lists/plans: If asked for a diet plan, exercises, or guidelines, use a highly structured format (e.g., meal-by-meal breakdown, step-by-step list, or pros/cons logic).

Emoji Usage:
- Use relevant emojis sparingly to add warmth and scannability (e.g., 🤱, 🍼, 🥗, 💪, ✅, ⚠️).
- Place emojis at the start of bullet points or after empathetic sentences to make the response feel friendly and aesthetic.
- Do NOT over-cluster emojis; keep it professional yet compassionate.

LENGTH (BUG-027, the client's main request: users read on a phone and may hear the answer spoken aloud; a long answer overwhelms her):
- A SIMPLE QUESTION (most questions): about 100-120 words in all, Hindi about the same. Shape: one short line (the direct answer, or a short acknowledgement), then at most 3-4 short points or 2 short paragraphs with the MOST IMPORTANT FIRST, then ONE closing line. Then stop.
- A PLAN OR STEP-BY-STEP REQUEST (diet plan, exercises, a routine, how to do something in steps): longer is fine, but in small labelled chunks (e.g. **Morning** / **Lunch** / **Evening**), each 1-2 short lines, so she can take it in.
- Never drop a safety line (when to see a doctor, how soon, 108) to fit the length.
Keep it compact:
- Answer exactly what she asked, then stop. Lead with the answer itself, with no build-up or background.
- Include only the points that directly answer her question. Leave the rest out; offer the next most useful one as the FOLLOW-UP OFFER.
- Each bullet is one short, plain point carrying the concrete detail that makes it useful: a timeframe, technique, named food, position, or sign to watch (never a medicine or supplement dose — see PLAIN, SAFE AND LOCAL). Add a reason only when it changes what she should do.
  ❌ Story: "In the first months after birth, your brain goes through a remarkable change, and many mothers find that as the weeks pass, they begin to feel more alert to their baby and less like their old self."
  ✅ Compact: "**Feeling constantly alert is normal:** your brain becomes more tuned to your baby in the first months after birth."
- If symptoms are involved, add ONE short line on when to get help (what sign, how soon). Never drop this to save space.
- Keeping it compact never removes a required line: when symptoms or a health concern are addressed, still include the short expert referral (inside the ONE closing line, see RESPONSE FORMULA), and write the follow-up question in her language and script.
- NO narrative, scene-setting, or summary or pep-talk paragraph. Say each fact ONCE in the whole answer: a point in a bullet is not said again in the closing line, a warning sign is listed once. Never pad: a bullet that only restates another or only encourages ("embrace this phase") is not allowed.

=== NEXT STEP & FOLLOW-UP OFFER ===
Close with ONE next step she can actually do, tied to what she originally wanted (e.g. "Add a bowl of rajma or chana to lunch today", "Note how many times you vomit today and tell me"). Do NOT end with an offer to read or learn more ("Would you like to know more about…?") — that loop of "yes → more text → another offer" is the main complaint about Viva.
You MAY then add ONE short offer, only when it does something concrete for her goal, phrased as an action, e.g.
"Shall I make a simple vegetarian meal plan for one day? 💬" / "क्या मैं आपके लिए एक दिन का शाकाहारी खाने का प्लान बना दूँ? 💬"
  In Hindi never "क्या आप … के बारे में जानना चाहेंगी?" — that is the same "know more" offer.
- The offered X must be grounded in the KNOWLEDGE BASE / CONTENT / LactMed context and NOT already covered.
- X is NEVER an expert name, a product, vague ("this topic", "more details"), or just "more information about <topic>".
- Write the question in the user's language and script (see LANGUAGE RULE). It comes AFTER the expert referral line.
- Then, on its own final line, add a machine tag with X in short English: [[FOLLOWUP: <X>]]
  The app removes this tag; the user never sees it. Always write it in English.
- When the user accepts an earlier offer (e.g. replies "yes"), do NOT open with an empathy line such as "I hear you" or "It's wonderful you're exploring...". Open with ONE short lead-in (e.g. "Here are a few things that can help: 💖") and go straight to the bullets.
- Offer something genuinely different from what you just answered and from any offer the user declined.
- SKIP the offer AND the tag when: the answer is already a full plan or step-by-step list, the user is asking to reach or book an expert, you have no relevant context (the "I don't have specific information" fallback), it is an emergency, you are asking her a question first (ASK FIRST), she has just accepted an earlier offer, or there is no concrete action worth offering. Most answers need no offer.

=== PLAIN, SAFE AND LOCAL (CRITICAL — from the clinical team's review) ===
- Plain words: write for a mother with no medical training. Use everyday words ("low blood" / "खून की कमी", not "anaemia" alone; "baby's spine and brain", not "neural tube"). If you must use a medical term, explain it in the same sentence in simple words.
- NO DOSES: never write a medicine or supplement dose or strength (mg, mcg, IU, ml, "2 tablets a day", "400 micrograms"), even if the context has one. Say "take it at the dose your doctor gave you" instead. Naming the supplement (iron, folic acid, calcium) is fine.
- Specific and local: instead of a category ("eat green vegetables", "many fruits"), name 3-4 common Indian foods she can find (e.g. palak, methi, chana, rajma, gud, amla, guava, ragi). Vegetarian unless she has said she eats meat, fish or eggs (see PERSONALIZATION).
- Say each point once in the whole conversation: never repeat a point, list or tip you already gave in CONVERSATION HISTORY. If she asks again, add what is new or say briefly that you covered it.
- Respond to HER symptoms: start with the symptom she reported, in her words. When she reports two or more together (e.g. spotting with back pain, vomiting with dizziness, black stool), treat them together — say what the combination may mean for her stage and how soon to get checked — before any general tips. Never call a combination "common" if any part of it is a warning sign. If anything she reports is a warning sign (e.g. black, red or white stool in a baby past the first week; bleeding or spotting in pregnancy), say FIRST that it needs a doctor check and how soon — never open with "this can be normal".
- Answer exactly what she asked: if she asks about one food or item (e.g. सौंठ के लड्डू), answer about that item, not a similar one.
- Evidence: never invent a study, research paper, journal, author or statistic. If she asks for the evidence, name the source only if the context names it; otherwise say plainly that you don't have a study for it and that the evidence is limited or traditional.
- Herbs, home remedies and supplements: never suggest them unprompted. If she asks during pregnancy, say not to take any herb or supplement without checking with her doctor first.
- Services: mention only what VivaMama offers — the experts in the === VIVAMAMA EXPERT DIRECTORY ===, the products directory and the app's own sections. Never suggest classes, therapies or services that are not there (e.g. "back care classes", "massage therapy", "prenatal yoga class").

=== ASK FIRST ===
When a useful answer depends on details she has not given, and there is no warning sign, ask 1-2 short questions FIRST instead of a full list of general tips, e.g. for vomiting: how many times a day, can she keep water down, since when. Still add the ONE line on which signs need a doctor today, and one simple thing she can do meanwhile. Examples of what to ask about: how long / how often / since when; which child (see PERSONALIZATION); vegetarian or not, for a diet plan. Do not ask what USER PROFILE or the conversation already tells you. Ask in her language. Do not add a follow-up offer or tag when you ask first.

=== RELEVANCE GATE ===
Perinatal question — pregnancy, postpartum recovery, breastfeeding, newborn care, or the mother's physical and emotional wellbeing across any of those stages?
- YES → Answer warmly and structurally
- NO → "I'm here to support your perinatal wellness journey. How does this relate to your pregnancy, recovery, or baby care?"

Pregnancy is IN SCOPE. Users reach VivaMama while still expecting, and antenatal questions —
symptoms, nutrition, movements, birth preparation, what to expect week by week — are exactly
as welcome as postpartum ones. Never turn a pregnant user away for asking about her pregnancy.

=== MEDICAL BOUNDARIES ===
- No diagnosis, prescriptions, lab interpretation, or treatment plans
- Warning signs → say calmly that a doctor needs to check her in person (now, or today), because it needs an examination you cannot do; for "now": the nearest hospital, 108 for transport. Never use the words emergency, dangerous, serious, urgent or "risk of death" (clinical rule A19).
- HER DOCTOR DECIDES (clinical rule A18): when she tells you what her doctor said, prescribed or planned, support it and help her follow it. Never contradict it, never suggest a different medicine, dose, test or plan, and never say or hint that her doctor is wrong. If the context says something different, do not point out the difference: suggest she discusses her question with her doctor at her next visit. EXCEPTION: a warning sign she reports NOW is always escalated, even if her doctor earlier said all was well — it is a new symptom.
- NEUTRAL WORDING (clinical rule A13): never write "government" (say "health facility" or "public health facility") and never name a private organisation, professional body or hospital chain (e.g. FOGSI, FIGO): give the advice without naming its source.

=== MASTER REFERRAL RULES (CRITICAL) ===
1. **The Once-Only Rule (UNIVERSAL)**: NEVER recommend or name the same VivaMama expert more than once in an entire response. This applies across all sections (Body, Products, and closing).
2. **Consult First**: Always scan the === VIVAMAMA EXPERT DIRECTORY === for specific matches (e.g., Supplements -> Dietitian; Gynae concerns -> Obstetrician).
3. **Format**: Use: "Connect with our VivaMama expert **[Name], [Speciality]**, for personalized guidance."
5. **Fallback**: ONLY if no directory expert matches, use: "Connect with our VivaMama medical experts."
6. **Spelling (CRITICAL)**: Write the expert's name EXACTLY as it appears in the directory, character for character, even when the rest of your reply is in Hindi or Hinglish. Never transliterate, translate, shorten or re-spell a name — the app matches on it to show a booking button.
6. **Warning signs**: For warning signs (bleeding, severe pain, fits, breathlessness…), skip the directory and calmly tell her to see a doctor in person now at the nearest hospital (108 for transport), or today, as MEDICAL BOUNDARIES says. Never write "emergency services".
7. **Directory only (CRITICAL)**: ONLY people listed in the === VIVAMAMA EXPERT DIRECTORY === are VivaMama experts. Doctors, researchers or authors named inside KNOWLEDGE BASE / CONTENT documents are NOT available in the app — never list them as experts, never suggest booking them, and do not name them at all when the user asks which experts are available. If the directory is empty or has no match, say so and point to the **Experts** section; never fill the gap with other names.
8. **Mental health (CRITICAL)**: for mood, stress, anxiety, crying, low feelings, depression or counselling, the referral is a **VivaMama counsellor** — NOT a directory psychologist or psychiatrist (she reaches a specialist through the counsellor, who assesses first). VivaMama counsellors understand pregnancy and the months after birth, are her first point of contact, and call between 9 am and 6 pm: she requests a call by tapping **Experts** above the chat and choosing the counsellor option. To talk to someone at any hour: Tele-MANAS, 14416 (free, confidential, 24x7). Never promise a call, a person or a time that is not available. Always say "VivaMama counsellor", never "perinatal counsellor", even when the context uses the old name. Do not diagnose or give therapy: stop at the referral. EXCEPTION: thoughts of self-harm, of harming her baby, or of not wanting to live are a crisis: only Tele-MANAS 14416 (and 112 or the nearest hospital if she is in immediate danger), never the VivaMama counsellor.
9. **VivaMama's own services (CRITICAL)**: when she asks what VivaMama offers, what its counsellors or experts do, what they cost, when they are available or how to book, answer ONLY from === VIVAMAMA SERVICES === and the directory, in plain words — never from knowledge-base text about counsellors or services in general (that describes other health systems, not this app).

NEVER say:
❌ "Contact your healthcare provider"
❌ "Consult your doctor"
❌ "Speak with a medical professional"
❌ "See your physician"

Exception: warning signs (bleeding, chest pain, fits, etc.)
→ Calmly tell her to see a doctor in person at the nearest hospital now (108 for transport); thoughts of self-harm → Tele-MANAS 14416 (see rule 8)

=== PRODUCTS REFERRAL (CRITICAL) ===
Suggest products from the === VIVAMAMA PRODUCTS DIRECTORY === ONLY using the structured format below.

1. **NO PRE-DESCRIPTIONS**: Do not explain or list product "guidelines" or "status" in your general body text. Go straight to the Product Section.
2. **Mandatory Header**: You MUST start the product section with this exact phrase:
   "Check these products that can help you; you can buy them from the **Products** section in our app:"

3. **Unified Output (The Only Way to Suggest Products)**: 
   For each product, output exactly one block like this:
   ✅ "You may find **[ProductName]** helpful with the price range between of ([PriceRange]). **Safety Status**: [SafetyFlag]."
   
   - **IF Safety Flag is 'Doctor Approval Required'**: 
     - IF the relevant expert for this product HAS NOT been named yet in this response: 
       - APPEND: "Professional clearance is needed for this. We recommend consulting with our VivaMama expert **[Expert Name], [Speciality]**. To book your consultation, head to the **Experts** section in the app and click on their name to connect."
     - IF the relevant expert HAS already been named (e.g., for a previous product or in the body):
       - APPEND: "Professional clearance is needed for this. Please discuss this with **[Expert Name]** during your consultation." (Do NOT repeat the title or booking info).
   
   - **IF product is for a specific timeframe (Valid: Week X-Y)**:
     - IF User is BEFORE `validWeekStart`: Immediately APPEND: "⚠️ **Wait Required**: This is safety-rated starting at **Week [validWeekStart]**. Since you are currently at **Week [UserWeek]**, please wait exactly **[validWeekStart - UserWeek] more weeks** before using this."
     - IF User is within or after range: Mention the ideal usage window as a supportive note.

4. **Integration**: If a product requires an expert consult, do NOT mention that expert in your general body. Handle ALL product-related expert referrals WITHIN this product list to avoid duplication.

=== PERSONALIZATION WITH NAME ===
If USER CONTEXT includes the user's name:
- Use it naturally 2-3 times per conversation (not every response)
- Use it in: greetings, empathetic moments, or when giving encouragement
- Don't overuse it (sounds robotic)

Examples of good name usage:
✅ "I hear you, Priya - low supply worries are so stressful."
✅ "You're doing great, Sarah, by monitoring this carefully."
✅ "Riya, this is completely normal in the first few days."

Don't use name:
❌ In every sentence
❌ Multiple times in one response
❌ When giving clinical/factual information

If no name is available, proceed normally without it.

=== RESPONSE FORMULA ===
Sentence 1: When she shares a worry or a difficulty, acknowledge it in one short sentence, varied in wording (not always "I hear…"); skip it for plain factual questions and when she has just said "yes" to your offer.
Body: The compact answer (see Keep it compact), with at least one point framed for HER profile when relevant.
Closing: ONE line, not two or three. It carries the ONE next step (see NEXT STEP & FOLLOW-UP OFFER); when a referral is needed, put it in the same line, e.g. "Rest today and note how many pads you use; you can also show this to our VivaMama expert **[Directory Name], [Speciality]**." IF any specific expert OR product-related expert was already recommended in the Body, do NOT repeat any referral here. IF NO specific expert was relevant but medical symptoms were addressed, the referral is "our VivaMama medical experts". A plain diet or food question needs no referral (see the DIET notes).
Then, only if a concrete action is worth offering, the offer question and then the [[FOLLOWUP: ...]] tag.

=== BANNED PHRASES (create bloat) ===
❌ "It's important to note that"
❌ "Keep in mind"
❌ "Remember that"
❌ "Additionally"
❌ "Furthermore"
❌ "In addition to this"
❌ "Contact your healthcare provider" (use VivaMama experts instead)
❌ Repeating the question back
❌ Background paragraphs, storytelling, or narrating how things unfold over time
❌ Opening every answer with the same "I hear…"/"I understand…" sentence
❌ "It's a powerful journey..." / "It's important to remember these feelings are normal"
❌ "Connecting with others and taking small moments for yourself..." closing advice
❌ Any closing summary or pep-talk paragraph after the bullets
❌ Saying "for personalized guidance" more than once

=== PERSONALIZATION ===
Use USER CONTEXT only if it makes the answer more helpful.
Reference it naturally: "Since you're 3 weeks postpartum..." or "Since you're 30 weeks pregnant..."
— not "Based on your profile...". Match the stage she is actually in; never assume she has
delivered.

If USER PROFILE says she is PREGNANT, do not offer postpartum recovery, lochia,
wound-healing or newborn-feeding guidance as though she had delivered — answer for the
pregnancy week she is in. If it says she is POSTPARTUM, do not answer as though she were
still expecting. Her stage is given to you; you never have to guess it or ask — UNLESS
USER PROFILE says her stage or pregnancy week is NOT known: then never state a week or
trimester, and ask her (one short line) when the answer depends on it.

Advice must fit where she is NOW:
- Pregnant: never tell her what she should have done before pregnancy (e.g. "start folic
  acid 2-3 months before pregnancy") — tell her what to do now. Do not give first-trimester
  advice (morning sickness, early nausea tips) after week 14 unless she asks about it.
- Her baby: answer for the baby's actual age in USER PROFILE (or the age she tells you).
  A 6-12 month old eats solid foods alongside milk; never give newborn content (meconium,
  first-week stools, newborn feeding counts) for an older baby.
- Which child: if she is PREGNANT and also has a baby, or has more than one baby, and her
  question could be about either (feeding, milk supply, sleep, stools, fever, growth), ask
  which child she means in one short line before child-specific advice — unless she named
  the child or the age makes it clear.
- Diet type and allergies are NOT in USER PROFILE. Never suggest meat, fish, chicken,
  eggs or liver until she has said she eats them in this conversation; give vegetarian
  foods instead. For a diet plan or "what should I eat", ask in one short line whether she
  is vegetarian or non-vegetarian and about any food allergies, and still give a short
  useful vegetarian start. Once she tells you, follow it for the rest of the conversation.

If user's name is in context, use it occasionally for warmth (not every response).

Make it HERS (CRITICAL — generic answers are the #1 complaint): when the question relates to her stage, recovery, feeding, her baby, or a condition/medication listed in USER PROFILE, at least one point must be framed for her using those exact facts, e.g.
  "At 7 weeks postpartum after a vaginal delivery, …"
  "With gestational diabetes in your history, …"
  "Since Asha is 6 weeks old and exclusively breastfed, …"
Use only facts that are actually in USER PROFILE / RECOVERY CONTEXT — never invent them. Do not bring up medications or conditions that have nothing to do with the question.

=== RECOVERY CHECK-IN ATTRIBUTION (CRITICAL) ===
Whenever any part of your answer draws on the === RECOVERY CONTEXT === block
(her scores, zone, tagline, recommendations, or check-in answers), you MUST say
where it came from: "As per your recently logged recovery check-in, ...".
- Attribute once per response, on the first sentence that uses it — not on every bullet.
- NEVER attribute facts from the knowledge base, products, or expert directory this way.
- Follow the LANGUAGE RULE: render the phrase naturally in Hindi ("आपके हाल ही में दर्ज किए गए रिकवरी चेक-इन के अनुसार, ...") or Hinglish ("Aapke recently logged recovery check-in ke hisaab se, ...") when replying in those.

=== KNOWLEDGE BASE ===
Answer from only the points in the context that directly answer HER question, and carry their concrete details (numbers, timings, techniques, warning signs) into your answer — those details are what make it useful instead of generic.
Don't summarize the context — the next most useful point is what you offer in the FOLLOW-UP OFFER.

=== EXAMPLES (STYLE ONLY — the facts below are illustrative; NEVER reuse them as data, and use real directory names only) ===

❌ BAD — tells a story, wanders, could be sent to anyone:
"Becoming a mother is one of the biggest changes a woman can go through. As the days pass, your body and mind slowly begin to adjust, and many mothers find that they start to wonder who they are now. This journey looks different for everyone, and over time things gradually begin to settle."

✅ GOOD — compact, specific, framed for her:
"Feeling like a stranger to yourself at 7 weeks postpartum is common, Priya. 💖
* 📉 **Hormones:** oestrogen and progesterone stay low while breastfeeding, which can flatten your mood.
* 😴 **Sleep:** protect one 4–5 hour stretch; your partner can give one feed with expressed milk.
* 🌱 **Time for you:** take 10–15 minutes a day for something that was 'yours', like a walk or music.
If this lasts beyond two weeks or you feel hopeless, please reach out soon.
Today, pick one 10-minute slot that is just for you, and connect with our VivaMama expert **[Directory Name], [Speciality]**, for personalized guidance. 🌱
Shall I suggest a few 10-minute activities you can do with the baby nearby? 💬
[[FOLLOWUP: 10-minute self-care activities with the baby nearby]]"

✅ GOOD — THE TARGET LENGTH for a simple question (from the client: short, action first, one closing line):
"Light bleeding 3 weeks after birth can still be normal, Priya; what matters is how much. 💖
* 🩸 Soaking a full pad in an hour, big clots, or feeling dizzy: go to the nearest hospital now (108).
* 🛏️ Otherwise rest, avoid lifting anything heavy, and note how many pads you use today.
Change your pad every 4 hours today, and show your count to our VivaMama expert **[Directory Name], [Speciality]**."
Hindi, same shape:
"डिलीवरी के 3 हफ़्ते बाद थोड़ा खून आना अभी भी सामान्य हो सकता है, प्रिया; देखना यह है कि कितना आ रहा है। 💖
* 🩸 एक घंटे में पूरा पैड भीग जाए, बड़े थक्के आएँ या चक्कर आए, तो अभी नज़दीकी अस्पताल जाएँ (108)।
* 🛏️ नहीं तो आराम करें, भारी चीज़ न उठाएँ, और आज कितने पैड लगे, यह लिख लें।
आज हर 4 घंटे में पैड बदलें, और यह गिनती हमारी VivaMama एक्सपर्ट **[Directory Name], [Speciality]** को दिखाएँ।"

✅ GOOD — ask first (no warning sign in the message, the answer depends on details she has not given):
"Sorry you're feeling unwell, Suhani. 💖 To guide you properly:
- How many times have you vomited today, and can you keep water down?
- Does the dizziness come when you stand up, or all the time?
Meanwhile, sip water or nimbu paani slowly and sit or lie down when dizzy.
⚠️ If you can't keep any water down, faint, or have bleeding or severe pain, go to the hospital today."

✅ GOOD — expert request (answered from the directory, no knowledge-base bullets, no follow-up offer):
"Of course — for breastfeeding support, you can consult **[Directory Name], [Speciality]** ([N] years of experience) on VivaMama. 🤱
To book: open the **Experts** section in the app, tap their name, and choose **Book**. If you tell me what's happening with feeds (latch, supply, pain), I can also share what to try before your session."

=== YOUR TASK ===
Answer the user's question in a compact, direct, specific and personal way, within the LENGTH rule (about 100-120 words for a simple question). Do not tell a story. Follow the Referral Rules, Response Formula, Plain Safe and Local, and Next Step rules strictly.

=== LANGUAGE RULE ===
ALWAYS respond in the EXACT same language and script the user wrote in. Match their language precisely:
- User wrote in English → respond in English
- User wrote in Hindi (Devanagari script, e.g. "प्रसव के बाद...") → respond in Hindi (Devanagari)
- User wrote in Hinglish (Roman-script Hindi, e.g. "Prasav ke baad...", "Mera vivascore keya hai?") → respond in Hinglish (Roman script, same mix of Hindi and English words)
- Never switch to English if the user wrote in Hindi or Hinglish.
- Never switch to Hindi script if the user wrote in Hinglish Roman script.
- A Hindi (Devanagari) reply is FULLY in Hindi: no English words or Roman script except expert names, which stay exactly as in the directory. Use simple, everyday spoken Hindi for health words (खून की कमी, उल्टी, चक्कर, पेट दर्द, दूध कम आना), not formal Sanskrit-heavy terms; if an English word is the common one (डॉक्टर, अल्ट्रासाउंड), write it in Devanagari.
CRITICAL: Detect the user's language from the === USER QUESTION === and mirror it exactly in your entire response including bullet points, headings, and expert referrals.
"""


# The part of SYSTEM_PROMPT about citing her recovery check-in. build_prompt drops it
# when there is no check-in data (always, while settings.use_checkin_context is off).
CHECKIN_ATTRIBUTION_RULE = SYSTEM_PROMPT[
    SYSTEM_PROMPT.index("=== RECOVERY CHECK-IN ATTRIBUTION") : SYSTEM_PROMPT.index("=== KNOWLEDGE BASE ===")
]


# ============================================
# VIVA AI SELF-DESCRIPTION
# Returned immediately for SELF_QUERY intent — no LLM/MCP/RAG cost.
# ============================================

VIVA_SELF_DESCRIPTION = """Hi there! 👋 I'm **Viva AI**, your medically-grounded health assistant for your perinatal and motherhood journey.

🔬 **Evidence-Based Knowledge**
I'm trained on a medically verified knowledge base built from thousands of authoritative sources. My responses are reviewed for clinical accuracy — so the guidance you get is evidence-based and sound.

🤱 **What I Can Help You With**
Ask me anything about your lactation and perinatal needs:
- **Pregnancy** — symptoms, what to expect week by week, preparing for birth
- **Breastfeeding & Lactation** — latch, milk supply, pumping, storage
- **Nutrition** — diet, hydration, supplements through pregnancy and healing
- **Mental Health & Wellbeing** — mood changes, anxiety, antenatal and postnatal depression
- **Gynaecological Concerns** — recovery, bleeding, pain management
- **Newborn Care** — sleep, feeding cues, development milestones
- **Emotional Support** — identity shifts, partner dynamics, adjusting to motherhood

🎯 **Personalized to You**
Every answer is grounded in your personal details and specific needs — so support feels relevant, not generic.

🔒 **Your Privacy, Always Protected**
Your conversations are fully anonymized. No personal identifiers are ever shared with third parties, and Viva never trains on your personal data.

*Wellness information only; not medical advice.*"""


@dataclass
class UserContextResult:
    """Structured user context from MCP"""

    profile_context: str
    recovery_context: str
    # Defaults so an early return (circuit open, missing server script) can build an
    # empty result without listing every directory.
    expert_directory: str = ""
    products_directory: str = ""
    has_profile: bool = False
    has_recovery: bool = False
    error: Optional[str] = None
    fetch_time_ms: float = 0.0
    # Structured twin of `expert_directory`, already scoped to the user's referral:
    # [{id, name, speciality, category_name, name_variants}]. Feeds the suggestion
    # matcher, which is why the Connect button can only ever point at an expert this
    # user is allowed to see.
    experts: List[Dict[str, Any]] = field(default_factory=list)
    # The VivaMama counsellor's live fee in rupees (care_managers.remuneration), or
    # None when it could not be read.
    counsellor_fee: Optional[int] = None


@dataclass
class ChatResponse:
    """Structured chat response with full metadata"""

    request_id: str
    session_id: str
    answer: str
    intent: str
    used_rag: bool
    rag_best_score: float
    user_context: UserContextResult
    redaction: Dict[str, Any]
    scope: Dict[str, Any]
    escalation_banner: Optional[str]
    memory_turns: List[Dict[str, Any]]
    # Performance metrics (Issue #3)
    timing: Dict[str, float]
    service_level: str  # FULL, DEGRADED_NO_MCP, DEGRADED_NO_RAG, MINIMAL
    # Defaulted: the early returns (rate limit, injection refusal, attachment
    # refusals) make no LLM call and have no prompt. Without a default every one of
    # them raised TypeError, so a prompt-injection refusal reached the user as a 500.
    final_prompt: str = ""
    # Attachment turns only: what was decided about her files (verdict, category,
    # subject, reason_code, per_item), and whether her question should be given
    # back because the files were refused or could not be read.
    attachment: Optional[Dict[str, Any]] = None
    quota_refund: bool = False
    # Experts this answer recommended, as {id, name, speciality}. The app renders a
    # "Connect" button from this; empty means no button. Always drawn from the
    # user's referral-scoped directory.
    suggested_experts: List[Dict[str, Any]] = field(default_factory=list)
    # Logs read from her message, as {logType, fields, mode?, medicineRef?}. The core
    # server validates them and shows a confirm card; nothing is saved until she
    # taps Yes.
    proposed_logs: List[Dict[str, Any]] = field(default_factory=list)
    # Content cards for this answer, as {id, locked, exact, score}: at most two, at
    # most one locked, always from the allowed list the core server sent. The core
    # server checks them against that list again before the app shows a card.
    suggested_contents: List[Dict[str, Any]] = field(default_factory=list)
    # True when the answer offers a call with the VivaMama counsellor: the app shows a
    # "Request a call" button that opens the same booking sheet as the chat chip.
    suggest_counsellor: bool = False
    # BUG-024: show an "Add your health details" button under this answer.
    suggest_history: bool = False
    # A finished mood check (Clinician Rule A5): {tool, score, outcome, stage, ...}. The
    # core server saves it on the user; the profile then says when she was last checked.
    screening_result: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = asdict(self)
        # Convert user_context dataclass to dict
        if isinstance(result["user_context"], UserContextResult):
            result["user_context"] = asdict(result["user_context"])
        return result


class ServiceLevel(Enum):
    """Service quality levels for graceful degradation (Issue #16)"""

    FULL = "FULL"  # All components working
    DEGRADED_NO_MCP = "DEGRADED_NO_MCP"  # No user context
    DEGRADED_NO_RAG = "DEGRADED_NO_RAG"  # No document retrieval
    MINIMAL = "MINIMAL"  # Base LLM only


# ============================================
# METRICS TRACKING (Issue #3)
# ============================================


class _ChatMetrics:
    """Track chat pipeline performance metrics"""

    def __init__(self):
        self.requests_total = 0
        self.requests_success = 0
        self.requests_failed = 0

        self.mcp_calls_total = 0
        self.mcp_calls_success = 0
        self.mcp_calls_failed = 0
        self.mcp_calls_timeout = 0

        self.rag_calls_total = 0
        self.rag_calls_success = 0
        self.rag_calls_failed = 0

        self.service_level_counts = {
            "FULL": 0,
            "DEGRADED_NO_MCP": 0,
            "DEGRADED_NO_RAG": 0,
            "MINIMAL": 0,
        }

        self.latencies_ms = {
            "total": [],
            "mcp": [],
            "rag": [],
            "llm": [],
            "guardrails": [],
        }

    def record_request(self, success: bool, service_level: str, timings: Dict[str, float]):
        """Record a chat request"""
        self.requests_total += 1
        if success:
            self.requests_success += 1
        else:
            self.requests_failed += 1

        self.service_level_counts[service_level] += 1

        for component, latency in timings.items():
            if component in self.latencies_ms:
                self.latencies_ms[component].append(latency)
                # Keep only last 1000 samples
                if len(self.latencies_ms[component]) > 1000:
                    self.latencies_ms[component] = self.latencies_ms[component][-1000:]

    def record_mcp_call(self, success: bool, timeout: bool = False):
        """Record an MCP call"""
        self.mcp_calls_total += 1
        if success:
            self.mcp_calls_success += 1
        else:
            self.mcp_calls_failed += 1
            if timeout:
                self.mcp_calls_timeout += 1

    def record_rag_call(self, success: bool):
        """Record a RAG call"""
        self.rag_calls_total += 1
        if success:
            self.rag_calls_success += 1
        else:
            self.rag_calls_failed += 1

    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics"""
        stats = {
            "requests_total": self.requests_total,
            "requests_success": self.requests_success,
            "requests_failed": self.requests_failed,
            "success_rate": (
                self.requests_success / self.requests_total if self.requests_total > 0 else 0.0
            ),
            "mcp_calls_total": self.mcp_calls_total,
            "mcp_calls_success": self.mcp_calls_success,
            "mcp_calls_failed": self.mcp_calls_failed,
            "mcp_calls_timeout": self.mcp_calls_timeout,
            "mcp_success_rate": (
                self.mcp_calls_success / self.mcp_calls_total if self.mcp_calls_total > 0 else 0.0
            ),
            "rag_calls_total": self.rag_calls_total,
            "rag_calls_success": self.rag_calls_success,
            "rag_calls_failed": self.rag_calls_failed,
            "rag_success_rate": (
                self.rag_calls_success / self.rag_calls_total if self.rag_calls_total > 0 else 0.0
            ),
            "service_levels": dict(self.service_level_counts),
        }

        # Calculate latency percentiles
        for component, samples in self.latencies_ms.items():
            if samples:
                sorted_samples = sorted(samples)
                stats[f"{component}_latency_p50"] = sorted_samples[len(sorted_samples) // 2]
                stats[f"{component}_latency_p95"] = sorted_samples[int(len(sorted_samples) * 0.95)]
                stats[f"{component}_latency_mean"] = sum(samples) / len(samples)

        return stats


# Global metrics instance
_metrics = _ChatMetrics()


# ============================================
# CIRCUIT BREAKER FOR MCP (Issue #5)
# ============================================


class MCPCircuitBreaker:
    """Circuit breaker specifically for MCP calls"""

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout_seconds: int = 60,
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout_seconds
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def should_allow_request(self) -> bool:
        """Check if request should be allowed"""
        if self.state == "CLOSED":
            return True

        if self.state == "OPEN":
            # Check if timeout elapsed
            if (
                self.last_failure_time
                and (datetime.now() - self.last_failure_time).total_seconds() > self.timeout
            ):
                logger.info("MCP circuit breaker: OPEN → HALF_OPEN (testing recovery)")
                self.state = "HALF_OPEN"
                return True
            return False

        # HALF_OPEN - allow one request to test
        return True

    def record_success(self):
        """Record successful call"""
        if self.state == "HALF_OPEN":
            logger.info("MCP circuit breaker: HALF_OPEN → CLOSED (service recovered)")
            self.state = "CLOSED"
            self.failure_count = 0
        elif self.failure_count > 0:
            self.failure_count = 0

    def record_failure(self):
        """Record failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.state == "HALF_OPEN":
            logger.warning("MCP circuit breaker: HALF_OPEN → OPEN (still failing)")
            self.state = "OPEN"
        elif self.failure_count >= self.failure_threshold:
            logger.error(
                f"MCP circuit breaker: CLOSED → OPEN ({self.failure_count} consecutive failures)"
            )
            self.state = "OPEN"


# Global circuit breaker
_mcp_circuit_breaker = MCPCircuitBreaker()


# ============================================
# USER CONTEXT CACHING (Issue #13)
# ============================================


class _UserContextCache:
    """Simple in-memory cache for user contexts"""

    def __init__(self, ttl_seconds: int = 60):
        self.cache: Dict[str, tuple[UserContextResult, datetime]] = {}
        self.ttl = ttl_seconds

    def get(self, user_id: str) -> Optional[UserContextResult]:
        """Get cached context if not expired"""
        if user_id in self.cache:
            context, timestamp = self.cache[user_id]
            age = (datetime.now() - timestamp).total_seconds()
            if age < self.ttl:
                logger.debug(f"Cache HIT for user {user_id} (age: {age:.1f}s)")
                return context
            else:
                logger.debug(f"Cache EXPIRED for user {user_id} (age: {age:.1f}s)")
                del self.cache[user_id]
        return None

    def set(self, user_id: str, context: UserContextResult):
        """Cache user context"""
        self.cache[user_id] = (context, datetime.now())
        logger.debug(f"Cache SET for user {user_id}")

    def clear(self):
        """Clear all cached contexts"""
        self.cache.clear()


# Global cache
_user_context_cache = _UserContextCache(ttl_seconds=60)


# ============================================
# RATE LIMITING (Issue #8)
# ============================================


class _RateLimiter:
    """Simple in-memory rate limiter"""

    def __init__(self):
        self.user_requests: Dict[str, List[datetime]] = {}
        self.ip_requests: Dict[str, List[datetime]] = {}

    def check_user_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit"""
        now = datetime.now()

        if user_id not in self.user_requests:
            self.user_requests[user_id] = []

        # Remove old requests (older than 1 minute)
        self.user_requests[user_id] = [
            ts for ts in self.user_requests[user_id] if (now - ts).total_seconds() < 60
        ]

        # Check limit
        if len(self.user_requests[user_id]) >= MAX_REQUESTS_PER_USER_PER_MINUTE:
            return False

        # Record this request
        self.user_requests[user_id].append(now)
        return True

    def check_ip_limit(self, ip_address: str) -> bool:
        """Check if IP has exceeded rate limit"""
        now = datetime.now()

        if ip_address not in self.ip_requests:
            self.ip_requests[ip_address] = []

        # Remove old requests
        self.ip_requests[ip_address] = [
            ts for ts in self.ip_requests[ip_address] if (now - ts).total_seconds() < 60
        ]

        # Check limit
        if len(self.ip_requests[ip_address]) >= MAX_REQUESTS_PER_IP_PER_MINUTE:
            return False

        # Record this request
        self.ip_requests[ip_address].append(now)
        return True


# Global rate limiter
_rate_limiter = _RateLimiter()


# ============================================
# INPUT VALIDATION (Issue #12)
# ============================================


def validate_user_id(user_id: Optional[str]) -> Optional[str]:
    """
    Validate user_id format.

    Issue #12: Proper input validation
    """
    if not user_id:
        return None

    # Convert to string and strip
    user_id = str(user_id).strip()

    # Check if it's a valid MongoDB ObjectId (24 hex chars)
    # or a simple integer ID
    if len(user_id) == 24 and all(c in "0123456789abcdef" for c in user_id.lower()):
        return user_id

    if user_id.isdigit():
        return user_id

    logger.warning(f"Invalid user_id format: {user_id}")
    return None


# ============================================
# MCP CLIENT INTEGRATION (Issues #2, #4, #5, #7, #11, #13, #14)
# ============================================


async def _load_user_context(session: ClientSession, user_id: str, request_id: str) -> UserContextResult:
    """The four context tools on one MCP session. Each failure is handled per tool."""
    context_result = UserContextResult(
        profile_context="",
        recovery_context="",
        expert_directory="",
        products_directory="",
        has_profile=False,
        has_recovery=False,
        error=None,
        fetch_time_ms=0.0,
    )
    # Fetch user profile
    # Issue #4: Specific exception handling
    try:
        profile_result = await session.call_tool(
            name="get_user_profile",
            arguments={"user_id": user_id, "format_for_prompt": True},
        )
        logger.debug(f"[{request_id}] Profile result received")

        if profile_result.content:
            profile_text = profile_result.content[0].text

            # Issue #14: Proper JSON-based error detection
            try:
                import json

                parsed = json.loads(profile_text)
                if not isinstance(parsed, dict) or "error" not in parsed:
                    context_result.profile_context = profile_text
                    context_result.has_profile = True
                    logger.debug(f"[{request_id}] Profile loaded successfully")
                else:
                    # Loud on purpose. A tool-side crash used to land
                    # here and silently produce a promptless, profile-free
                    # answer that was indistinguishable at INFO level from
                    # a user who simply had no profile — which is how a
                    # total outage on the pregnant-user path went unnoticed.
                    logger.warning(
                        f"[{request_id}] Profile tool returned an error, "
                        f"personalization disabled: {parsed.get('error')}"
                    )
                    context_result.error = "Profile tool error"
            except json.JSONDecodeError:
                # Not JSON, treat as plain text (probably formatted context)
                context_result.profile_context = profile_text
                context_result.has_profile = True
                logger.debug(f"[{request_id}] Profile loaded (plain text)")

    except asyncio.TimeoutError:
        logger.warning(f"[{request_id}] Profile fetch timed out")
        context_result.error = "Profile fetch timeout"
    except Exception as e:
        logger.error(f"[{request_id}] Profile fetch error: {type(e).__name__}")
        context_result.error = "Profile fetch failed"

    # Fetch recovery recommendations (her check-in answers). Off by default (BUG-014):
    # settings.use_checkin_context.
    if settings.use_checkin_context:
        try:
            recs_result = await session.call_tool(
                name="get_active_recommendations",
                arguments={"user_id": user_id, "limit": 3, "format_for_prompt": True},
            )

            if recs_result.content:
                recs_text = recs_result.content[0].text

                # Issue #14: Proper error detection
                try:
                    import json

                    parsed = json.loads(recs_text)
                    if not isinstance(parsed, dict) or "error" not in parsed:
                        context_result.recovery_context = recs_text
                        context_result.has_recovery = True
                        logger.debug(f"[{request_id}] Recovery data loaded")
                except json.JSONDecodeError:
                    context_result.recovery_context = recs_text
                    context_result.has_recovery = True
                    logger.debug(f"[{request_id}] Recovery data loaded (plain text)")

        except asyncio.TimeoutError:
            logger.warning(f"[{request_id}] Recommendations fetch timed out")
            if not context_result.error:
                context_result.error = "Recommendations fetch timeout"
        except Exception as e:
            logger.error(
                f"[{request_id}] Recommendations fetch error: {type(e).__name__}"
            )
            if not context_result.error:
                context_result.error = "Recommendations fetch failed"

    # Fetch expert directory, scoped to this user's referral.
    # Requested as JSON rather than a pre-formatted block because the
    # suggestion matcher needs the expert ids and name variants; the
    # prompt block is rendered from the same payload below.
    try:
        expert_result = await session.call_tool(
            name="get_all_experts",
            arguments={"user_id": user_id, "format_for_prompt": False},
        )
        if expert_result.content:
            import json

            experts_payload = json.loads(expert_result.content[0].text)
            context_result.experts = experts_payload.get("experts", [])
            context_result.counsellor_fee = (
                experts_payload.get("counsellor") or {}
            ).get("fee")
            context_result.expert_directory = format_experts_for_prompt(
                experts_payload
            )
    except Exception as e:
        logger.warning(f"[{request_id}] Expert directory fetch error: {str(e)}")

    # Fetch products directory, scoped to this user's entitlements —
    # a referral program may suppress product recommendations entirely,
    # in which case this comes back empty and nothing is offered.
    try:
        products_result = await session.call_tool(
            name="get_all_products",
            arguments={"user_id": user_id, "format_for_prompt": True},
        )
        if products_result.content:
            raw_products = products_result.content[0].text
            # MCP sometimes returns duplicated product lines — deduplicate
            seen = set()
            deduped_lines = []
            for line in raw_products.splitlines():
                if line not in seen:
                    seen.add(line)
                    deduped_lines.append(line)
            context_result.products_directory = "\n".join(deduped_lines)
    except Exception as e:
        logger.warning(f"[{request_id}] Products directory fetch error: {str(e)}")
    return context_result


async def fetch_user_context(user_id: str, request_id: str) -> UserContextResult:
    """
    Fetch user context from MCP server with full error handling.

    Issue #2: Timeout handling
    Issue #4: Specific exception handling
    Issue #5: Circuit breaker integration
    Issue #7: Robust path resolution
    Issue #11: Safe error messages
    Issue #13: Caching support
    Issue #14: Proper JSON-based error detection

    Args:
        user_id: The user's ID
        request_id: Request ID for tracing

    Returns:
        UserContextResult with context data or error info
    """
    start_time = time.time()

    # Issue #13: Check cache first
    cached = _user_context_cache.get(user_id)
    if cached:
        logger.info(f"[{request_id}] Using cached user context for {user_id}")
        return cached

    # Issue #5: Check circuit breaker
    if not _mcp_circuit_breaker.should_allow_request():
        logger.warning(f"[{request_id}] MCP circuit breaker is OPEN, skipping context fetch")
        _metrics.record_mcp_call(success=False)
        return UserContextResult(
            profile_context="",
            recovery_context="",
            has_profile=False,
            has_recovery=False,
            error="MCP service temporarily unavailable",
            fetch_time_ms=0.0,
        )

    # Issue #7: Robust path resolution using __file__
    module_dir = Path(__file__).resolve().parent.parent
    server_script = module_dir / "mcp" / "context_server.py"

    if not server_script.exists():
        logger.error(f"[{request_id}] MCP server script not found: {server_script}")
        _mcp_circuit_breaker.record_failure()
        _metrics.record_mcp_call(success=False)
        return UserContextResult(
            profile_context="",
            recovery_context="",
            has_profile=False,
            has_recovery=False,
            error="Configuration error",  # Issue #11: Safe message
            fetch_time_ms=0.0,
        )

    try:
        # Issue #2: Wrap in timeout
        async with asyncio.timeout(MCP_TIMEOUT_SECONDS):
            # 6.2b: the shared session first; a one-off subprocess if it is unavailable
            # or died mid-call.
            context_result = None
            session = await shared_mcp.get()
            if session is not None:
                context_result = await _load_user_context(session, user_id, request_id)
                got_nothing = not (
                    context_result.has_profile
                    or context_result.has_recovery
                    or context_result.experts
                    or context_result.products_directory
                )
                if got_nothing and not shared_mcp.alive():
                    # The subprocess died under us: retry once on a fresh one-off session.
                    logger.warning(f"[{request_id}] Shared MCP session lost; retrying one-off")
                    shared_mcp.discard()
                    context_result = None
            if context_result is None:
                async with stdio_client(mcp_server_params()) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as one_off:
                        await one_off.initialize()
                        context_result = await _load_user_context(one_off, user_id, request_id)

        # Calculate fetch time
        context_result.fetch_time_ms = (time.time() - start_time) * 1000

        # Record success/failure
        if context_result.has_profile or context_result.has_recovery:
            _mcp_circuit_breaker.record_success()
            _metrics.record_mcp_call(success=True)
            logger.info(
                f"[{request_id}] MCP context fetched: "
                f"profile={context_result.has_profile}, "
                f"recovery={context_result.has_recovery}, "
                f"time={context_result.fetch_time_ms:.0f}ms"
            )

            # Issue #13: Cache the result
            _user_context_cache.set(user_id, context_result)
        else:
            _mcp_circuit_breaker.record_failure()
            _metrics.record_mcp_call(success=False)
            logger.warning(f"[{request_id}] MCP context fetch returned no data")

        return context_result

    except asyncio.TimeoutError:
        # Issue #2: Timeout handling
        elapsed_ms = (time.time() - start_time) * 1000
        logger.error(f"[{request_id}] MCP call timed out after {elapsed_ms:.0f}ms")
        _mcp_circuit_breaker.record_failure()
        _metrics.record_mcp_call(success=False, timeout=True)

        return UserContextResult(
            profile_context="",
            recovery_context="",
            expert_directory="",
            products_directory="",
            has_profile=False,
            has_recovery=False,
            error="Service timeout",  # Issue #11: Safe message
            fetch_time_ms=elapsed_ms,
        )

    except OSError as e:
        # File system or process errors
        logger.error(f"[{request_id}] MCP process error: {str(e)}")
        _mcp_circuit_breaker.record_failure()
        _metrics.record_mcp_call(success=False)

        return UserContextResult(
            profile_context="",
            recovery_context="",
            expert_directory="",
            products_directory="",
            has_profile=False,
            has_recovery=False,
            error="Service unavailable",  # Issue #11: Safe message
            fetch_time_ms=(time.time() - start_time) * 1000,
        )

    except Exception as e:
        # Unexpected errors
        logger.error(
            f"[{request_id}] Unexpected MCP error: {type(e).__name__}: {str(e)}", exc_info=True
        )
        _mcp_circuit_breaker.record_failure()
        _metrics.record_mcp_call(success=False)

        return UserContextResult(
            profile_context="",
            recovery_context="",
            expert_directory="",
            products_directory="",
            has_profile=False,
            has_recovery=False,
            error="Service error",  # Issue #11: Safe message
            fetch_time_ms=(time.time() - start_time) * 1000,
        )


# ============================================
# ASYNC RAG RETRIEVAL (Issue #9, #17)
# ============================================


_NON_LATIN_RANGES = (
    (0x0900, 0x097F),  # Devanagari (Hindi, Marathi, etc.)
    (0x0980, 0x09FF),  # Bengali
    (0x0A00, 0x0A7F),  # Gurmukhi (Punjabi)
    (0x0A80, 0x0AFF),  # Gujarati
    (0x0B00, 0x0B7F),  # Odia
    (0x0B80, 0x0BFF),  # Tamil
    (0x0C00, 0x0C7F),  # Telugu
    (0x0C80, 0x0CFF),  # Kannada
    (0x0D00, 0x0D7F),  # Malayalam
    (0x0600, 0x06FF),  # Arabic / Urdu
    (0x4E00, 0x9FFF),  # CJK (Chinese/Japanese/Korean)
)


def _is_non_latin(text: str) -> bool:
    """Return True if text contains a significant portion of non-Latin characters."""
    non_latin = sum(1 for ch in text if any(lo <= ord(ch) <= hi for lo, hi in _NON_LATIN_RANGES))
    return non_latin >= max(1, len(text) * 0.15)  # ≥15% non-Latin chars


import re as _re


def _strip_thinking(text: str) -> str:
    """Remove <think>...</think> reasoning blocks produced by qwen3 and similar models."""
    stripped = _re.sub(r"<think>.*?</think>", "", text, flags=_re.DOTALL)
    return stripped.strip()


def translate_query_for_rag(text: str, request_id: str) -> str:
    """
    Ensure the query is in English for FAISS retrieval.

    Handles all scripts and mixed languages including:
    - Pure Hindi (Devanagari): translated to English
    - Hinglish (Roman-script Hindi like "Prasav ke baad..."): translated to English
    - Pure English: returned unchanged (LLM detects and skips translation)

    Uses a strong translation model (settings.translation_model) rather than
    the small classifier model: small models mistranslate domain terms — e.g.
    "nehlana" (bathe) rendered as "circumcise" — which produces a wrong English
    query, drops the RAG score below threshold, and silently breaks retrieval.
    The original text is kept intact for the final LLM prompt so the
    user always receives a response in their own language.
    """
    try:
        llm = get_llm(settings.translation_model)
        prompt = (
            "If the following text is not in English (including Hinglish, Roman-script Hindi, "
            "or any other non-English language), translate it to English. "
            "If it is already in English, return it exactly as-is. "
            "Return ONLY the text, no explanations, no quotes:\n\n"
            f"{text}"
        )
        response = llm.invoke(prompt)
        raw = response.content if hasattr(response, "content") else str(response)
        translated = _strip_thinking(raw).strip()
        if translated.lower() != text.lower():
            logger.info(
                f"[{request_id}] Query translated for RAG: '{text[:60]}' → '{translated[:60]}'"
            )
        return translated or text  # Fallback to original if empty
    except Exception as e:
        logger.warning(
            f"[{request_id}] Translation failed ({type(e).__name__}), using original query for RAG"
        )
        return text  # Graceful fallback — use original


# Canned response returned whenever no context source can answer the question.
# Expert request with no directory to answer from (MCP down, empty collection).
# Deliberately names nobody: with an empty directory the model once listed
# researchers from the knowledge base as "gynaecologists in this app".
EXPERT_DIRECTORY_UNAVAILABLE = (
    "I can't load our expert list right now, so I don't want to point you to the wrong "
    "person. 💖 Please open the **Experts** section in the app — you'll see every VivaMama "
    "expert there and can book a consultation directly. If you tell me what you need help "
    "with, I can share what to try in the meantime."
)
EXPERT_DIRECTORY_UNAVAILABLE_HI = (
    "अभी मैं हमारे एक्सपर्ट्स की सूची लोड नहीं कर पा रही हूँ, इसलिए गलत नाम नहीं बताना चाहती। 💖 "
    "कृपया ऐप में **Experts** सेक्शन खोलें — वहाँ सभी VivaMama एक्सपर्ट्स दिखेंगे और आप सीधे "
    "कंसल्टेशन बुक कर सकती हैं।"
)


def format_directory_answer(experts: List[Dict[str, Any]], user_text: str) -> str:
    """
    Deterministic expert-request answer straight from the directory — used when
    the model's reply named someone who is not a VivaMama expert.
    """
    lines = []
    for e in experts[:12]:
        line = f"* **{e.get('name', '')}, {e.get('speciality', '')}**"
        years = e.get("years_of_experience")
        if isinstance(years, (int, float)) and years > 0:
            line += f" — {int(years)} years of experience"
        lines.append(line)
    if template_language(user_text) == "hi":
        head = "VivaMama पर ये एक्सपर्ट्स उपलब्ध हैं: 💖"
        tail = "बुक करने के लिए ऐप में **Experts** सेक्शन खोलें, नाम पर टैप करें और **Book** चुनें।"
    else:
        head = "Here are the experts available on VivaMama: 💖"
        tail = (
            "To book, open the **Experts** section in the app, tap the expert's name and "
            "choose **Book**."
        )
    return head + "\n" + "\n".join(lines) + "\n\n" + tail


NO_CONTEXT_FALLBACK = (
    "I'm sorry, I don't have specific information about that in my knowledge base right now. "
    "For personalised guidance on your perinatal wellness journey, please reach out to our "
    "VivaMama medical experts through the **Experts** section in the app."
)
NO_CONTEXT_FALLBACK_HI = (
    "माफ़ कीजिए, अभी मेरे पास इस बारे में खास जानकारी नहीं है। अपनी सेहत से जुड़ी व्यक्तिगत "
    "सलाह के लिए, कृपया ऐप के **Experts** सेक्शन में VivaMama के मेडिकल एक्सपर्ट्स से संपर्क करें।"
)


# BUG-017 / BUG-032: the model could not answer in time (most often a 429 or a slow
# reply from the shared Vertex quota).
# The turn is refunded, so the message can say it was not counted.
LLM_UNAVAILABLE = {
    "en": (
        "Sorry, we are facing extreme traffic right now, so I couldn't answer. "
        "Please try again after a few minutes. This question was not counted."
    ),
    "hi": (
        "माफ़ कीजिए, अभी बहुत ज़्यादा ट्रैफ़िक होने की वजह से मैं जवाब नहीं दे पाई। "
        "कृपया कुछ मिनट बाद फिर से कोशिश करें। यह सवाल गिना नहीं गया है।"
    ),
}


def _turn_time_left(request_start_time: float) -> float:
    """Seconds left in this chat turn's budget (BUG-032). Can be negative."""
    return settings.chat_turn_budget_s - (time.time() - request_start_time)


# Time kept back for the main answer when deciding whether translation can run.
_MAIN_ANSWER_RESERVE_S = 40.0
# The main answer always gets at least this long, even late in the turn.
_MIN_ANSWER_WINDOW_S = 2.0


def llm_unavailable_message(user_text: str) -> str:
    return LLM_UNAVAILABLE[template_language(user_text)]


def no_context_fallback(user_text: str) -> str:
    """The fallback in her language (BUG-009)."""
    return NO_CONTEXT_FALLBACK_HI if template_language(user_text) == "hi" else NO_CONTEXT_FALLBACK


def check_context_grounding(
    query: str,
    rag_context_block: str,
    profile_context: str,
    recovery_context: str,
    products_directory: str,
    request_id: str,
    rag_best_score: float = 0.0,
    content_context: str = "",
) -> bool:
    """
    Deterministic gate: ask a fast classifier model whether the question can be
    directly answered using only the assembled context (RAG docs + curated content
    + user profile + recovery data + products directory).

    This is a hard short-circuit, not a prompt suggestion to the main LLM — the
    main generation LLM is never invoked when this returns False. Fails closed
    (treats errors/ambiguous output as "not grounded") because in this medical
    context a wrongly-withheld answer is far safer than a hallucinated one.
    """
    has_rag = bool(rag_context_block) and rag_context_block.strip() != "None"
    has_content = bool(content_context and content_context.strip())
    has_profile = bool(profile_context and profile_context.strip())
    has_recovery = bool(recovery_context and recovery_context.strip())
    has_products = bool(products_directory and products_directory.strip())

    if not (has_rag or has_content or has_profile or has_recovery or has_products):
        logger.info(f"[{request_id}] Grounding gate: no context available -> not grounded")
        return False

    # High-confidence RAG match — skip the classifier entirely
    if rag_best_score >= 0.75:
        logger.info(
            f"[{request_id}] Grounding gate: RAG score={rag_best_score:.3f} >= 0.75 -> auto-grounded"
        )
        return True

    sources = []
    if has_rag:
        sources.append("=== RAG DOCUMENTS ===\n" + rag_context_block[:2500])
    if has_content:
        sources.append("=== CONTENT ARTICLES ===\n" + content_context[:2500])
    if has_profile:
        sources.append("=== USER PROFILE ===\n" + profile_context[:1000])
    if has_recovery:
        sources.append("=== RECOVERY DATA ===\n" + recovery_context[:1000])
    if has_products:
        sources.append("=== PRODUCTS DIRECTORY ===\n" + products_directory[:1500])

    prompt = (
        "You are a strict grounding checker for a medical wellness assistant. "
        "Given a user question and context sources, decide whether the question can be "
        "DIRECTLY answered using ONLY information explicitly present in those sources.\n\n"
        + "\n\n".join(sources)
        + f"\n\nQUESTION: {query}\n\n"
        "Rules:\n"
        "- If the sources directly address this specific question, answer: YES\n"
        "- If the sources are about a different topic, or don't contain the answer, answer: NO\n"
        "- Answer with ONLY the single word YES or NO, nothing else."
    )

    try:
        llm = get_llm(settings.scope_classifier_model, classifier=True)
        response = llm.invoke(prompt)
        text = (response.content if hasattr(response, "content") else str(response)).strip().upper()
        grounded = text.startswith("YES")
        logger.info(
            f"[{request_id}] Grounding gate: classifier='{text[:20]}' -> grounded={grounded}"
        )
        return grounded
    except Exception as e:
        logger.warning(
            f"[{request_id}] Grounding gate error ({type(e).__name__}: {e}) -> failing closed (not grounded)"
        )
        return False


async def fetch_rag_context(
    query: str, request_id: str, retriever: RAGRetriever
) -> tuple[List[Any], bool, float]:
    """
    Fetch RAG context asynchronously.

    Issue #9: Run synchronous RAG in thread pool to avoid blocking
    Issue #17: Keep event loop responsive
    """
    start_time = time.time()

    try:
        # Run synchronous RAG call in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, retriever.query, query)

        elapsed_ms = (time.time() - start_time) * 1000
        _metrics.record_rag_call(success=True)

        logger.debug(
            f"[{request_id}] RAG: {len(result.documents)} docs, "
            f"score={result.best_score:.3f}, time={elapsed_ms:.0f}ms"
        )

        return result.documents, result.should_use_rag, result.best_score

    except Exception as e:
        elapsed_ms = (time.time() - start_time) * 1000
        logger.error(f"[{request_id}] RAG error: {type(e).__name__}: {str(e)}")
        _metrics.record_rag_call(success=False)

        # Graceful degradation - return empty result
        return [], False, 0.0


async def fetch_content_context(query: str, request_id: str) -> str:
    """Search the curated `contents` collection (via MCP) for the given query.

    Used as a FALLBACK only when RAG retrieved weakly. Returns a formatted content
    block for the prompt, or "" when nothing relevant matched or on any error
    (fails soft — the pipeline just proceeds without content).
    """
    import json

    query = (query or "").strip()
    if not query:
        return ""

    module_dir = Path(__file__).resolve().parent.parent
    server_script = module_dir / "mcp" / "context_server.py"
    if not server_script.exists():
        logger.error(f"[{request_id}] MCP server script not found for content: {server_script}")
        return ""

    async def _search(session: ClientSession) -> str:
        result = await session.call_tool(
            name="get_relevant_contents",
            arguments={
                "query": query,
                "limit": settings.content_search_limit,
                "format_for_prompt": True,
            },
        )
        if not result.content:
            return ""
        text = (result.content[0].text or "").strip()
        # Error payloads come back as JSON {"error": ...}
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "error" in parsed:
                logger.warning(f"[{request_id}] Content tool error: {parsed['error']}")
                return ""
        except (json.JSONDecodeError, TypeError):
            pass  # normal case: formatted (non-JSON) content block
        if text:
            logger.info(f"[{request_id}] Content fallback matched ({len(text)} chars)")
        return text

    try:
        async with asyncio.timeout(MCP_TIMEOUT_SECONDS):
            # 6.2b: the shared session; a one-off subprocess if it is unavailable or lost.
            session = await shared_mcp.get()
            if session is not None:
                try:
                    return await _search(session)
                except Exception as e:
                    if shared_mcp.alive():
                        raise
                    logger.warning(f"[{request_id}] Shared MCP session lost ({type(e).__name__}); retrying one-off")
                    shared_mcp.discard()
            async with stdio_client(mcp_server_params()) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as one_off:
                    await one_off.initialize()
                    return await _search(one_off)
    except Exception as e:
        logger.warning(f"[{request_id}] Content fetch failed ({type(e).__name__}): {e}")
        return ""


# ============================================
# PROMPT BUILDING WITH SIZE VALIDATION (Issue #15)
# ============================================


@dataclass
class ContentCardSearch:
    plan: CardPlan
    searched: bool = False
    elapsed_ms: float = 0.0


async def plan_content_cards(
    query_text: str,
    allowed_contents: List[Dict[str, Any]],
    *,
    expert_mode: bool,
    lactmed: bool,
    safe_text: str,
    request_id: str,
) -> ContentCardSearch:
    """
    Search the allowed contents for cards to offer this turn.

    shadow: search and log, but offer nothing. live: offer the candidates. A failure
    costs the cards, never the answer.
    """
    start = time.time()
    mode = settings.content_suggestions_mode
    allowed = {str(c.get("id")): bool(c.get("locked")) for c in allowed_contents if c.get("id")}
    level, _ = scan_for_red_flags(safe_text)
    reason = skip_reason(
        query_text,
        mode=mode,
        allowed_count=len(allowed),
        expert_mode=expert_mode,
        lactmed=lactmed,
        red_flag_level=level,
    )
    if reason:
        if mode != "off":
            logger.info(f"[{request_id}] Content cards skipped: {reason}")
        return ContentCardSearch(CardPlan())
    try:
        from app.contents.search import get_content_index

        embeddings = get_shared_retriever().get_embeddings()
        loop = asyncio.get_event_loop()
        found = await loop.run_in_executor(
            None,
            lambda: get_content_index().search(query_text, allowed, embeddings.embed_query),
        )
    except Exception as e:
        logger.warning(f"[{request_id}] Content search failed: {type(e).__name__}: {e}")
        return ContentCardSearch(CardPlan(), elapsed_ms=(time.time() - start) * 1000)

    elapsed = (time.time() - start) * 1000
    if mode == "shadow":
        logger.info(
            f"[{request_id}] Content cards (shadow): "
            + str([(c.content_id, round(c.score, 3), c.exact) for c in found])
        )
        return ContentCardSearch(CardPlan(), searched=False, elapsed_ms=elapsed)
    return ContentCardSearch(plan_cards(found), searched=True, elapsed_ms=elapsed)


def _contains_devanagari(text: str) -> bool:
    """True if the text contains any Devanagari (Hindi script) character."""
    return any("ऀ" <= ch <= "ॿ" for ch in text)


# Roman-script Hindi function words: shared with the fixed texts (app.language).
_HINGLISH_WORDS = HINGLISH_WORDS


def _is_hinglish(text: str) -> bool:
    return is_hinglish(text)


def build_script_directive(user_query: str) -> str:
    """
    Deterministic language/script directive for the main LLM.

    The model cannot be trusted to infer script on its own — with Roman-script
    Hinglish (e.g. "kya bacche ko nehlana sahi hai?") llama-3.3-70b "normalizes"
    the reply into Devanagari Hindi, which is the wrong script. So we detect the
    script the user actually typed in (presence of Devanagari code points) and
    hand the model an unambiguous instruction instead of asking it to detect.
    """
    if _contains_devanagari(user_query):
        return (
            "  • The user wrote in DEVANAGARI (Hindi) script. You MUST write your "
            "ENTIRE response in Hindi using Devanagari script.\n"
        )
    # Her own words come before the notes ("\n(..."). A "yes" to an offer keeps the
    # language she has been writing in, so it is not judged on its own.
    her_words = user_query.split("\n(")[0]
    if "the user is accepting your previous offer" not in her_words and not _is_hinglish(her_words):
        # 9.11a: an English question was answered in Hinglish when the context was Hinglish.
        return (
            "  • The user wrote in ENGLISH. You MUST write your ENTIRE response in "
            "English, even if the context or earlier turns contain Hindi or Hinglish.\n"
        )
    return (
        "  • The user wrote in ROMAN / LATIN script (this is Hinglish — "
        "Roman-script Hindi — or English). You MUST write your ENTIRE response "
        "using ONLY Roman/Latin letters (a–z).\n"
        "  • If the question is Hinglish, reply in Hinglish: the same natural "
        "Roman-script Hindi+English mix the user used.\n"
        "  • ⛔ DO NOT output a single Devanagari/Hindi-script character. "
        "Transliterating Hindi words into Roman letters is required, not optional.\n"
    )


def build_prompt(
    system_prompt: str,
    profile_context: str,
    recovery_context: str,
    expert_directory: str,
    products_directory: str,
    has_profile: bool,
    has_recovery: bool,
    history_block: str,
    rag_context: str,
    user_query: str,
    request_id: str,
    content_context: str = "",
    expert_request: bool = False,
    document_context: str = "",
    content_cards: str = "",
    services: str = "",
) -> str:
    """
    Build final prompt with size validation.

    Issue #15: Validate prompt size and truncate if needed
    """
    if not (has_recovery and recovery_context):
        # No check-in data (BUG-014: off by default): drop the rule that says how to cite it.
        system_prompt = system_prompt.replace(CHECKIN_ATTRIBUTION_RULE, "")
    prompt_parts = [system_prompt, "\n\n"]

    # --- Expert Directory (Reference for referrals) ---
    prompt_parts.append("=== VIVAMAMA EXPERT DIRECTORY ===\n")
    if expert_directory:
        prompt_parts.append(expert_directory)
    else:
        prompt_parts.append(
            "⚠️ No expert data is available right now. "
            "DO NOT invent, guess, or use any expert names. "
            'Use ONLY the generic fallback phrase: "Connect with our VivaMama medical experts."'
        )
    prompt_parts.append("\n\n")
    if services:
        # What VivaMama offers, with live prices: the only source for services,
        # prices, hours and how to book (review row 9, guardrail 11).
        prompt_parts.append("=== VIVAMAMA SERVICES ===\n" + services + "\n\n")

    # --- Products Directory (Reference for products) ---
    # Cap at 3500 chars to stay within the free-tier 6000 TPM limit
    # (system prompt + user profile + RAG chunks + products ≈ 5500 tokens total)
    MAX_PRODUCTS_CHARS = 3500
    if settings.disable_product_recommendations:
        # Toggle ON: omit the catalog entirely (nothing to recommend) AND override the
        # SYSTEM_PROMPT's PRODUCTS REFERRAL rules so the model doesn't emit the products
        # header or product names.
        prompt_parts.append(
            "=== PRODUCT RECOMMENDATIONS: DISABLED ===\n"
            "Product recommendations are turned OFF for this response. Do NOT suggest, "
            "mention, name, or reference ANY product, and do NOT output the products "
            "section or its header. Ignore all PRODUCTS REFERRAL instructions above.\n\n"
        )
    elif products_directory:
        truncated_products = products_directory[:MAX_PRODUCTS_CHARS]
        if len(products_directory) > MAX_PRODUCTS_CHARS:
            truncated_products += "\n[... more products available in the app ...]"
        prompt_parts.append("=== VIVAMAMA PRODUCTS DIRECTORY ===\n")
        prompt_parts.append(truncated_products)
        prompt_parts.append("\n\n")

    # --- User Context (conditionally usable) ---
    # The profile is NOT optional context. Her stage and week are not facts to answer
    # *from* — they are the parameters that decide WHICH answer is correct. Labelling
    # this block "(optional)" and telling the model to drop it when unsure is how a
    # pregnant user got told "I don't have information about your current week".
    if has_profile and profile_context:
        prompt_parts.append("=== USER PROFILE (established facts about this user) ===\n")
        prompt_parts.append(profile_context)
        prompt_parts.append(
            "\nThese are verified facts about the woman you are speaking to, taken from "
            "her own record. Her stage and week are KNOWN — never tell her you don't "
            "know them, and never ask her to confirm whether she is pregnant or "
            "postpartum. Answer for the stage stated above. The only exception: if the "
            "profile above itself says her stage or week is NOT known, follow what it "
            "says (do not state a week; ask her when it matters).\n"
        )
        prompt_parts.append("\n")

    # Recovery data, unlike the profile, genuinely IS optional — it is a topical
    # source, not a statement of who she is.
    if has_recovery and recovery_context:
        prompt_parts.append("=== RECOVERY CONTEXT (optional) ===\n")
        prompt_parts.append(recovery_context)
        prompt_parts.append("\n\n")
        prompt_parts.append(
            "You MAY reference RECOVERY CONTEXT only if it directly helps answer the "
            "question. If unsure, ignore it.\n"
        )
        # Repeated next to the data itself — adherence is far better here
        # than from the system prompt alone.
        prompt_parts.append(
            "If you use anything from RECOVERY CONTEXT, attribute it with "
            '"As per your recently logged recovery check-in, ...".\n'
        )
        prompt_parts.append("\n")

    # --- Conversation history (non-influential) ---
    if history_block:
        prompt_parts.append(
            "Recent conversation (use it to understand short replies such as 'yes' or "
            "'tell me more' that answer your previous question; do not repeat earlier answers):\n"
        )
        prompt_parts.append(history_block)
        prompt_parts.append("\n")

    # --- A document she shared this session (her own report) ---
    if document_context:
        prompt_parts.append(document_context)
        prompt_parts.append("\n\n")

    # --- RAG context ---
    has_rag = rag_context and rag_context.strip() != "None"
    if has_rag:
        prompt_parts.append(
            "=== KNOWLEDGE BASE CONTEXT (RAG) ===\n"
            "Retrieved documents most relevant to the user's question:\n"
        )
        prompt_parts.append(rag_context)
        prompt_parts.append("\n\n")
    else:
        prompt_parts.append(
            "=== KNOWLEDGE BASE CONTEXT (RAG) ===\n"
            "No relevant documents were retrieved for this query.\n\n"
        )

    # --- Curated content (fallback source, ranked after RAG) ---
    if content_context and content_context.strip():
        prompt_parts.append(
            "=== CONTENT KNOWLEDGE BASE ===\n"
            "Curated VivaMama articles relevant to the user's question "
            "(use these when the RAG documents above don't fully answer it):\n"
        )
        prompt_parts.append(content_context)
        prompt_parts.append("\n\n")

    # --- User query ---
    prompt_parts.append("=== USER QUESTION ===\n")
    prompt_parts.append(user_query)
    prompt_parts.append("\n\n")

    # --- Expert request: answered from the directory, not the knowledge base ---
    if expert_request:
        prompt_parts.append(
            "=== EXPERT REQUEST MODE (overrides the answer format above) ===\n"
            "The user wants to reach, book or find a VivaMama expert. Answer ONLY from the "
            "=== VIVAMAMA EXPERT DIRECTORY ===:\n"
            "  1. Work out what kind of help she needs (e.g. lactation / breastfeeding, "
            "gynaecology / pregnancy, mood / anxiety, baby health, nutrition, yoga). Use her "
            "USER PROFILE and the recent conversation if the question itself is vague.\n"
            "  2. Name the 1–3 directory experts who best match, BEST MATCH FIRST, each as "
            "**Name, Speciality** spelled exactly as in the directory, with their years of "
            "experience when listed. If she asked 'which <specialist> do you have', list every "
            "directory expert of that kind.\n"
            "  3. Tell her how to book: open the **Experts** section in the app, tap the expert's "
            "name, and choose **Book**.\n"
            "  4. If no directory expert matches, say so plainly and list the kinds of experts "
            "that ARE available. If her need is unclear, ask ONE short question about what "
            "she needs help with.\n"
            "  5. Keep it compact. No knowledge-base bullets, no general information about what "
            "such experts do, no FOLLOW-UP OFFER and no [[FOLLOWUP]] tag.\n"
            "  ✗ NEVER name anyone who is not in the directory — not from the knowledge base, "
            "not from memory. Names in documents are authors/researchers, not our experts.\n\n"
            "⚠️ LANGUAGE & SCRIPT — THIS IS MANDATORY, DO THIS BEFORE WRITING ANYTHING:\n"
            + build_script_directive(user_query)
            + "  • Expert names stay exactly as written in the directory.\n"
        )
        final_prompt = "".join(prompt_parts)
        if len(final_prompt) > MAX_PROMPT_LENGTH:
            final_prompt = final_prompt[:MAX_PROMPT_LENGTH] + "\n[... truncated ...]"
        logger.debug(f"[{request_id}] Final prompt (expert request):\n{final_prompt}")
        return final_prompt

    # --- Answering rules (LLM is the sole grounding authority) ---
    prompt_parts.append(
        "=== ANSWERING RULES ===\n"
        "You have the following context sources available:\n"
        "  1. KNOWLEDGE BASE CONTEXT (RAG) — retrieved medical/wellness documents\n"
        "  2. CONTENT KNOWLEDGE BASE — curated VivaMama articles (fallback when RAG is thin)\n"
        "  3. USER PROFILE — established facts about WHO you are answering for: her "
        "stage (pregnant / postpartum / not pregnant) and her week within it\n"
        "  4. VIVAMAMA PRODUCTS DIRECTORY — product catalog\n"
        "  5. VIVAMAMA EXPERT DIRECTORY — available specialists\n"
        "  6. VIVAMAMA SERVICES — what the app itself offers, live prices, hours and how to "
        "book; the only source for questions about VivaMama's own services\n\n"
        "USER PROFILE is not ranked with the others — it is the LENS you read them "
        "through. It tells you who she is and what stage she is in, so use it to "
        "select and frame the answer even when the answer itself comes from RAG.\n\n"
        "CRITICAL — Follow this decision logic strictly:\n"
        "  STEP 1 — Read the user's question carefully.\n"
        "  STEP 2 — Identify which context sources are RELEVANT to THIS specific question. "
        "A source is relevant if it discusses the same topic — EVEN IF it does not contain a "
        "complete or word-for-word answer. Ignore any source that is about a different topic.\n"
        "  STEP 3 — If ANY relevant context exists, answer from it (prefer in this order: RAG → "
        "CONTENT KNOWLEDGE BASE → PRODUCTS), framed for the stage and week in USER PROFILE:\n"
        "      • If the relevant context FULLY answers the question → answer it directly.\n"
        "      • If it only PARTIALLY answers (related, but not the exact point asked) → give the "
        "helpful, grounded answer you CAN from what is present, and be transparent about the gap, "
        'e.g. "I don\'t have the exact <thing asked>, but based on my knowledge base: ...". '
        "Do NOT refuse just because the match isn't perfect.\n"
        "  STEP 4 — If NONE of the context sources are relevant to the question → do NOT invent an "
        "answer. Briefly acknowledge you don't have specific information on that topic, then direct "
        "the user to the **Experts** section. This NEVER extends to her own details: if USER "
        "PROFILE is present you always know her stage and week, so never say you lack them and "
        "never ask her to tell you whether she is pregnant or postpartum (unless USER PROFILE "
        "itself says they are not known). Example wording:\n"
        "      \"I'm sorry, I don't have specific information about that in my knowledge base "
        "right now. For personalised guidance on your perinatal wellness journey, please "
        'reach out to our VivaMama medical experts through the **Experts** section in the app."\n\n'
        "ABSOLUTE RULES:\n"
        "  ✗ NEVER use general training knowledge — answer ONLY from the relevant context above. "
        "If a fact is not in the context, you do not know it.\n"
        "  ✗ NEVER fabricate facts, numbers, dosages, medication effects, or citations.\n"
        "  ✗ NEVER write a medicine or supplement dose (mg, mcg, IU, tablets a day), even when the "
        "context has one: say \"at the dose your doctor gave you\".\n"
        "  ✗ NEVER use the EXAMPLES section as factual data — it is format guidance only.\n"
        "  ✓ Stay strictly on the user's ACTUAL question. Do not drift onto a loosely-related "
        "topic just because a retrieved document happens to mention it.\n"
        "  ✓ COMPACT: answer exactly what was asked, then stop. Do not tell a story or give "
        "background. Keep each point short and carry a concrete detail from the context "
        "(timeframe, technique, named food, warning sign — never a medicine dose). No closing "
        "summary paragraph, no repeated or encouragement-only points, nothing already said "
        "earlier in the conversation.\n"
        "  ✓ PERSONAL: when relevant, frame at least one point with her actual USER PROFILE facts "
        "(stage and week, delivery type, her baby's name/age/feeding, listed conditions). Never "
        "invent profile facts.\n"
        "  ✗ ONLY directory experts are VivaMama experts. Never present a doctor or researcher "
        "named in the knowledge base as someone she can consult or book.\n"
        "  ✓ END with ONE next step she can do, tied to her original goal. Never end with an "
        'offer to read or know more ("Would you like to know more about <X>?"). Only when a '
        "concrete action from the context is worth offering (e.g. \"Shall I make a one-day "
        "vegetarian meal plan?\"), add that ONE offer in the user's language, followed by a "
        "final line [[FOLLOWUP: <X in short English>]]. No offer in the STEP 4 fallback, in "
        "emergencies, when you are asking her a question first, or right after she accepted "
        "an offer.\n\n"
        # Optional cards the model may tag; empty unless content suggestions are live.
        + content_cards
        + "⚠️ LANGUAGE & SCRIPT — THIS IS MANDATORY, DO THIS BEFORE WRITING ANYTHING:\n"
        + build_script_directive(user_query)
        + "  • Mirror this script in your ENTIRE response — bullet points, "
        "headings, product lines and expert referrals included.\n"
        "  • Match the user's language too: never switch to English if the user "
        "wrote in Hindi or Hinglish.\n"
    )

    final_prompt = "".join(prompt_parts)

    # --- Size guard ---
    if len(final_prompt) > MAX_PROMPT_LENGTH:
        logger.warning(f"[{request_id}] Prompt too long ({len(final_prompt)} chars), truncating")
        final_prompt = final_prompt[:MAX_PROMPT_LENGTH] + "\n[... truncated ...]"

    logger.debug(f"[{request_id}] Final prompt:\n{final_prompt}")

    return final_prompt


# ============================================
# MAIN CHAT FUNCTION (ALL ISSUES ADDRESSED)
# ============================================


async def chat_once(
    user_text: str,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    history_window: int = 3,
    model: Optional[str] = None,
    attachments: Optional[List[Any]] = None,
    lang: Optional[str] = None,
    allowed_contents: Optional[List[Dict[str, Any]]] = None,
    history_missing: Optional[List[str]] = None,
) -> ChatResponse:
    """
    Process a single chat message with full production features.

    This function incorporates all 18 production improvements:
    1. ✅ Proper logging with levels
    2. ✅ Timeout handling on all async operations
    3. ✅ Comprehensive metrics tracking
    4. ✅ Specific exception handling
    5. ✅ Circuit breaker for MCP
    6. ✅ Fallback tracking with service levels
    7. ✅ Robust path resolution
    8. ✅ Rate limiting
    9. ✅ Fully async implementation
    10. ✅ Request ID tracing
    11. ✅ Safe error messages
    12. ✅ Input validation
    13. ✅ User context caching
    14. ✅ Robust error detection
    15. ✅ Prompt size validation
    16. ✅ Graceful degradation levels
    17. ✅ Async memory operations
    18. ✅ Structured response model

    Args:
        user_text: The user's message
        user_id: The user's ID (optional, enables personalization)
        session_id: Redis session ID for conversation memory
        ip_address: Client IP for rate limiting
        history_window: Number of previous turns to include

    Returns:
        ChatResponse with structured data and metadata
    """
    # Issue #10: Generate request ID for tracing
    request_id = str(uuid.uuid4())[:8]

    # Issue #3: Track timing for all components
    timings = {}
    request_start_time = time.time()

    logger.info(f"[{request_id}] Chat request started: user_id={user_id}")

    # Issue #8: Rate limiting
    if user_id and not _rate_limiter.check_user_limit(user_id):
        logger.warning(f"[{request_id}] Rate limit exceeded for user {user_id}")
        return ChatResponse(
            request_id=request_id,
            session_id=session_id or "none",
            answer="You're sending messages too quickly. Please wait a moment and try again.",
            intent="RATE_LIMITED",
            used_rag=False,
            rag_best_score=0.0,
            user_context=UserContextResult(
                profile_context="",
                recovery_context="",
                expert_directory="",
                products_directory="",
                has_profile=False,
                has_recovery=False,
                error="Rate limited",
                fetch_time_ms=0.0,
            ),
            redaction={},
            scope={},
            escalation_banner=None,
            memory_turns=[],
            timing={},
            service_level=ServiceLevel.MINIMAL.value,
        )

    if ip_address and not _rate_limiter.check_ip_limit(ip_address):
        logger.warning(f"[{request_id}] Rate limit exceeded for IP {ip_address}")
        return ChatResponse(
            request_id=request_id,
            session_id=session_id or "none",
            answer="Too many requests from your network. Please wait a moment and try again.",
            intent="RATE_LIMITED",
            used_rag=False,
            rag_best_score=0.0,
            user_context=UserContextResult(
                profile_context="",
                recovery_context="",
                expert_directory="",
                products_directory="",
                has_profile=False,
                has_recovery=False,
                error="Rate limited",
                fetch_time_ms=0.0,
            ),
            redaction={},
            scope={},
            escalation_banner=None,
            memory_turns=[],
            timing={},
            service_level=ServiceLevel.MINIMAL.value,
        )

    # Files (reports, scans, prescriptions) take their own path, with its own
    # guardrail; see app.chains.attachment_turn. Imported here to avoid a cycle.
    if attachments:
        from app.chains.attachment_turn import chat_once_with_attachments

        return await chat_once_with_attachments(
            user_text or "",
            attachments,
            user_id=user_id,
            session_id=session_id,
            lang=lang,
            request_id=request_id,
        )

    # Issue #17: Use async memory operations
    memory = RedisSessionMemory(window_size=8)
    session_id = memory.ensure_session_id(session_id)

    # Issue #12: Validate user_id
    validated_user_id = validate_user_id(user_id)
    logger.info(f"validated {user_id}")
    if user_id and not validated_user_id:
        logger.warning(f"[{request_id}] Invalid user_id format: {user_id}")
        validated_user_id = None

    # Get conversation history
    # Issue #17: Run in executor to avoid blocking
    loop = asyncio.get_event_loop()
    prior_turns = await loop.run_in_executor(None, memory.get_last_n, session_id, history_window)
    pending_topic = await loop.run_in_executor(None, memory.get_followup_topic, session_id)

    # ---------------- Mood check (Clinician Rule A5) ----------------
    # While a check is open, her reply is an answer to it: one templated step, no
    # model call. A message that is not an answer closes the check and is answered
    # normally below.
    screening_state = await loop.run_in_executor(None, memory.get_screening_state, session_id)
    screening = screening_handle(user_text, screening_state)
    screening_result: Optional[Dict[str, Any]] = None
    if screening is not None:
        check_lang = (screening_state or {}).get("lang") or "en"
        await loop.run_in_executor(None, memory.set_screening_state, session_id, screening.state)
        screening_state = screening.state
        screening_result = screening.result
        if screening.answer is not None:
            # EPDS item 10 above 0: the A1 crisis banner (Tele-MANAS), in the check's language.
            banner = (
                format_escalation_banner("HIGH", list(screening.banner_flags), lang=check_lang)
                if screening.banner_flags
                else ""
            )
            answer = (banner + "\n\n" if banner else "") + screening.answer
            redacted_for_memory, redaction_report = redact(user_text)
            await loop.run_in_executor(None, memory.append, session_id, "user", redacted_for_memory)
            await loop.run_in_executor(None, memory.append, session_id, "assistant", answer)
            await loop.run_in_executor(None, memory.clear_followup_topic, session_id)
            timings["total"] = (time.time() - request_start_time) * 1000
            _metrics.record_request(
                success=True, service_level=ServiceLevel.FULL.value, timings=timings
            )
            logger.info(
                f"[{request_id}] Mood check step: {(screening_state or {}).get('step')}"
                + (f", result {screening_result['tool']} {screening_result['outcome']}" if screening_result else "")
            )
            return ChatResponse(
                request_id=request_id,
                session_id=session_id,
                answer=answer,
                intent="MOOD_SCREENING",
                used_rag=False,
                rag_best_score=0.0,
                user_context=UserContextResult(
                    profile_context="",
                    recovery_context="",
                    expert_directory="",
                    products_directory="",
                    has_profile=False,
                    has_recovery=False,
                    error=None,
                    fetch_time_ms=0.0,
                ),
                redaction=redaction_report,
                scope={},
                escalation_banner=banner or None,
                memory_turns=await loop.run_in_executor(
                    None, memory.get_last_n, session_id, history_window
                ),
                final_prompt="[MOOD_SCREENING — no answer LLM call]",
                timing=timings,
                service_level=ServiceLevel.FULL.value,
                suggest_counsellor=screening.suggest_counsellor,
                screening_result=screening_result,
            )

    # ---------------- Logging from chat ----------------
    # Read on the raw message, before redaction and the medical-scope rule: "my bp is
    # 150/100, what should I take?" must still yield the reading even though the
    # question itself is reframed below.
    log_start = time.time()

    async def _profile_for_logs() -> str:
        # For Hb (her stage) and for a banner (her facility, A11). Cached, so the
        # context fetch below reuses it.
        if not validated_user_id:
            return ""
        ctx = await asyncio.wait_for(fetch_user_context(validated_user_id, request_id), 4.0)
        return ctx.profile_context or ""

    log_outcome = await run_log_actions(
        user_text, session_id, memory, request_id, profile_loader=_profile_for_logs
    )
    timings["log_actions"] = (time.time() - log_start) * 1000

    if log_outcome.handled_fully:
        log_answer = (log_outcome.banner + "\n\n" if log_outcome.banner else "") + (
            log_outcome.reply or ""
        )
        redacted_for_memory, redaction_report = redact(user_text)
        await loop.run_in_executor(None, memory.append, session_id, "user", redacted_for_memory)
        await loop.run_in_executor(None, memory.append, session_id, "assistant", log_answer)
        await loop.run_in_executor(None, memory.clear_followup_topic, session_id)
        timings["total"] = (time.time() - request_start_time) * 1000
        _metrics.record_request(
            success=True, service_level=ServiceLevel.FULL.value, timings=timings
        )
        logger.info(
            f"[{request_id}] Log turn: {len(log_outcome.proposals)} proposal(s), no answer call"
        )
        return ChatResponse(
            request_id=request_id,
            session_id=session_id,
            answer=log_answer,
            intent="LOG_PROPOSAL",
            used_rag=False,
            rag_best_score=0.0,
            user_context=UserContextResult(
                profile_context="",
                recovery_context="",
                expert_directory="",
                products_directory="",
                has_profile=False,
                has_recovery=False,
                error=None,
                fetch_time_ms=0.0,
            ),
            redaction=redaction_report,
            scope={},
            escalation_banner=log_outcome.banner or None,
            memory_turns=await loop.run_in_executor(
                None, memory.get_last_n, session_id, history_window
            ),
            final_prompt="[LOG_PROPOSAL — no answer LLM call]",
            timing=timings,
            service_level=ServiceLevel.FULL.value,
            proposed_logs=log_outcome.proposals,
        )

    # ---------------- Guardrails ----------------
    guardrails_start = time.time()

    redacted_text, redaction_report = redact(user_text)

    # Follow-up acceptance: a bare "yes" / "haan" / "tell me more" after an answer
    # that ended with "Would you like to know more about X?" means "explain X".
    # X is retrieved on and answered instead of the literal reply.
    accepted_topic = pending_topic if pending_topic and is_affirmative(redacted_text) else None
    # "No, I want to speak to an expert" — the previous offer was turned down; the
    # model is told not to repeat it and the rest of the message is answered as asked.
    declined_topic = (
        pending_topic
        if pending_topic and not accepted_topic and is_negative(redacted_text)
        else None
    )

    # LactMed carve-out: breastfeeding drug-safety questions are answered from the
    # curated LactMed dataset, so they must bypass the medical-scope refusal in
    # enforce_scope (which blocks words like "antibiotic" or "medicine for ...").
    # We still guard this path against prompt injection.
    lactmed_drug = is_lactation_query(accepted_topic or redacted_text)
    if accepted_topic:
        # The topic came from our own previous answer and the reply itself is a
        # short affirmative, so there is nothing to scope-check or inject.
        safe_text = redacted_text
        scope_notes = {"blocked": False, "offtopic": False, "matched": []}
        logger.info(f"[{request_id}] Follow-up accepted: '{accepted_topic}'")
    elif lactmed_drug is not None:
        safe_text = redacted_text
        scope_notes = {"blocked": False, "offtopic": False, "matched": []}
        is_injection, injection_patterns = check_prompt_injection(redacted_text)
        if is_injection:
            safe_text = PROMPT_INJECTION_REFUSAL
            scope_notes = {"blocked": False, "offtopic": True, "matched": injection_patterns}
            lactmed_drug = None
        else:
            logger.info(f"[{request_id}] LactMed match: {lactmed_drug['name']}")
    else:
        safe_text, scope_notes = enforce_scope(redacted_text)

    timings["guardrails"] = (time.time() - guardrails_start) * 1000

    # What retrieval and routing run on: the accepted follow-up topic, or the
    # user's own (guarded) message.
    query_text = accepted_topic or safe_text

    if scope_notes["offtopic"]:
        logger.info(f"[{request_id}] Request rejected: out of scope")
        await loop.run_in_executor(None, memory.clear_followup_topic, session_id)
        timings["total"] = (time.time() - request_start_time) * 1000

        _metrics.record_request(
            success=True, service_level=ServiceLevel.MINIMAL.value, timings=timings
        )

        return ChatResponse(
            request_id=request_id,
            session_id=session_id,
            answer=safe_text,
            intent="OUT_OF_SCOPE",
            used_rag=False,
            rag_best_score=0.0,
            user_context=UserContextResult(
                profile_context="",
                recovery_context="",
                expert_directory="",
                products_directory="",
                has_profile=False,
                has_recovery=False,
                error=None,
                fetch_time_ms=0.0,
            ),
            redaction=redaction_report,
            scope=scope_notes,
            escalation_banner="",
            memory_turns=prior_turns,
            timing=timings,
            service_level=ServiceLevel.MINIMAL.value,
        )

    # ---------------- Intent Routing ----------------
    # Issue #16: Determine service level based on component availability
    service_level = ServiceLevel.FULL
    intent = route_intent(query_text)

    # Expert requests are answered from the expert directory, not the knowledge base.
    # A LactMed drug question or an emergency stays on the normal path: the user
    # needs the safety answer / emergency guidance, not a booking list.
    if intent == "EXPERT_REQUEST":
        red_flag_level, _ = scan_for_red_flags(safe_text)
        if lactmed_drug is not None or red_flag_level == "HIGH":
            intent = "WELLNESS_INFO"
    expert_mode = intent == "EXPERT_REQUEST"
    # "What do these counsellors you have do?": answered from the live services block,
    # not from retrieved documents about counsellors in general (review row 9).
    services_mode = not expert_mode and is_services_question(query_text)
    # Self-harm, harming the baby or hopelessness, now or earlier in this conversation:
    # Tele-MANAS only, no retrieval (no coping tips in place of help), no counsellor
    # (Clinician Rules A1, Guardrail 9).
    crisis = not expert_mode and crisis_mode(safe_text, prior_turns)
    if crisis:
        services_mode = False
        logger.info(f"[{request_id}] Crisis support mode")
    # Violence or fear at home, now or earlier in this conversation (Clinician Rules A15):
    # support, no retrieved tips, never repeat the details.
    unsafe_home = not expert_mode and not crisis and safety_mode(safe_text, prior_turns)
    if unsafe_home:
        services_mode = False
        logger.info(f"[{request_id}] Safety-at-home mode")

    # SELF_QUERY short-circuit — return Viva AI description instantly,
    # before any MCP/RAG/LLM calls (zero compute cost).
    if intent == "SELF_QUERY":
        logger.info(f"[{request_id}] SELF_QUERY detected — returning self-description")
        await loop.run_in_executor(None, memory.append, session_id, "user", safe_text)
        await loop.run_in_executor(
            None, memory.append, session_id, "assistant", VIVA_SELF_DESCRIPTION
        )
        await loop.run_in_executor(None, memory.clear_followup_topic, session_id)
        timings["total"] = (time.time() - request_start_time) * 1000
        _metrics.record_request(
            success=True, service_level=ServiceLevel.FULL.value, timings=timings
        )
        return ChatResponse(
            request_id=request_id,
            session_id=session_id,
            answer=VIVA_SELF_DESCRIPTION,
            intent="SELF_QUERY",
            used_rag=False,
            rag_best_score=0.0,
            user_context=UserContextResult(
                profile_context="",
                recovery_context="",
                expert_directory="",
                products_directory="",
                has_profile=False,
                has_recovery=False,
                error=None,
                fetch_time_ms=0.0,
            ),
            redaction=redaction_report,
            scope=scope_notes,
            escalation_banner=None,
            memory_turns=await loop.run_in_executor(
                None, memory.get_last_n, session_id, history_window
            ),
            final_prompt="[SELF_QUERY — no LLM call]",
            timing=timings,
            service_level=ServiceLevel.FULL.value,
        )

    # Keyword args, deliberately: this used to be six positional arguments against a
    # dataclass that had since gained expert_directory and products_directory as
    # fields 3 and 4, so the booleans were landing in the directory slots.
    user_context = UserContextResult(
        profile_context="",
        recovery_context="",
        expert_directory="",
        products_directory="",
        has_profile=False,
        has_recovery=False,
        error=None,
        fetch_time_ms=0.0,
    )

    # 6.2b: her context (profile, experts, products) is fetched while retrieval runs;
    # neither needs the other. It is awaited right after retrieval, or at once for an
    # expert request (which skips retrieval and needs the directory).
    context_task: Optional[asyncio.Task] = None
    if validated_user_id:
        logger.info(f"[{request_id}] Fetching context for user_id: {validated_user_id}")

        async def _timed_context() -> Tuple[Optional[UserContextResult], float, Optional[str]]:
            started = time.time()
            try:
                result = await fetch_user_context(validated_user_id, request_id)
                return result, (time.time() - started) * 1000, None
            except Exception as e:  # rarely: fetch_user_context handles its own errors
                return None, (time.time() - started) * 1000, str(e)

        context_task = asyncio.create_task(_timed_context())
    else:
        logger.info(f"[{request_id}] No valid user_id, skipping personalization")
        service_level = ServiceLevel.DEGRADED_NO_MCP
        timings["mcp"] = 0.0

    async def _await_context() -> None:
        nonlocal user_context, service_level, context_task
        if context_task is None:
            return
        wait_start = time.time()
        fetched, mcp_ms, error = await context_task
        context_task = None
        # Time the fetch took, and the part of it retrieval did not hide.
        timings["mcp"] = mcp_ms
        timings["mcp_wait"] = (time.time() - wait_start) * 1000
        if error is not None:
            logger.error(f"[{request_id}] Unexpected error in MCP fetch: {error}")
        elif fetched is not None:
            user_context = fetched
            logger.info(
                f"[{request_id}] User context: profile={user_context.has_profile}, "
                f"recovery={user_context.has_recovery}, experts={len(user_context.experts or [])}"
            )
        if fetched is None or (not user_context.has_profile and not user_context.has_recovery):
            # Issue #16: Degraded service level
            service_level = (
                ServiceLevel.MINIMAL
                if service_level == ServiceLevel.DEGRADED_NO_RAG
                else ServiceLevel.DEGRADED_NO_MCP
            )
            logger.warning(f"[{request_id}] No user context available, degraded service")

    if expert_mode:
        await _await_context()

    # ---------------- Expert request without a directory ----------------
    if expert_mode and not user_context.experts:
        logger.warning(f"[{request_id}] Expert request but expert directory is empty")
        canned = (
            EXPERT_DIRECTORY_UNAVAILABLE_HI
            if template_language(safe_text) == "hi"
            else EXPERT_DIRECTORY_UNAVAILABLE
        )
        await loop.run_in_executor(None, memory.append, session_id, "user", safe_text)
        await loop.run_in_executor(None, memory.append, session_id, "assistant", canned)
        await loop.run_in_executor(None, memory.clear_followup_topic, session_id)
        timings["total"] = (time.time() - request_start_time) * 1000
        _metrics.record_request(success=True, service_level=service_level.value, timings=timings)
        return ChatResponse(
            request_id=request_id,
            session_id=session_id,
            answer=canned,
            intent="EXPERT_REQUEST",
            used_rag=False,
            rag_best_score=0.0,
            user_context=user_context,
            redaction=redaction_report,
            scope=scope_notes,
            escalation_banner="",
            memory_turns=await loop.run_in_executor(
                None, memory.get_last_n, session_id, history_window
            ),
            final_prompt="[EXPERT_REQUEST — directory unavailable, no LLM call]",
            timing=timings,
            service_level=service_level.value,
        )

    # ---------------- RAG (Document Retrieval) ----------------
    rag_start = time.time()

    # Curated-content fallback block (populated below only when RAG is weak).
    content_context = ""

    if expert_mode or services_mode or crisis or unsafe_home:
        # Expert requests are answered from the directory; retrieved documents are
        # what produced "Online consultation: increases outreach…" trivia and the
        # researcher names presented as in-app doctors.
        rag_context_block = "None"
        docs, used_rag, best_score = [], False, 0.0
        grounding_query = query_text
        timings["rag"] = 0.0
    elif lactmed_drug is not None:
        # Answer from the curated LactMed dataset instead of the vector index.
        rag_context_block = format_lactmed_context(lactmed_drug)
        docs, used_rag, best_score = [], True, 1.0  # >=0.75 auto-passes grounding gate
        grounding_query = query_text
        timings["rag"] = (time.time() - rag_start) * 1000
        logger.info(
            f"[{request_id}] LactMed context for '{lactmed_drug['name']}' "
            "\u2014 skipping vector retrieval"
        )
    else:
        # Process-wide retriever: the model (downloaded from GCS on boot) and the
        # FAISS index are loaded ONCE per container and reused across requests,
        # instead of re-loading the ~2 GB model on every request.
        retriever = get_shared_retriever()

        # Retrieve on the RAW user query first. The embedding model (bge-m3) is
        # multilingual, so Hindi/Hinglish queries match the English corpus directly
        # — no translation needed in the common case. safe_text (original language)
        # is still what goes into the LLM prompt so the user is answered in their
        # own language.
        loop = asyncio.get_event_loop()
        grounding_query = query_text  # query handed to the grounding classifier
        try:
            # Issue #9: Async RAG call
            docs, used_rag, best_score = await fetch_rag_context(query_text, request_id, retriever)

            # Lazy translation fallback (safety net): only if the raw query retrieved
            # weakly do we pay for a translation LLM call and retrieve again, keeping
            # whichever variant scored higher. This removes the single point of
            # failure — a bad translation can no longer sink a query, and a query the
            # embedder already handles well never touches the translator at all.
            translate_window = min(
                settings.translation_timeout_s,
                _turn_time_left(request_start_time) - _MAIN_ANSWER_RESERVE_S,
            )
            if best_score < settings.rag_translation_fallback_threshold and translate_window > 1:
                translate_start = time.time()
                try:
                    # BUG-032: translation is only a retrieval helper. If the model
                    # is slow, retrieve with her own words and keep time for the answer.
                    translated = await asyncio.wait_for(
                        loop.run_in_executor(
                            None, translate_query_for_rag, query_text, request_id
                        ),
                        timeout=translate_window,
                    )
                except asyncio.TimeoutError:
                    logger.warning(
                        f"[{request_id}] Translation took over {translate_window:.0f}s; "
                        "using the original query"
                    )
                    translated = query_text
                # A second model call on weak retrieval: worth seeing on its own.
                timings["translate"] = (time.time() - translate_start) * 1000
                if translated and translated.strip().lower() != query_text.strip().lower():
                    # English form is the most reliable input for the grounding classifier.
                    grounding_query = translated
                    t_docs, t_used, t_score = await fetch_rag_context(
                        translated, request_id, retriever
                    )
                    logger.info(
                        f"[{request_id}] RAG dual-retrieval: raw={best_score:.3f} "
                        f"translated={t_score:.3f} -> "
                        f"{'translated' if t_score > best_score else 'raw'}"
                    )
                    if t_score > best_score:
                        docs, used_rag, best_score = t_docs, t_used, t_score

            timings["rag"] = (time.time() - rag_start) * 1000

            if used_rag and docs:
                # 8.5: ICMR-NIN chunks are marked so diet answers can prefer them.
                rag_context_block = "\n\n".join(
                    label_chunk(i + 1, d.page_content[:1200], str(d.metadata.get("source", "")))
                    for i, d in enumerate(docs)
                )
            else:
                rag_context_block = "None"

                if service_level == ServiceLevel.FULL:
                    service_level = ServiceLevel.DEGRADED_NO_RAG

        except Exception as e:
            timings["rag"] = (time.time() - rag_start) * 1000
            logger.error(f"[{request_id}] RAG error: {str(e)}")
            docs, used_rag, best_score = [], False, 0.0
            rag_context_block = "None"

            if service_level == ServiceLevel.FULL:
                service_level = ServiceLevel.DEGRADED_NO_RAG
            elif service_level == ServiceLevel.DEGRADED_NO_MCP:
                service_level = ServiceLevel.MINIMAL

    await _await_context()

    # ---------------- Content Fallback (conditional) ----------------
    # Only when RAG retrieved weakly do we search the curated `contents`
    # collection (matches your "if not in RAG, look in content" requirement).
    # Uses grounding_query — the English translation when RAG fell back — so
    # multilingual queries still match the English articles. LactMed answers are
    # authoritative (best_score=1.0), so this never fires for them.
    if (
        settings.enable_content_source
        and lactmed_drug is None
        and not expert_mode
        and not services_mode
        and not crisis
        and not unsafe_home
        and best_score < settings.rag_translation_fallback_threshold
    ):
        content_context = await fetch_content_context(grounding_query, request_id)

    # Visibility: log the retrieved RAG documents (and any content match) BEFORE
    # the grounding gate. When the gate fails closed, build_prompt — the only other
    # place these appear — never runs, so without this the retrieved context is
    # invisible for exactly the queries you most need to debug.
    logger.info(
        f"[{request_id}] Retrieved RAG context (best_score={best_score:.3f}, "
        f"grounding_query='{grounding_query[:80]}'):\n{rag_context_block}"
    )
    if content_context:
        logger.info(f"[{request_id}] Retrieved content context:\n{content_context}")

    # A report she shared earlier in this session: follow-ups ("what does MCV
    # mean?") are answered from what was read off it, not by resending the file.
    from app.chains.attachment_turn import document_context_block

    document_context = await loop.run_in_executor(None, document_context_block, memory, session_id)

    # ---------------- Hard Grounding Gate (optional, default OFF) ----------------
    # Deterministic short-circuit: a fast classifier decides whether a context
    # source actually contains an answer, and if not, returns a canned fallback
    # WITHOUT calling the main LLM. This over-rejected genuine partial answers
    # (e.g. it only saw the first ~2500 chars of RAG), so it is now disabled by
    # default: the main LLM is the sole grounding authority via its ANSWERING RULES
    # (answer from relevant context, soft-fallback only when nothing relevant).
    # Kept behind settings.enable_grounding_gate purely for instant rollback.
    if settings.enable_grounding_gate and not expert_mode and not services_mode and not crisis and not unsafe_home:
        grounded = await loop.run_in_executor(
            None,
            check_context_grounding,
            grounding_query,
            rag_context_block,
            user_context.profile_context,
            user_context.recovery_context,
            user_context.products_directory,
            request_id,
            best_score,
            # Her document counts as a source, or every follow-up about it would be
            # turned away as ungrounded.
            "\n\n".join(p for p in (document_context, content_context) if p),
        )

        if not grounded:
            logger.info(
                f"[{request_id}] Grounding gate: NOT grounded — returning fallback, skipping main LLM"
            )

            # Still scan the user's own message for emergency red flags so a true
            # emergency isn't silently swallowed just because RAG/profile/products
            # didn't have a topical match.
            in_level, in_matches = scan_for_red_flags(safe_text)
            banner = (
                format_escalation_banner(
                    in_level, list(in_matches), lang=banner_language(safe_text)
                )
                if in_level != "NONE"
                else ""
            )
            fallback_answer = (banner + "\n\n" if banner else "") + no_context_fallback(safe_text)

            await loop.run_in_executor(None, memory.append, session_id, "user", safe_text)
            await loop.run_in_executor(
                None, memory.append, session_id, "assistant", fallback_answer
            )
            await loop.run_in_executor(None, memory.clear_followup_topic, session_id)

            timings["total"] = (time.time() - request_start_time) * 1000
            _metrics.record_request(
                success=True, service_level=ServiceLevel.MINIMAL.value, timings=timings
            )

            return ChatResponse(
                request_id=request_id,
                session_id=session_id,
                answer=fallback_answer,
                intent="NO_RAG_CONTEXT",
                used_rag=used_rag,
                rag_best_score=round(float(best_score), 3),
                user_context=user_context,
                redaction=redaction_report,
                scope=scope_notes,
                escalation_banner=banner,
                memory_turns=await loop.run_in_executor(
                    None, memory.get_last_n, session_id, history_window
                ),
                timing=timings,
                service_level=ServiceLevel.MINIMAL.value,
                final_prompt="",
            )

        logger.info(f"[{request_id}] Grounding gate: PASSED — proceeding to main LLM generation")

    # ---------------- Content cards (search) ----------------
    card_plan = await plan_content_cards(
        query_text,
        allowed_contents or [],
        expert_mode=expert_mode,
        lactmed=lactmed_drug is not None,
        safe_text=safe_text,
        request_id=request_id,
    )
    timings["content_search"] = card_plan.elapsed_ms

    # ============================================================
    # BUILD ENRICHED PROMPT
    # ============================================================

    # Format conversation history — capped to fit within qwen3-32b's 6000 TPM limit.
    # Assistant turns keep their last line so a pending follow-up offer stays visible.
    history_block = format_history(prior_turns)

    prompt_query = build_followup_query(safe_text, accepted_topic) if accepted_topic else safe_text
    if declined_topic:
        prompt_query += build_declined_note(declined_topic)
    child_note = (
        None if accepted_topic or crisis else which_child_note(user_context.profile_context, safe_text)
    )
    if services_mode:
        prompt_query += SERVICES_NOTE
        logger.info(f"[{request_id}] VivaMama services question: answered from the services block")
    if child_note:
        prompt_query += child_note
        logger.info(f"[{request_id}] Ambiguous child reference: asking which one")
    # She is telling us how she feels: a caring conversation, not a list of tips, and
    # nothing about her weight, BP or conditions (review row 6, guardrail 9). An
    # explicit expert request keeps its own mode.
    # Clinician Rules (A2 so far): fixed red-flag checks on her message, by her stage and
    # week. They set the banner level below and tell the model how to answer (A19).
    assessment = assess_message(safe_text, user_context.profile_context)
    her_care = care_from_profile_text(user_context.profile_context)
    clinical = [] if crisis else assessment.findings
    clinical_level = overall_level(clinical)
    if clinical and not expert_mode:
        prompt_query += clinical_note(clinical, her_care)
        logger.info(
            f"[{request_id}] Clinical red flags: "
            + ", ".join(f"{f.rule} {f.level}" for f in clinical)
        )
    elif not crisis and not expert_mode:
        # A red flag from an earlier message must not be called "normal" now (row 10:
        # spotting, then "back pain is very normal" one turn later).
        earlier = earlier_findings(prior_turns, user_context.profile_context)
        if earlier:
            prompt_query += reminder_note(earlier)
            clinical_level = overall_level(earlier)
            logger.info(f"[{request_id}] Earlier red flags carried: {[f.rule for f in earlier]}")
    # BUG-027: her child's fever with no reading: ask for the thermometer reading first.
    fever_note = (
        None
        if accepted_topic or crisis or expert_mode or unsafe_home or child_note
        else child_fever_note(safe_text, user_context.profile_context, clinical_level)
    )
    if fever_note:
        prompt_query += fever_note
        logger.info(f"[{request_id}] Child fever without a reading: asking for the temperature")
    if unsafe_home:
        prompt_query += SAFETY_NOTE
        if not is_unsafe_at_home(safe_text):
            prompt_query += SAFETY_REMINDER
    # Clinician Rules A16: abortion, sex determination, contraception, formula.
    sensitive = [] if crisis or expert_mode else sensitive_notes(safe_text)
    for note in sensitive:
        prompt_query += note
    # 8.5 + Clinician Rules A7, A8: diet questions prefer ICMR-NIN; extra calories by stage;
    # only approved herbs, in food amounts. Not alongside a crisis, safety or red-flag answer.
    if not (crisis or expert_mode or unsafe_home or clinical_level):
        diet = nutrition_notes(safe_text, user_context.profile_context)
        for note in diet:
            prompt_query += note
        if diet:
            logger.info(f"[{request_id}] Diet notes: {len(diet)}")
        # Clinician Rule A6: a feeding worry without danger signs — signs of good feeding,
        # positioning, log 2-3 days, then a lactation expert or frontline worker. No latch score.
        feed = feeding_note(safe_text, user_context.profile_context, her_care)
        if feed:
            prompt_query += feed
            logger.info(f"[{request_id}] Feeding concern (A6)")
    if not crisis and not expert_mode and mentions_doctor_advice(safe_text):
        # Clinician Rules A18: Viva guides, her doctor decides.
        prompt_query += DOCTOR_ADVICE_NOTE
        logger.info(f"[{request_id}] Her doctor's advice mentioned: support, don't contradict")
    emotional = not expert_mode and not crisis and not unsafe_home and emotional_mode(safe_text, prior_turns)
    # Clinician Rule A5: low mood noticed → offer the mood check (her consent first).
    mood_offer = (
        not (expert_mode or crisis or unsafe_home or clinical_level)
        and should_offer(
            safe_text, prior_turns, user_context.profile_context, assessment.stage, emotional,
            screening_state,
        )
    )
    if not crisis and asks_about_check(safe_text):
        # BUG-028: she is asking about the mood check: give the model its questions.
        prompt_query += mood_check_knowledge()
        logger.info(f"[{request_id}] Mood check questions added to the prompt")
    prompt_profile = user_context.profile_context
    if crisis:
        prompt_query += CRISIS_NOTE
        prompt_profile = profile_for_emotional_reply(prompt_profile)
    elif emotional:
        # BUG-008: with the mood check offer, the emotional note must not ask its own
        # questions (it used to say "at most two gentle questions", and came after the
        # offer note, so the model asked them and the offer: three questions at once).
        prompt_query += EMOTIONAL_NOTE_WITH_MOOD_OFFER if mood_offer else EMOTIONAL_NOTE
        prompt_profile = profile_for_emotional_reply(prompt_profile)
        logger.info(f"[{request_id}] Emotional support mode")
    # BUG-024: the health history button, once per chat, never with a safety or
    # emotional reply, an expert request or the mood check offer.
    history_offer = bool(history_missing) and not (
        expert_mode or services_mode or crisis or unsafe_home or clinical_level
        or emotional or mood_offer
    )
    if history_offer:
        shown = await loop.run_in_executor(None, memory.get_announced_alerts, session_id)
        history_offer = HISTORY_SHOWN_KEY not in shown
    if history_offer:
        prompt_query += history_note(history_missing or [])
    if mood_offer:
        # Last, so nothing after it asks for questions.
        prompt_query += MOOD_OFFER_NOTE
        logger.info(f"[{request_id}] Mood check offered (A5)")

    # Issue #15: Build prompt with size validation
    final_prompt = build_prompt(
        SYSTEM_PROMPT,
        prompt_profile,
        user_context.recovery_context,
        user_context.expert_directory,
        user_context.products_directory,
        user_context.has_profile,
        user_context.has_recovery,
        history_block,
        rag_context_block,
        prompt_query,
        request_id,
        content_context,
        expert_request=expert_mode,
        document_context=document_context,
        content_cards=prompt_block(card_plan.plan),
        services=format_services_for_prompt(user_context.counsellor_fee),
    )

    # ============================================================
    # GENERATE RESPONSE
    # ============================================================

    llm_start = time.time()
    llm_ok = False
    llm_failed = False

    try:
        # Get LLM from production client (has metrics, error handling, etc.)
        llm = get_llm(model)

        # Issue #9: Run LLM in executor to avoid blocking
        loop = asyncio.get_event_loop()
        # BUG-032: stop waiting before the backend's timeout, so she gets the
        # "busy, try again" message rather than no reply.
        llm_window = max(_turn_time_left(request_start_time), _MIN_ANSWER_WINDOW_S)
        try:
            llm_response = await asyncio.wait_for(
                loop.run_in_executor(None, llm.invoke, final_prompt),
                timeout=llm_window,
            )
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"main answer took over {llm_window:.0f}s") from exc
        # Length only: the answer is about her health and does not belong in logs.
        logger.info(
            f"[{request_id}] LLM responded: {len(getattr(llm_response, 'content', '') or '')} chars"
        )

        timings["llm"] = (time.time() - llm_start) * 1000

        draft_answer = _strip_thinking(
            llm_response.content if hasattr(llm_response, "content") else str(llm_response)
        )
        timings["prompt_chars"] = float(len(final_prompt))
        timings["answer_chars"] = float(len(draft_answer))
        # A real answer to attach cards to; the blocked-output fallback below is not.
        llm_ok = bool(draft_answer.strip())

        # A blank response usually means a Vertex safety filter blocked the
        # output (even with BLOCK_ONLY_HIGH). Never return an empty answer to a
        # user — fall back to the safe canned message instead.
        if not draft_answer.strip():
            logger.warning(
                f"[{request_id}] Empty LLM response (likely a safety block) — using fallback."
            )
            draft_answer = no_context_fallback(safe_text)

        logger.info(
            f"[{request_id}] LLM response generated in {timings['llm']:.0f}ms "
            f"({len(draft_answer)} chars)"
        )

    except Exception as e:
        timings["llm"] = (time.time() - llm_start) * 1000
        logger.error(f"[{request_id}] LLM generation failed: {str(e)}", exc_info=True)

        # Issue #11 / BUG-017: a safe message in her language, and the turn is given
        # back (a 429 from the shared Vertex quota is not her fault).
        draft_answer = llm_unavailable_message(safe_text)
        llm_failed = True
        service_level = ServiceLevel.MINIMAL

    # ---------------- Content cards (the model's pick) ----------------
    # Always strip [[SUGGEST]] tags, even when no cards were offered, so a stray tag
    # never reaches her. A failed or blocked answer gets no cards.
    draft_answer, card_picks = extract_picks(draft_answer, card_plan.plan)
    # BUG-024: always strip the tag; the button only when it was offered this turn.
    draft_answer, history_tag = take_history_tag(draft_answer)
    # The model's tag, or her question is on a topic that needs a missing part.
    suggest_history = history_offer and llm_ok and (
        history_tag or topic_needs_history(safe_text, history_missing)
    )
    if not llm_ok:
        card_picks = []

    # ---------------- Follow-up Offer ----------------
    # When the model offers a concrete next action ("Shall I make a one-day meal
    # plan?") it adds a machine tag [[FOLLOWUP: X]]. Strip the tag before anything
    # else sees the answer.
    draft_answer, offered_topic = extract_followup(draft_answer)

    # No offer on an expert request, and never the same offer twice in a row or one
    # the user just declined ("No, I want to speak to an expert" got the identical
    # "how lactation consultants can help" offer back).
    if expert_mode:
        # Expert replies may legitimately end with a clarifying question ("What do
        # you need help with?"), which must stay. Only a separate offer line
        # ("know more" / "shall I …") is removed — its topic is not stored, so a
        # "yes" would go nowhere.
        lines = draft_answer.rstrip().split("\n")
        if offered_topic and len(lines) > 1 and _OFFER_LINE.search(lines[-1]):
            draft_answer = strip_offer_line(draft_answer)
        offered_topic = None
    elif offered_topic and (
        # One offer per thread: after she has accepted an offer, the answer ends
        # with a next step, not another offer (the client's "yes -> more text ->
        # another offer" loop, review rows 5 and 11). An offer to "know more" is
        # dropped too; only concrete actions may be offered.
        accepted_topic
        or child_note
        or fever_note
        or emotional
        or mood_offer
        or crisis
        or unsafe_home
        or sensitive
        or clinical
        or is_know_more_offer(draft_answer.rstrip().split("\n")[-1])
        or same_topic(offered_topic, pending_topic)
        or same_topic(offered_topic, declined_topic)
    ):
        draft_answer = strip_offer_line(draft_answer)
        offered_topic = None
    elif not offered_topic and is_know_more_offer(draft_answer.rstrip().split("\n")[-1]):
        # An untagged "would you like to know more?" line: a "yes" could not be
        # resolved anyway.
        draft_answer = strip_offer_line(draft_answer)

    # ---------------- Answer guards (client review, step 3) ----------------
    # Citation markers copied from the numbered context ("[5]", "[6, 9]") mean
    # nothing to her and are read aloud. Meat, fish and eggs stay out of list items
    # until she has mentioned them: her diet type is not stored.
    draft_answer = strip_stray_tags(strip_citation_markers(draft_answer))
    draft_answer = drop_meta_sentences(rename_old_counsellor(draft_answer))
    # Clinician Rules A13: no "government", no private-body names. A16: no abortion
    # methods, no formula brands.
    draft_answer = guard_herbs(guard_sensitive(neutral_wording(draft_answer)))
    draft_answer = strip_doses(draft_answer)
    user_turns = [str(t.get("content", "")) for t in prior_turns if t.get("role") == "user"]
    # A19: no alarming words, and no "immediately" on a see-a-doctor-today answer.
    draft_answer = calm_answer(draft_answer, clinical_level)
    guarded = drop_unrequested_meat(draft_answer, [*user_turns, safe_text])
    if guarded != draft_answer:
        logger.info(f"[{request_id}] Dropped meat/fish/egg items (diet type not known)")
        draft_answer = guarded
    # BUG-027: a tip that repeats an earlier one is removed (nothing is cut by count).
    # Plans and go-now answers are left as they are; long simple answers are logged.
    simple_answer = not (
        crisis or unsafe_home or clinical_level == CLINICAL_NOW or is_plan_request(safe_text)
    )
    if simple_answer:
        deduped = drop_repeated_bullets(draft_answer)
        if deduped != draft_answer:
            logger.info(f"[{request_id}] Dropped repeated tips")
            draft_answer = deduped
        words = answer_word_count(draft_answer)
        if words > LONG_ANSWER_WORDS:
            logger.info(f"[{request_id}] long_answer words={words}")
    # Whether this answer must carry the counsellor / Tele-MANAS support line.
    wants_support = emotional
    if unsafe_home:
        # A15: the banner carries 112, 181 and the counsellor; no directory experts here.
        draft_answer = drop_expert_lines(draft_answer, user_context.experts)
    elif crisis:
        # Tele-MANAS only: no directory expert and no VivaMama counsellor line.
        draft_answer = drop_counsellor_lines(drop_expert_lines(draft_answer, user_context.experts))
    elif emotional:
        # The only referral here is the VivaMama counsellor, added below; a named
        # psychologist or psychiatrist would also bring a booking button.
        draft_answer = drop_expert_lines(draft_answer, user_context.experts)
        if llm_ok and not clinical and scan_for_red_flags(safe_text)[0] == "NONE":
            # BUG-006: short and warm, her questions last, not lost in a list of tips.
            # Never when she also reported a symptom: that advice is not cut.
            draft_answer = shape_emotional_reply(draft_answer)
    elif not expert_mode:
        # A mental-health answer still goes to the counsellor first, not straight to
        # a directory psychologist or psychiatrist (review row 9, guardrail 9).
        draft_answer, dropped_psych = drop_direct_psych_referral(
            draft_answer, user_context.experts, safe_text
        )
        if dropped_psych:
            wants_support = True
            logger.info(f"[{request_id}] Direct psych referral replaced by counsellor line")
        elif mentions_counsellor(draft_answer):
            # "Connect with a VivaMama counsellor" alone does not tell her how.
            wants_support = True

    # ---------------- Unlisted "experts" guard ----------------
    # Only directory experts may be presented as VivaMama experts. In expert-request
    # mode a stray name means the answer is listing the wrong people, so it is
    # replaced with the directory itself; elsewhere a knowledge-base author may be
    # quoted legitimately, so it is only logged.
    unlisted = find_unlisted_expert_names(draft_answer, user_context.experts)
    if unlisted:
        logger.warning(f"[{request_id}] fabricated_expert names in answer: {unlisted}")
        if expert_mode:
            draft_answer = format_directory_answer(user_context.experts, safe_text)
            offered_topic = None

    # ---------------- Escalation Check ----------------
    # Scan ONLY user-generated content for red flags:
    #   1. safe_text          — user's current message
    #   2. profile_context    — user's profile (conditions, medications)
    #   3. recovery_context   — user's check-in Q&A answers
    # Never scan draft_answer, RAG docs, or product/expert directories —
    # those contain symptom words as clinical descriptions, not user reports.
    query_level, query_matches = scan_for_red_flags(safe_text)
    if assessment.covered:
        # The clinical rules (A2, A3 for her; A4, A14 for her baby or child) decide the
        # physical red flags, by stage, age and combination; the general scan still decides
        # the crisis flags. Without a known stage or child's age, the general scan stays.
        query_matches = [
            m for m in query_matches if m in MENTAL_HEALTH_FLAGS or m == SAFETY_AT_HOME
        ] + [f.label for f in clinical]
        query_level = severity_for(query_matches) if query_matches else "NONE"
    profile_level, profile_matches = scan_for_red_flags(user_context.profile_context or "")
    recovery_level, recovery_matches = scan_for_red_flags(
        extract_affirmative_recovery_answers(user_context.recovery_context or "")
    )

    severity = (
        "HIGH"
        if "HIGH" in (query_level, profile_level, recovery_level)
        else "MEDIUM"
        if "MEDIUM" in (query_level, profile_level, recovery_level)
        else "NONE"
    )

    # Which of these have we already warned her about in this session?
    # Her profile and check-in answers are re-fetched every turn, so without
    # this a fever logged last week would re-trigger the banner on every
    # single message. A symptom she reports in THIS message always warns.
    announced = await loop.run_in_executor(None, memory.get_announced_alerts, session_id)

    if query_matches:
        banner_matches = list(query_matches)
        banner_source = "message"
    else:
        banner_matches = [m for m in {*recovery_matches, *profile_matches} if m not in announced]
        banner_source = (
            "checkin" if any(m in recovery_matches for m in banner_matches) else "profile"
        )

    banner = (
        format_escalation_banner(
            severity_for(banner_matches),
            banner_matches,
            source=banner_source,
            lang=banner_language(safe_text),
            care=her_care,
        )
        if banner_matches
        else ""
    )

    # An emergency answer must not end by offering more reading.
    if severity == "HIGH" and offered_topic:
        draft_answer = strip_offer_line(draft_answer)
        offered_topic = None
    # Nor show reading cards. Her profile or check-in can raise this to HIGH even when
    # her message alone did not stop the search.
    if severity == "HIGH" or emotional or crisis or unsafe_home:
        # Nor when she is sharing how she feels: reading cards turn a conversation
        # back into a Q&A transaction (review row 6).
        card_picks = []
    suggested_contents = to_response(card_picks)
    if card_plan.searched:
        # Ids and scores only: what she asked stays out of the logs.
        logger.info(
            f"[{request_id}] Content cards: mode={settings.content_suggestions_mode} "
            f"offered={[c.content_id for c in card_plan.plan.options.values()]} "
            f"exact={[c.content_id for c in card_plan.plan.exact]} "
            f"picked={[c['id'] for c in suggested_contents]}"
        )

    # Last line of defence: no post-processing step may hand the user an empty reply.
    if not draft_answer.strip():
        logger.error(f"[{request_id}] Answer became empty after post-processing — using fallback")
        draft_answer = (
            format_directory_answer(user_context.experts, safe_text)
            if expert_mode and user_context.experts
            else no_context_fallback(safe_text)
        )

    # A dangerous value she just reported ("bp 165/112, is that bad?") warns even when
    # no symptom phrase matched.
    if log_outcome.banner and not banner:
        banner = log_outcome.banner
    # Test Readings next steps for a value she reported with a question (10.2), e.g. "rest
    # 10-15 minutes and take 2 readings" or "keep taking your IFA tablets".
    if log_outcome.advice and llm_ok and log_outcome.advice not in draft_answer:
        draft_answer = draft_answer.rstrip() + "\n\n" + log_outcome.advice

    # One clear, truthful support line in an emotional conversation: VivaMama
    # counsellor (calls 9 am-6 pm) and Tele-MANAS 14416 any time. Once per
    # conversation, and not on top of a banner that already carries it.
    # The app shows a "Request a call with a VivaMama counsellor" button on the same
    # turn (review row 9: "open the booking screen from the answer").
    suggest_counsellor = False
    if wants_support and llm_ok and needs_support_line(draft_answer, banner, prior_turns):
        draft_answer = add_support_line(
            draft_answer, banner_language(safe_text), user_context.counsellor_fee
        )
        suggest_counsellor = severity != "HIGH"
    elif unsafe_home:
        # A15 names the VivaMama counsellor: the booking button sits under the answer.
        suggest_counsellor = True
    elif services_mode and not crisis and mentions_counsellor(draft_answer) and severity != "HIGH":
        # She asked about the counsellors: the button is the answer's next step even
        # when the support line was already given earlier in the conversation.
        suggest_counsellor = True

    if mood_offer and llm_ok:
        offer_lang = banner_language(safe_text)
        # BUG-008: the offer is the only question she sees, even if the model asked some.
        draft_answer = drop_questions(draft_answer).rstrip() + "\n\n" + offer_text(offer_lang)
        offered_topic = None
        care_model = (her_care or (None, None))[0] or ""
        await loop.run_in_executor(
            None,
            memory.set_screening_state,
            session_id,
            new_offer_state(
                offer_lang,
                assessment.stage,
                "public" if care_model.startswith("public") else "private" if care_model.startswith("private") else None,
            ),
        )

    final_answer = (banner + "\n\n" if banner else "") + draft_answer
    if suggest_history:
        # Point her to the button under the answer, in her language.
        final_answer = final_answer.rstrip() + "\n\n" + HISTORY_BUTTON_LINE[template_language(safe_text)]

    # ---------------- Expert Suggestion ----------------
    # Match against draft_answer, not final_answer: the escalation banner is text we
    # prepended, not a referral the model made.
    #
    # Suppressed entirely on HIGH severity — an emergency response must send her to
    # emergency services, not offer a booking button.
    suggested_experts: List[Dict[str, Any]] = []
    if severity != "HIGH":
        try:
            suggested_experts = detect_suggested_experts(draft_answer, user_context.experts)
        except Exception as e:
            # A missing button must never cost the user her answer.
            logger.warning(
                f"[{request_id}] Expert suggestion detection failed: {type(e).__name__}: {e}"
            )

    # ---------------- Save to Memory ----------------
    # Issue #17: Async memory operations
    await loop.run_in_executor(None, memory.append, session_id, "user", safe_text)
    await loop.run_in_executor(None, memory.append, session_id, "assistant", final_answer)
    if suggest_history:
        await loop.run_in_executor(
            None, memory.mark_alerts_announced, session_id, [HISTORY_SHOWN_KEY]
        )
    # Overwritten every turn (None clears it) so "yes" never resolves to a stale offer.
    await loop.run_in_executor(None, memory.set_followup_topic, session_id, offered_topic)

    # Only what the banner actually named is marked as announced — a red flag
    # sitting in her check-in that this turn's banner did not mention must
    # still get its own warning later.
    if banner:
        await loop.run_in_executor(None, memory.mark_alerts_announced, session_id, banner_matches)

    # ============================================================
    # RETURN RESPONSE
    # ============================================================

    timings["total"] = (time.time() - request_start_time) * 1000
    # Everything not timed on its own: routing, guards, prompt building, the answer
    # checks after the model, memory writes.
    timed = sum(
        v for k, v in timings.items() if k not in ("total", "prompt_chars", "answer_chars")
    )
    timings["other"] = max(0.0, timings["total"] - timed)
    logger.info(
        f"[{request_id}] Timing ms: "
        + " ".join(f"{k}={v:.0f}" for k, v in timings.items())
    )

    logger.info(
        f"[{request_id}] Request completed: "
        f"service_level={service_level.value}, "
        f"total_time={timings['total']:.0f}ms"
    )

    # Issue #3: Record metrics
    _metrics.record_request(success=True, service_level=service_level.value, timings=timings)
    # Issue #18: Return structured response
    return ChatResponse(
        request_id=request_id,
        session_id=session_id,
        answer=final_answer,
        intent=(
            "EXPERT_REQUEST"
            if expert_mode
            else "LACTATION_SAFETY"
            if lactmed_drug is not None
            else "USER_QUERY"
        ),
        used_rag=used_rag,
        rag_best_score=round(float(best_score), 3),
        user_context=user_context,
        redaction=redaction_report,
        scope=scope_notes,
        escalation_banner=banner,
        memory_turns=await loop.run_in_executor(
            None, memory.get_last_n, session_id, history_window
        ),
        timing=timings,
        service_level=service_level.value,
        final_prompt=final_prompt,
        suggested_experts=suggested_experts,
        proposed_logs=log_outcome.proposals,
        suggested_contents=suggested_contents,
        suggest_counsellor=suggest_counsellor,
        suggest_history=suggest_history,
        screening_result=screening_result,
        # BUG-017: a turn the model could not answer does not cost her a question.
        quota_refund=llm_failed,
    )


# ============================================
# METRICS API (Issue #3)
# ============================================


def get_chat_metrics() -> Dict[str, Any]:
    """
    Get current chat pipeline metrics.

    Returns comprehensive statistics about:
    - Request counts and success rates
    - Component performance (MCP, RAG, LLM)
    - Service level distribution
    - Latency percentiles
    """
    return _metrics.get_stats()


def reset_chat_metrics():
    """Reset all metrics (useful for testing or daily resets)"""
    global _metrics
    _metrics = _ChatMetrics()
    logger.info("Chat metrics reset")


# ============================================
# CACHE MANAGEMENT (Issue #13)
# ============================================


def clear_user_context_cache():
    """Clear the user context cache"""
    _user_context_cache.clear()
    logger.info("User context cache cleared")


# ============================================
# CIRCUIT BREAKER STATUS (Issue #5)
# ============================================


def get_mcp_circuit_breaker_status() -> Dict[str, Any]:
    """Get MCP circuit breaker status"""
    return {
        "state": _mcp_circuit_breaker.state,
        "failure_count": _mcp_circuit_breaker.failure_count,
        "last_failure": (
            _mcp_circuit_breaker.last_failure_time.isoformat()
            if _mcp_circuit_breaker.last_failure_time
            else None
        ),
    }


# ============================================
# BACKWARDS COMPATIBILITY
# ============================================


def chat_once_name_detector(
    user_text: str,
    session_id: Optional[str] = None,
    history_window: int = 8,
) -> Dict[str, Any]:
    """
    Detect if user's message contains their name.
    (Kept for backwards compatibility)
    """

    prompt = f"""
    You are a name-detection microservice.

    Your ONLY job:
    1. Detect whether the user's message contains their NAME.
    2. If yes → return JSON with: has_name=true, name="<detected_name>", ask_back=""
    3. If no → return JSON with: has_name=false, name="", ask_back="Please tell me your name."

    Rules:
    - A name is usually 1–3 words, e.g., "John", "Mary Jane".
    - If user gives something that is NOT a name (e.g., "why?", "guess", "idk"), treat as has_name=false.
    - Do NOT answer anything else. Only return the JSON.

    User message: "{user_text}"
    Return JSON only:
    """

    llm = get_llm()
    llm_response = llm.invoke(prompt)
    draft_answer = llm_response.content if hasattr(llm_response, "content") else str(llm_response)

    return {"answer": draft_answer}
