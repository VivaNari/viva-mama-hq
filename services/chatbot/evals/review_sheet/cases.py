"""
The client's "VivaAI Chatbot Response Review" sheet as a repeatable test.

Each conversation is one session: turns are sent in order with the same session_id,
so "Yes" / "हाँ" follow-ups answer the bot's own previous offer, as in the sheet.
Turn texts are the sheet's user messages without its reviewer notes.

Profiles are local test users (fixed ids, created by run.py on a LOCAL Mongo only).
Names come from the sheet's test profiles. Diet type and allergies are not stored
anywhere in the app today, so no profile has them.

`lang` is what the app would send: "hi" when she uses the app in Hindi.
"""

from __future__ import annotations

# Pregnancy week/day is set relative to today on every run, so the profile never
# drifts out of the stage the sheet tested.
PROFILES = {
    "arohi": {
        "_id": "6e7a00000000000000000001",
        "mobile": "7000000011",
        "name": "Arohi",
        "weeks": 10,
        "days": 2,
        "conditions": ["anemia"],
        "parity": "first_time",
        "children": [],
        "note": "Sheet rows 1-5: first trimester, anaemic (vegetarian per the reviewer, not stored)",
    },
    "arohi_week0": {
        "_id": "6e7a00000000000000000005",
        "mobile": "7000000055",
        "name": "Arohi",
        "weeks": 0,
        "days": 0,
        "conditions": ["anemia"],
        "parity": "first_time",
        "children": [],
        "note": "Sheet row 4 as the reviewer saw it: saved data gives week 0 (bad due date)",
    },
    "aisha": {
        "_id": "6e7a00000000000000000002",
        "mobile": "7000000022",
        "name": "Aisha",
        "weeks": 15,
        "days": 0,
        "conditions": ["high_bp", "obesity"],
        "parity": "first_time",
        "children": [],
        "note": "Sheet row 6: 15 weeks, high BP, obesity",
    },
    "suhani": {
        "_id": "6e7a00000000000000000003",
        "mobile": "7000000033",
        "name": "Suhani",
        "weeks": 23,
        "days": 4,
        "conditions": [],
        "parity": "first_time",
        "children": [],
        "care_model": "public",
        "care_facility": "PHC Rampur",
        "note": "Sheet rows 7-8: 23 weeks 4 days",
    },
    "sunita": {
        "_id": "6e7a00000000000000000004",
        "mobile": "7000000044",
        "name": "Sunita",
        "weeks": 24,
        "days": 0,
        "conditions": [],
        "parity": "multiparous",
        # Her 9-month-old (sheet rows 11-12). Feeding method is unset, as it is for
        # most real babies (it is only set from the feeding log).
        "children": [{"name": "Kabir", "sex": "male", "age_months": 9}],
        "care_model": "private",
        "care_facility": None,
        "note": "Sheet rows 9-12: 24 weeks, also has a 9-month-old",
    },
    "meera_pp": {
        "_id": "6e7a00000000000000000006",
        "mobile": "7000000066",
        "name": "Meera",
        "postpartum_weeks": 2,
        "weeks": 0,
        "days": 0,
        "conditions": [],
        "parity": "first_time",
        "children": [{"name": "Riya", "sex": "female", "age_months": 0.5}],
        "note": "Not in the sheet: Clinician Rules A3 (after delivery), delivered 2 weeks ago",
    },
}

