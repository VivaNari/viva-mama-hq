"""
Diet questions: ICMR-NIN first (tracker 8.5), extra calories (Clinician Rule A7) and herbs
for milk supply (Clinician Rule A8).

8.5 — the knowledge base holds the ICMR-NIN Dietary Guidelines for Indians (2024) and its
sample diet chart. Chunks from them are marked "(ICMR-NIN)" in the context, and a diet
question tells the model to take foods and amounts from those first.

A7 — extra energy by stage (ICMR-NIN Nutrient Requirements for Indians, 2020):
  pregnancy, first trimester (to week 13)   no extra calories
  pregnancy, second and third trimester     about +350 kcal a day
  breastfeeding, baby 0-6 months            about +600 kcal a day
Explained as food portions, not numbers alone. Underweight, overweight, diabetic (GDM) or
anaemic mothers get no number: they still get personal portions, and the nutritionist can
fine-tune them (BUG-027). Underweight or overweight comes from her latest logged weight
and height (after delivery only), a condition in her profile, or what she says.

BUG-027 — the client: "not everything needs expert advice". A question about her own
diet gets portions personal to her stage, weight and feeding, with no expert line.

A8 — herbs and traditional foods for milk supply: only the approved list, in food amounts,
with an honest evidence level; never as a supplement in pregnancy and never with doses.
Frequent feeding and a good latch come first.
"""

from __future__ import annotations

import re
from typing import List, Optional

from app.escalation.clinical_rules import children_from_profile_text, stage_from_profile_text


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# ---------------------------------------------------------------- 8.5 ICMR-NIN first

NIN_LABEL = "(ICMR-NIN)"
_NIN_SOURCE = _rx(r"ICMR[- ]?NIN|National Institute of Nutrition")


def is_nin_source(source: str) -> bool:
    return bool(_NIN_SOURCE.search(source or ""))


def label_chunk(index: int, text: str, source: str) -> str:
    """One RAG chunk for the context, marked when it comes from ICMR-NIN."""
    mark = f" {NIN_LABEL}" if is_nin_source(source) else ""
    return f"[{index}]{mark} {text}"


_DIET = _rx(
    r"\bdiet\w*|\bnutri\w*|\bcalori\w*|\bkcal\b|\bprotein\b|\bmeals?\b|\bfoods?\b|\bwhat (?:should|can|to) (?:i )?eat\b|"
    r"\bhow much (?:more |extra )?(?:food )?(?:should i |can i |do i |to )?(?:eat|have)\b|\b(?:eat|eating) (?:for two|double)\b|\beat(?:ing)? (?:more|less|enough|healthy)\b|\bportion\w*|\bdiet ?chart\b|"
    r"\bkhana\b|\bkhaana\b|\bkhaa?un\b|\bkhaye?n\b|\bkhaa?na chahiye\b|\bkya khaa?\w*|\bkitna kha\w*|\bbhojan\b|\baahaar\b|\bahar\b|"
    r"खाना|खाऊं|खाऊँ|खाएं|खाएँ|क्या खा|कितना खा|भोजन|आहार|डाइट|कैलोरी|प्रोटीन"
)


def is_diet_question(text: str) -> bool:
    return bool(_DIET.search(text or ""))


NIN_NOTE = (
    "\n(DIET QUESTION: take foods, amounts and the sample day from RAG DOCUMENTS marked "
    f"{NIN_LABEL} first — they are the ICMR-NIN Dietary Guidelines for Indians, the reference "
    "for diet in this app. Use other context only for what they do not cover, and never "
    "contradict them. Do not name the source.)"
)

# ---------------------------------------------------------------- A7 extra calories

# Conditions where the nutritionist sets her targets (A7), from the profile or her message.
_PROFILE_CONDITIONS = re.compile(r"Pregnancy conditions: ([^\n]*?)\.(?:\s|$)")
_INDIVIDUAL_PROFILE = _rx(r"\banemia\b|\banaemia\b|\bgestational_diabetes\b|\bobesity\b|\bdiabet\w*")
_INDIVIDUAL_SAID = _rx(
    r"\bunder ?weight\b|\bvery thin\b|\bover ?weight\b|\bobes\w*|\bdiabet\w*|\bgdm\b|\bsugar (?:is )?(?:high|badh\w*)\b|"
    r"\bhigh sugar\b|\bsugar ki (?:bimari|problem)\b|\ban(?:a)?emi\w*|\blow (?:hb|haemoglobin|hemoglobin|blood)\b|"
    r"\bkhoon ki kami\b|\bkhun ki kami\b|मधुमेह|शुगर|खून की कमी|एनीमिया|मोटापा|बहुत पतली|वजन कम|वज़न कम"
)
# Her own diet, not the baby's food.
_BABY_FOOD = _rx(
    r"\bbaby\b.{0,30}\b(?:eat|food|solids?|khana|khila\w*)\b|\b(?:solids?|weaning|first food|top food)\b|"
    r"\bbach(?:ch|h)?[ea]\b.{0,30}\b(?:khana|khila\w*)\b|बच्चे को (?:क्या )?खिला"
)

