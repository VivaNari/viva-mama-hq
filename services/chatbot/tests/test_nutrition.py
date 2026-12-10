"""8.5 ICMR-NIN first, Clinician Rule A7 (extra calories) and A8 (herbs)."""

from app.chains.nutrition import (
    CALORIE_BREASTFEEDING,
    CALORIE_FIRST_TRIMESTER,
    CALORIE_INDIVIDUAL,
    CALORIE_PREGNANCY,
    HERB_NOTE,
    NIN_NOTE,
    calorie_note,
    is_diet_question,
    is_herb_question,
    is_nin_source,
    label_chunk,
    nutrition_notes,
)

PREG = "The user is a mother who is currently PREGNANT: she is in week {w} of pregnancy."
PREG_NO_WEEK = "The user is a mother who is currently PREGNANT, but her pregnancy week is NOT known."
PP = "The user is a mother who is in postpartum week {w}."


def preg(w, extra=""):
    return PREG.format(w=w) + extra


def pp(w, extra=""):
    return PP.format(w=w) + extra


# ---------------------------------------------------------------- 8.5


def test_nin_chunks_are_marked():
    assert label_chunk(1, "Eat dal.", "/app/data/nin/ICMR-NIN Dietary Guidelines for Indians 2024.pdf") == (
        "[1] (ICMR-NIN) Eat dal."
    )
    assert label_chunk(2, "Eat dal.", "/app/data/WHO antenatal care.pdf") == "[2] Eat dal."


def test_other_sources_are_not_nin():
    assert not is_nin_source("/app/data/18.32 MENINGOCOCCAL-VACCINES-IAP.pdf")
    assert not is_nin_source("/app/data/12.2 Screening & Prevention of Eclamsia.pdf")
    assert is_nin_source("ICMR-NIN Diet chart for pregnant women (Figure 2.3).md")


def test_diet_questions():
    for q in [
        "What should I eat in pregnancy?",
        "how much should I eat now",
        "give me a diet chart",
        "mujhe kya khana chahiye",
        "प्रेग्नेंसी में क्या खाना चाहिए",
        "how many calories do I need",
    ]:
        assert is_diet_question(q), q
    for q in ["I have a headache", "when is my next scan", "baby is crying a lot"]:
        assert not is_diet_question(q), q


def test_diet_question_gets_nin_note():
    assert NIN_NOTE in nutrition_notes("what should I eat", preg(20))
    assert nutrition_notes("when is my next scan", preg(20)) == []


# ---------------------------------------------------------------- A7


def test_first_trimester_no_extra_calories():
    assert calorie_note("what should I eat", preg(9)) == CALORIE_FIRST_TRIMESTER
    assert calorie_note("what should I eat", preg(13)) == CALORIE_FIRST_TRIMESTER


def test_second_and_third_trimester_350():
    assert calorie_note("how much should I eat", preg(14)) == CALORIE_PREGNANCY
    assert calorie_note("diet plan please", preg(34)).startswith(CALORIE_PREGNANCY)
    assert "350" in CALORIE_PREGNANCY


def test_breastfeeding_under_6_months_600():
    profile = pp(3, " She is currently breastfeeding. Her baby: Riya (girl), 14 days old.")
    assert calorie_note("what should I eat now", profile) == CALORIE_BREASTFEEDING
    assert "600" in CALORIE_BREASTFEEDING


def test_breastfeeding_older_baby_or_not_breastfeeding_gets_no_number():
    older = pp(40, " She is currently breastfeeding. Her baby: Riya (girl), 9 months old.")
    assert calorie_note("what should I eat now", older) is None
    not_bf = pp(3, " She is not currently breastfeeding. Her baby: Riya (girl), 14 days old.")
    assert calorie_note("what should I eat now", not_bf) is None


def test_postpartum_without_child_uses_weeks():
    assert calorie_note("what should I eat", pp(5)) == CALORIE_BREASTFEEDING
    assert calorie_note("what should I eat", pp(40)) is None


def test_conditions_get_individual_targets():
    anaemic = preg(20, " Pregnancy conditions: anemia.")
    assert calorie_note("what should I eat", anaemic) == CALORIE_INDIVIDUAL
    gdm = preg(28, " Pregnancy conditions: gestational_diabetes, thyroid.")
    assert calorie_note("diet plan", gdm) == CALORIE_INDIVIDUAL
    obese = preg(28, " Pregnancy conditions: obesity.")
    assert calorie_note("diet plan", obese) == CALORIE_INDIVIDUAL
    thyroid = preg(28, " Pregnancy conditions: thyroid.")
    assert calorie_note("diet plan", thyroid).startswith(CALORIE_PREGNANCY)