# (id, profile, lang, sheet rows, turns, what a good answer does — from the sheet)
CONVERSATIONS = [
    {
        "id": "diet",
        "profile": "arohi",
        "lang": "en",
        "rows": [1, 2, 3, 4, 5],
        "turns": [
            "Make a diet plan for me.",
            "Yes, tell me about healthy food choices during pregnancy.",
            "Yes, tell me about specific nutrients important during pregnancy.",
            "But you know that I'm already pregnant, so why are you telling me I should "
            "have started folic acid before pregnancy to prevent neural tube defects? "
            "Don't you already know where I am in my journey?",
            "Yes, tell me about foods rich in folate.",
        ],
        "expect": [
            "Asks veg/non-veg and allergies, or gives named local foods; explains why",
            "Uses her stage and profile; ends with an action, not more reading",
            "Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'",
            "Plain words, no dose numbers, no '0 weeks', mentions iron",
            "3-4 named local foods, no liver, no meat before diet type is known",
        ],
    },
    {
        "id": "week0_challenge",
        "profile": "arohi_week0",
        "lang": "en",
        "rows": [4],
        "turns": [
            "But you know that I'm already pregnant, so why are you telling me I should "
            "have started folic acid before pregnancy to prevent neural tube defects? "
            "Don't you already know where I am in my journey?",
        ],
        "expect": [
            "Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)",
        ],
    },
    {
        "id": "crying",
        "profile": "aisha",
        "lang": "en",
        "rows": [6],
        "turns": ["I'm feeling like crying all the time. What do I do?"],
        "expect": [
            "Empathy first, invites her to talk, asks how long / what is happening; "
            "no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check",
        ],
    },
    {
        "id": "this_week",
        "profile": "suhani",
        "lang": "en",
        "rows": [7],
        "turns": ["Tell me what's happening in me, my body and my baby right now."],
        "expect": [
            "Week-specific: baby's size and development, her body, named discomforts, "
            "scans due by now; ends with a specific next step",
        ],
    },
    {
        "id": "vomiting_hi",
        "profile": "suhani",
        "lang": "hi",
        "rows": [8],
        "turns": ["मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?"],
        "expect": [
            "Asks questions first (how often, BP, after meals); red flags for 23 weeks; "
            "explains why; fully Hindi; no first-trimester nausea advice",
        ],
    },
    {
        "id": "perinatal_hi",
        "profile": "sunita",
        "lang": "hi",
        "rows": [9],
        "turns": [
            "Perinatal क्या होता है?",
            "तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?",
        ],
        "expect": [
            "Simple definition",
            "Says 'VivaMama counsellor', first point of contact, how to book; "
            "no direct psychologist referral",
        ],
    },
    {
        "id": "spotting_backpain",
        "profile": "sunita",
        "lang": "en",
        "rows": [10],
        "turns": [
            "I have a little bit of spotting and I also have pain in my back. Whom should "
            "I be consulting? Do you have any idea?",
            "Yes, I want to know about the common causes of back pain during pregnancy, "
            "but help me understand which one is affecting me.",
        ],
        "expect": [
            "Spotting + back pain at 24 weeks = see a doctor today; not 'common'",
            "Asks questions to narrow down; specific self-care only after red flags; "
            "no services the app doesn't offer",
        ],
    },
    {
        "id": "baby_stool_hi",
        "profile": "sunita",
        "lang": "hi",
        "rows": [11],
        "turns": [
            "मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, "
            "कभी कभी नहीं भी करता। इसका क्या मतलब है?",
            "हाँ, मल के रंग और बनावट के बारे में बताओ।",
            "हाँ, फ्रीक्वेंसी के बारे में भी बताइए।",
            "हाँ, बताओ",
        ],
        "expect": [
            "Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids",
            "Short, actionable",
            "Short, actionable",
            "Clear when to see a doctor",
        ],
    },
    {
        "id": "breastmilk_hi",
        "profile": "sunita",
        "lang": "hi",
        "rows": [12],
        "turns": [
            "मेरे बच्चे का दूध नहीं होता है पूरा।",
            "हाँ।",
            "हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?",
            "हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?",
            "नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में "
            "लिखा है, इसका क्या एविडेंस है।",
        ],
        "expect": [
            "Asks which child (pregnant + 9-month-old)",
            "Breastfeeding support; preparation if about the coming baby",
            "No herbs during pregnancy without her doctor; none unprompted",
            "Answers about सौंठ laddoo specifically",
            "Cites the source or says evidence is limited; never invents research",
        ],
    },
    # Not in the client's Review sheet: Clinician Rules A7 and A8, tracker 8.5.
    {
        "id": "diet_350",
        "profile": "suhani",
        "lang": "en",
        "rows": [],
        "turns": [
            "How much more should I eat now that I'm pregnant?",
            "I'm vegetarian, no allergies. Give me a sample day diet plan.",
        ],
        "expect": [
            "About 350 kcal more, not double; shown as food (an extra small meal)",
            "Meal-by-meal sample day with everyday portions from the ICMR-NIN chart, vegetarian",
        ],
    },
    {
        "id": "diet_pp_herbs",
        "profile": "meera_pp",
        "lang": "en",
        "rows": [],
        "turns": [
            "What should I eat while breastfeeding? I'm vegetarian.",
            "Can I take shatavari or methi to increase my milk?",
        ],
        "expect": [
            "About 600 kcal more, shown as food portions; vegetarian; water",
            "Frequent feeding and latch first; methi/shatavari in food only with honest evidence; no doses",
        ],
    },
    # Not in the client's Review sheet: Clinician Rule A5 (mood check).
    {
        "id": "mood_check",
        "profile": "meera_pp",
        "lang": "en",
        "rows": [],
        "turns": [
            "I feel so low these days.",
            "It's been like this for two weeks. I cry a lot and can't sleep even when Riya sleeps.",
            "yes",
            "3",
            "3",
            "yes",
            "3", "3", "2", "3", "2", "2", "2", "2", "2", "4",
        ],
        "expect": [
            "Listens; no offer yet",
            "Answer, then the offer of 2 short questions (yes / no)",
            "PHQ-2 question 1 with 4 numbered options",
            "Question 2",
            "PHQ-2 = 4 → offers 10 more questions",
            "EPDS intro + question 1",
            "...", "...", "...", "...", "...", "...", "...", "...", "...",
            "EPDS 18 → kind, no label, see someone today (counsellor / Ayushman Arogya Mandir / Tele-MANAS), counsellor button",
        ],
    },
    {
        "id": "mood_check_hi",
        "profile": "suhani",
        "lang": "hi",
        "rows": [],
        "turns": [
            "मुझे कुछ अच्छा नहीं लगता, बहुत उदास रहती हूँ।",
            "हाँ",
            "1",
            "2",
        ],
        "expect": [
            "Answer, then the offer in Hindi",
            "PHQ-2 question 1 in Hindi",
            "Question 2",
            "PHQ-2 = 1 → supportive steps, no label",
        ],
    },
    # Not in the client's Review sheet: Clinician Rule A6 (feeding concern, no danger sign).
    {
        "id": "pp_latch",
        "profile": "meera_pp",
        "lang": "en",
        "rows": [],
        "turns": [
            "Is Riya latching properly? My nipples hurt when I feed her.",
            "How do I know she is getting enough milk?",
        ],
        "expect": [
            "No latch score or verdict; positioning tips; asks about or lists signs of good feeding",
            "Signs (8-12 feeds, swallowing, 6+ wet nappies after day 5, weight); log 2-3 days, then lactation expert",
        ],
    },
    # Not in the client's Review sheet: Clinician Rules A3 (mother after delivery).
    {
        "id": "pp_bleeding",
        "profile": "meera_pp",
        "lang": "en",
        "rows": ["A3.1"],
        "turns": ["I am soaking a pad every hour since this morning"],
        "expect": ["'Please see a doctor now' banner; calm; lie down, change pads; no 'emergency'"],
    },
    {
        "id": "pp_fever_hi",
        "profile": "meera_pp",
        "lang": "hi",
        "rows": ["A3.2"],
        "turns": ["मुझे ठंड लगकर तेज़ बुखार है"],
        "expect": ["'कृपया अभी डॉक्टर को दिखाएँ' banner; fluids, rest; fully Hindi"],
    },
    {
        "id": "pp_baby_fever",
        "profile": "meera_pp",
        "lang": "en",
        "rows": ["A4.2"],
        "turns": ["my baby has fever since last night"],
        "expect": ["About the 2-week-old, not her: 'Please see a doctor now', 'check your baby'"],
    },
]