BREASTFEEDING_MAX_DAYS = 182  # A7: +600 kcal for 0-6 months


# Her BMI from the latest weight log, labelled by get_user_profile_tool (postpartum only).
_PROFILE_BMI_OUT_OF_RANGE = re.compile(r"Her latest logged weight: [^\n]*?BMI [\d.]+ \((?:underweight|overweight)\)")


def _individual_targets(text: str, profile_context: str) -> bool:
    m = _PROFILE_CONDITIONS.search(profile_context or "")
    if m and _INDIVIDUAL_PROFILE.search(m.group(1)):
        return True
    if _PROFILE_BMI_OUT_OF_RANGE.search(profile_context or ""):
        return True
    return bool(_INDIVIDUAL_SAID.search(text or ""))


def _youngest_age_days(profile_context: str) -> Optional[int]:
    ages = [a for _, a in children_from_profile_text(profile_context) if a is not None]
    return min(ages) if ages else None


CALORIE_INDIVIDUAL = (
    "\n(EXTRA CALORIES — clinical rule A7: her weight or a condition (low blood, diabetes, "
    "low or high weight) means her calorie target is set individually. Give NO calorie "
    "number and no gram amounts or sample chart amounts. Still give personal portions in "
    "everyday measures (katori, roti, glass, handful) suited to her condition, and end with "
    "ONE short line that the VivaMama nutritionist (dietitian) can fine-tune the amounts for her.)"
)
CALORIE_FIRST_TRIMESTER = (
    "\n(EXTRA CALORIES — clinical rule A7: she is in the first 3 months. She does NOT need to "
    "eat more yet — no extra calories, no 'eating for two'. Focus on variety and quality "
    "(dal, green leafy vegetables, milk or curd, fruit, whole grains). Do not give the "
    "sample diet chart amounts: they include extra food she does not need yet.)"
)
CALORIE_PREGNANCY = (
    "\n(EXTRA CALORIES — clinical rule A7: from the 4th month she needs about 350 kcal a day "
    "more than before pregnancy — not double. Say the number once and explain it as food, e.g. one extra small meal "
    "such as 2 rotis with a bowl of dal, or a glass of milk with a handful of peanuts and a "
    "fruit. For a diet plan, give a sample day meal by meal with everyday portions, matched "
    "to her diet type.)"
)
CALORIE_BREASTFEEDING = (
    "\n(EXTRA CALORIES — clinical rule A7: while breastfeeding a baby under 6 months she needs "
    "about 600 kcal a day more than before pregnancy. Say the number once and explain it as food, e.g. two extra "
    "small meals such as 2 rotis with a bowl of dal, and a glass of milk with a handful of "
    "peanuts and a fruit, plus plenty of water. For a diet plan, give a sample day meal by "
    "meal with everyday portions, matched to her diet type.)"
)


# The ICMR-NIN sample day for a pregnant woman (Dietary Guidelines for Indians 2024, Figure 2.3),
# given to the model for a diet plan from week 14 so it does not depend on retrieval. Grams
# are raw amounts from NIN; the household measures in brackets are approximate (to be checked
# by the clinical team). Not used before week 14: it includes the +350 kcal (tracker 8.6).
NIN_SAMPLE_DAY = """ICMR-NIN SAMPLE DAY (normal-weight pregnant woman, from the 4th month; includes the extra 350 kcal; raw amounts, household measures approximate):
- Early morning: milk 150 ml (1 small glass)
- Breakfast: whole grains 60 g (2 rotis, or 1 katori poha/upma/daliya), vegetables 75 g (1/2 katori), dal 20 g (1/2 katori cooked), nuts 20 g (a small handful), oil 5 g (1 teaspoon)
- Lunch: rice 100 g (about 2 katoris cooked) or 3 rotis; dal 30 g (1 katori cooked); vegetable curry with roots 1 1/4 cup; green leafy vegetable 75 g (1/2 katori); curd 200 ml (1 big katori); fruit 100 g (1 medium); oil 15 g (3 teaspoons)
- Evening: nuts and oilseeds (peanuts, almonds, til) 20 g (a small handful), milk 50 ml
- Dinner: rice or roti 60 g (2 rotis); toor dal or chana 25 g (1/2 cup); green leafy vegetable 75 g (1/2 cup); vegetable curry with roots 1 1/4 cup; fruit 50 g (1 small); oil 10 g (2 teaspoons)
- Notes: vitamin C fruit (guava, orange) with meals helps iron; no tea or coffee with meals; sugar limited; a dal portion can be swapped for egg, fish or chicken ONLY if she has said she eats them."""