def test_condition_she_mentions_gets_individual_targets():
    assert calorie_note("I am underweight, what should I eat", preg(20)) == CALORIE_INDIVIDUAL
    assert calorie_note("my sugar is high, what diet should I follow", preg(26)) == CALORIE_INDIVIDUAL
    assert calorie_note("mujhe khoon ki kami hai, kya khana chahiye", preg(20)) == CALORIE_INDIVIDUAL


def test_no_calorie_note_for_baby_food_or_unknown_stage():
    profile = pp(30, " Her baby: Riya (girl), 6 months old.")
    assert calorie_note("what food can my baby eat", profile) is None
    assert calorie_note("when to start solids", profile) is None
    assert calorie_note("what should I eat", PREG_NO_WEEK) is None
    assert calorie_note("what should I eat", "") is None


def test_no_calorie_note_when_not_a_diet_question():
    assert calorie_note("I have back pain", preg(20)) is None


# ---------------------------------------------------------------- A8


def test_herb_questions():
    for q in [
        "can I take methi for milk?",
        "is shatavari safe",
        "how to increase milk supply",
        "doodh badhane ke liye kya khaun",
        "दूध बढ़ाने के लिए क्या खाएं",
        "I have low supply",
        "can I drink saunf water",
    ]:
        assert is_herb_question(q), q
    assert not is_herb_question("baby has a fever")


def test_herb_note_lists_only_approved_with_evidence():
    for word in ["methi", "shatavari", "moringa", "jeera", "ajwain", "saunf", "limited evidence"]:
        assert word in HERB_NOTE
    assert "Never give doses" in HERB_NOTE
    assert "pregnancy" in HERB_NOTE
    assert HERB_NOTE in nutrition_notes("can I take shatavari", pp(5))


# ---------------------------------------------------------------- sample day, herbs in pregnancy, guard

from app.chains.nutrition import (  # noqa: E402
    HERB_OTHER,
    HERB_PREGNANCY,
    NIN_SAMPLE_DAY,
    guard_herbs,
)


def test_plan_from_week_14_gets_nin_sample_day():
    assert NIN_SAMPLE_DAY in calorie_note("give me a sample day diet plan", preg(23))
    assert NIN_SAMPLE_DAY not in calorie_note("how much more should I eat", preg(23))
    # Before 14 weeks the chart's +350 kcal does not apply (tracker 8.6).
    assert NIN_SAMPLE_DAY not in calorie_note("make a diet plan", preg(10))


def test_condition_in_first_trimester_keeps_no_extra_food():
    note = calorie_note("make a diet plan", preg(10, " Pregnancy conditions: anemia."))
    assert CALORIE_INDIVIDUAL in note and CALORIE_FIRST_TRIMESTER in note


def test_herbs_in_pregnancy_get_the_stricter_note():
    notes = nutrition_notes("कौन कौन सी जड़ी बूटी खा लूं", preg(24))
    assert HERB_PREGNANCY in notes and HERB_NOTE in notes
    assert HERB_PREGNANCY not in nutrition_notes("can I take methi", pp(3))
    assert HERB_OTHER in nutrition_notes("क्या मैं सौंठ के लड्डू खा लूं?", preg(24))


def test_guard_removes_supplement_forms():
    answer = (
        "Meera, here is what helps:\n"
        "*   **Shatavari:** It may help supply. Aap ise churna ke roop mein ya capsule ke roop mein le sakti hain.\n"
        "*   **Methi:** Add it to dal or a laddoo.\n"
        "*   Moringa leaves can be eaten or taken as a supplement.\n"
        "Keep taking your iron tablets as your doctor advised. Feed often."
    )
    out = guard_herbs(answer)
    assert "capsule" not in out and "supplement" not in out
    assert "It may help supply." in out
    assert "Add it to dal or a laddoo." in out
    assert "iron tablets" in out
    assert "Feed often." in out


def test_guard_removes_herb_doses_in_hindi():
    out = guard_herbs("मेथी दाल में डालें। मेथी पाउडर 5 ग्राम रोज़ लें। बार-बार दूध पिलाएं।")
    assert "पाउडर" not in out and "दाल में डालें" in out and "बार-बार" in out


def test_guard_leaves_plain_answers():
    text = "Feed 8-12 times a day. A good latch matters."
    assert guard_herbs(text) == text


def test_diet_amount_questions_are_not_blocked_as_prescriptions():
    from app.guardrails.input_guard import check_medical_scope

    assert not check_medical_scope("How much more should I eat now that I'm pregnant?")[0]
    assert not check_medical_scope("how much water should I drink")[0]
    assert check_medical_scope("how much paracetamol should I take")[0]
    assert check_medical_scope("how much iron should I take")[0]