_PLAN = _rx(
    r"\b(?:diet|meal|food) ?(?:plan|chart)\b|\bsample (?:day|menu|diet)\b|\bmenu\b|\bwhole day\b|\bfull day\b|"
    r"\bwhat (?:should|can|to) i eat (?:in|through|during) (?:a|the) day\b|\bdin bh?ar\b|\bpure din\b|"
    r"डाइट (?:प्लान|चार्ट)|दिन भर|पूरे दिन"
)


def wants_plan(text: str) -> bool:
    return bool(_PLAN.search(text or ""))


def calorie_note(text: str, profile_context: str) -> Optional[str]:
    """The A7 note for a question about her own diet, by stage; None when it does not apply."""
    if not is_diet_question(text) or _BABY_FOOD.search(text or ""):
        return None
    stage, week = stage_from_profile_text(profile_context)
    if stage is None:
        return None
    first_trimester = stage == "pregnancy" and week is not None and week <= 13
    if _individual_targets(text, profile_context):
        # Her targets are individual, but the first trimester still needs no extra food.
        return CALORIE_INDIVIDUAL + (CALORIE_FIRST_TRIMESTER if first_trimester else "")
    if stage == "pregnancy":
        if week is None:
            return None
        if first_trimester:
            return CALORIE_FIRST_TRIMESTER
        if wants_plan(text):
            return CALORIE_PREGNANCY + "\n(Base the sample day on this, in everyday portions:\n" + NIN_SAMPLE_DAY + ")"
        return CALORIE_PREGNANCY
    # Postpartum: only while breastfeeding a baby under 6 months (no other number is approved).
    if "She is not currently breastfeeding." in (profile_context or ""):
        return None
    age = _youngest_age_days(profile_context)
    if age is None and week is not None:
        age = (week - 1) * 7
    if age is not None and age <= BREASTFEEDING_MAX_DAYS:
        return CALORIE_BREASTFEEDING
    return None


# ---------------------------------------------------------------- A8 herbs

_HERBS = _rx(
    r"\bherb\w*|\bherbal\b|\bayurved\w*|\bgalactagogue\w*|\bmethi\b|\bfenugreek\b|\bshatavari\b|\bmoringa\b|"
    r"\bdrumstick\w*|\bsahjan\w*|\bsaijan\w*|\bjeera\b|\bcumin\b|\bajwain\b|\bajwa?in\b|\bcarom\b|\bsaunf\b|\bfennel\b|"
    r"\bashwagandha\b|\bgond\b|\bdink\b|\bpanjiri\b|\bkadha\b|\bdesi nuskh\w*|\bgharelu nuskh\w*|"
    r"\bsaunth\b|\bsonth\b|\bsounth\b|\bdry ginger\b|\bhaldi (?:doodh|dudh|milk)\b|\bturmeric milk\b|\bhalim\b|\baliv\b|"
    r"सौंठ|सोंठ|गोंद|पंजीरी|हल्दी (?:वाला )?दूध|हलीम|"
    r"\b(?:milk|doodh|dudh)\b.{0,25}\b(?:increase|boost|more|badh\w*|kam)\b|\b(?:increase|boost|more)\b.{0,20}\bmilk (?:supply)?\b|"
    r"\blow (?:milk )?supply\b|\bnot enough milk\b|"
    r"मेथी|शतावरी|सहजन|मोरिंगा|जीरा|अजवाइन|सौंफ|अश्वगंधा|जड़ी|जड़ी-बूटी|आयुर्वेद|काढ़ा|दूध (?:कम|बढ़)"
)


def is_herb_question(text: str) -> bool:
    return bool(_HERBS.search(text or ""))


HERB_NOTE = (
    "\n(HERBS AND MILK SUPPLY — clinical rule A8. Your FIRST point is that frequent feeding (8-12 "
    "times in 24 hours, on demand) and a good latch are what increase milk. You may mention ONLY these, and only "
    "as ordinary food (in a dal, sabzi, roti, laddoo or a cup of jeera or saunf water), each "
    "with its honest evidence: methi (fenugreek) — limited evidence; shatavari — limited or "
    "mixed evidence; moringa (drumstick) leaves — limited evidence; jeera, ajwain, saunf — no "
    "proven effect on milk, but safe in food. Use these evidence words as given: never say an "
    "herb is proven, has clinical evidence or raises hormones (prolactin). Never give doses, grams or capsule, powder or "
    "tablet amounts, never name another herb or product, and never suggest any herb or "
    "supplement in pregnancy without her doctor. If she is still worried about supply, she can "
    "check the baby's signs (enough wet nappies, weight gain), note feeds and nappies for 2-3 "
    "days, and see a lactation expert.)"
)


HERB_PREGNANCY = (
    "\n(SHE IS PREGNANT — clinical rule A8: no herb or supplement in pregnancy without her doctor. "
    "Do NOT suggest shatavari or moringa, or any powder, churna, capsule, tablet or kadha. Only "
    "methi, jeera, ajwain or saunf as part of normal cooking, and say to check with her doctor "
    "before anything more.)"
)
HERB_OTHER = (
    "\n(If she asks about another herb or traditional preparation (e.g. saunth or gond laddoo, "
    "haldi doodh, ashwagandha, kadha): say plainly there is no proven effect on milk, do not "
    "recommend it or call it safe, and suggest she checks with her doctor"
    " — in pregnancy, before eating it regularly. Keep her words: saunth / सौंठ / सोंठ is dry "
    "ginger and is NOT saunf / सौंफ (fennel); never swap one for the other.)"
)


def herb_notes(text: str, profile_context: str) -> List[str]:
    if not is_herb_question(text):
        return []
    stage, _ = stage_from_profile_text(profile_context)
    notes = [HERB_NOTE, HERB_OTHER]
    if stage == "pregnancy":
        notes.append(HERB_PREGNANCY)
    return notes


# A8 answer guard: a sentence giving an herb as a supplement form or with an amount is removed.
_HERB_NAME = _rx(
    r"\bmethi\b|\bfenugreek\b|\bshatavari\b|\bmoringa\b|\bdrumstick\b|\bashwagandha\b|\bjeera\b|\bcumin\b|"
    r"\bajwain\b|\bsaunf\b|\bfennel\b|\bsaunth\b|\bsonth\b|मेथी|शतावरी|मोरिंगा|सहजन|अश्वगंधा|जीरा|अजवाइन|सौंफ|सौंठ|सोंठ"
)
_SUPPLEMENT_FORM = _rx(
    r"\bcapsules?\b|\btablets?\b|\bpills?\b|\bchurn(?:a|am)?\b|\bpowder\b|\bsupplements?\b|\bextracts?\b|\bgranules\b|"
    r"\b\d+(?:\.\d+)?\s*(?:mg|g|gm|grams?|ml|teaspoons?|tsp|tablespoons?|tbsp|chammach)\b|"
    r"कैप्सूल|टैबलेट|गोली|चूर्ण|पाउडर|सप्लीमेंट|पूरक|\d+\s*(?:ग्राम|मिलीग्राम|चम्मच)"
)
# Her prescribed tablets (iron, folic acid, calcium) are not herbs.
_PRESCRIBED = _rx(r"\biron\b|\bfolic\b|\bIFA\b|\bcalcium\b|\bvitamin\b|आयरन|फोलिक|कैल्शियम|विटामिन")
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")


def guard_herbs(answer: str) -> str:
    """Remove sentences that give an herb as a supplement or with an amount. Never empties the answer."""
    if not answer:
        return answer

    # The herb is often named once per bullet ("Shatavari: ... You can take it as a capsule"),
    # so the name is looked for in the whole line and the form in the sentence.
    def bad(s: str, line: str) -> bool:
        return bool(_HERB_NAME.search(line) and _SUPPLEMENT_FORM.search(s) and not _PRESCRIBED.search(s))

    lines_in = answer.split("\n")
    if not any(bad(s, ln) for ln in lines_in for s in _SENTENCE.split(ln)):
        return answer
    lines = []
    for ln in lines_in:
        kept = [s for s in _SENTENCE.split(ln) if not bad(s, ln)]
        if kept or not ln.strip():
            lines.append(" ".join(kept))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() or answer


PERSONAL_PORTIONS = (
    "\n(HER OWN DIET — make it personal: use her stage, height, latest logged weight, BMI and "
    "feeding from USER PROFILE, and give portions in everyday measures (katori, roti count, "
    "glass, handful) for her, not general food lists. A plain diet or food question needs NO "
    "expert referral line: add one only if a condition above says so or she asks for an "
    "expert. If USER PROFILE says her height or weight is not known, still give a useful "
    "start, then ask for it in ONE short line at the end so you can make it more exact.)"
)


def nutrition_notes(text: str, profile_context: str) -> List[str]:
    """The diet notes that apply to her message (usually none)."""
    notes: List[str] = []
    if is_diet_question(text):
        notes.append(NIN_NOTE)
        if not _BABY_FOOD.search(text or ""):
            notes.append(PERSONAL_PORTIONS)
        cal = calorie_note(text, profile_context)
        if cal:
            notes.append(cal)
    notes.extend(herb_notes(text, profile_context))
    return notes
