"""Tracker 10.2: the clinical team's "Test Readings" sheet as fixed checks, row by row."""

from __future__ import annotations

from app.attachments import test_readings as tr
from app.attachments.analysis import render, to_session_context
from app.attachments.critical_values import check_document as _check_document
from app.attachments.schemas import AnalysisOutput, Finding
from app.attachments.test_readings import NEXT_VISIT, NOW, OK, SOON, TODAY, Who

T1 = Who("mother", "pregnancy", 10)
T2 = Who("mother", "pregnancy", 20)
T3 = Who("mother", "pregnancy", 32)
PP = Who("mother", "postpartum", 3)


def finding(name, value, unit=None, rng=None, status="not_stated"):
    return Finding(
        name=name,
        value=value,
        unit=unit,
        reference_range=rng,
        range_source="report" if rng else "none",
        status=status,
        plain_explanation="",
    )


def doc(*findings, title="Lab report", **kw):
    return AnalysisOutput(out_of_scope=False, document_title=title, findings=list(findings), **kw)


def check_document(analysis, who=None, lang="en", message_text=""):
    # These tests are about the Test Readings rows; the scan reminders (10.1) have their own.
    return _check_document(analysis, who, lang, message_text, scan_reminders=False)


# ---------------------------------------------------------------- whose value


def test_trimester_and_profile():
    assert (T1.trimester, T2.trimester, T3.trimester) == (1, 2, 3)
    assert Who("mother", "pregnancy", 13).trimester == 1
    assert Who("mother", "pregnancy", 28).trimester == 3
    assert PP.trimester is None
    who = tr.who_from_profile("Asha, who is currently PREGNANT: she is in week 23 of pregnancy.")
    assert (who.stage, who.week, who.trimester) == ("pregnancy", 23, 2)


# ---------------------------------------------------------------- haemoglobin


def test_hb_pregnancy_by_trimester():
    assert tr.hb(10.9, T1).level == NEXT_VISIT and tr.hb(11.0, T1).level == OK
    assert tr.hb(10.4, T2).level == NEXT_VISIT and tr.hb(10.5, T2).level == OK
    assert tr.hb(10.9, T3).level == NEXT_VISIT
    assert tr.hb(6.9, T2).level == TODAY and tr.hb(7.0, T2).level == NEXT_VISIT
    assert tr.hb(9.0, T2).action == "hb_preg_low"


def test_hb_after_delivery():
    assert tr.hb(4.9, PP).level == NOW
    assert tr.hb(5.0, PP).level == TODAY and tr.hb(7.9, PP).level == TODAY
    assert tr.hb(8.0, PP).action == "hb_pp_moderate"
    assert tr.hb(11.0, PP).action == "hb_pp_mild"
    assert tr.hb(12.0, PP).level == OK


def test_hb_child():
    kid = Who("child", child_age_days=300)
    assert tr.hb(6.9, kid).level == TODAY
    assert tr.hb(9.4, kid).action == "hb_child_moderate"
    assert tr.hb(10.4, kid).action == "hb_child_mild"
    assert tr.hb(10.5, kid).level == OK
    older = Who("child", child_age_days=1500)
    assert tr.hb(9.0, older).level == OK and tr.hb(6.5, older).level == TODAY


# ---------------------------------------------------------------- glucose, TSH, BP, urine, Rh


def test_glucose_2h_after_75g():
    assert tr.glucose_2h(140, T2).level == TODAY
    assert tr.glucose_2h(139, T1).action == "gdm_repeat"
    assert tr.glucose_2h(120, T3).action is None
    assert tr.glucose_2h(160, PP) is None
    assert tr.is_glucose_2h_after_75g("Plasma glucose 2 hr after 75 g")
    assert tr.is_glucose_2h_after_75g("OGTT (75 gm)")
    assert tr.is_glucose_2h_after_75g("Glucose - 2 hours", "OGTT 75 g report")
    assert not tr.is_glucose_2h_after_75g("Glucose - 2 hours")  # could be after a meal
    assert not tr.is_glucose_2h_after_75g("Fasting glucose (75 g OGTT)")
    assert not tr.is_glucose_2h_after_75g("PPBS")


def test_tsh_by_trimester():
    assert tr.tsh(2.6, T1).level == SOON and tr.tsh(2.6, T2).level == OK
    assert tr.tsh(3.1, T3).action == "tsh_high"
    assert tr.tsh(10.5, T2).action == "tsh_over_10"
    assert tr.tsh(0.05, T1).action == "tsh_low"
    assert tr.tsh(5.0, PP) is None  # no range after delivery: the report's own


def test_bp_report_and_albumin():
    assert tr.bp(150, 110).level == NOW
    assert tr.bp(160, 100).level == TODAY
    assert tr.bp(140, 80).level == TODAY and tr.bp(139, 89).level == OK
    assert tr.urine_albumin(2, True).level == NOW
    assert tr.urine_albumin(2, False).level == TODAY
    assert tr.urine_albumin(1, False).action == "albumin_trace"
    assert [tr.albumin_grade(v) for v in ("trace", "1+", "++", "Nil", "3 +", "?")] == [1, 1, 2, 0, 3, None]


def test_rh_and_infection_detection():
    assert tr.is_rh_negative("Blood group & Rh", "B Negative")
    assert tr.is_rh_negative("Rh type", "-ve")
    assert tr.is_rh_negative("Blood Group", "O -")
    assert not tr.is_rh_negative("Blood Group", "O Positive")
    assert not tr.is_rh_negative("Haemoglobin", "negative")
    for name in ("HIV I & II", "VDRL", "HBsAg", "Hepatitis B surface antigen", "RPR"):
        assert tr.is_infection_test(name), name
    assert tr.infection_reactive("Reactive")
    assert not tr.infection_reactive("Non-reactive")
    assert not tr.infection_reactive("Negative")


def test_bp_symptoms():
    assert tr.bp_symptoms("severe headache and blurred vision") == ["headache", "blurred vision"]
    assert tr.bp_symptoms("pain in my upper belly") == ["upper belly pain"]
    assert tr.bp_symptoms("no headache") == []


# ---------------------------------------------------------------- a whole report


def test_pregnancy_range_replaces_the_printed_one():
    report = doc(finding("Haemoglobin", "11.4", "g/dL", "12.0-15.0", "low"))
    checked = check_document(report, T2, "en")
    f = checked.analysis.findings[0]
    assert f.status == "normal" and f.range_source == "vivamama_table"
    assert "10.5" in f.reference_range
    assert checked.level == "NONE" and checked.next_steps == []


def test_low_hb_in_pregnancy_gets_the_ifa_step_not_a_banner():
    checked = check_document(doc(finding("Hb", "9.2", "g/dL")), T3, "en")
    assert checked.level == "NONE"
    assert any("IFA" in s and "1 month" in s for s in checked.next_steps)
    text = render(checked.analysis, "en", checked.next_steps)
    assert "**What to do next**" in text and "lower than the range" in text


def test_infection_results_are_removed_and_reactive_gets_one_line():
    report = doc(
        finding("Haemoglobin", "11.5", "g/dL"),
        finding("HIV I & II", "Reactive"),
        finding("VDRL", "Non-reactive"),
        summary="Your blood count looks fine. The HIV test is reactive.",
        narrative_points=["HBsAg negative", "Blood group B positive"],
        questions_for_doctor=["What does the reactive HIV result mean?", "Is my Hb okay?"],
        urgent=True,
        urgent_reason="HIV reactive",
    )
    checked = check_document(report, T2, "en")
    a = checked.analysis
    assert [f.name for f in a.findings] == ["Haemoglobin"]
    assert "HIV" not in a.summary and a.narrative_points == ["Blood group B positive"]
    assert a.questions_for_doctor == ["Is my Hb okay?"]
    assert checked.level == "NONE"  # no banner for it
    assert checked.next_steps == ["Please discuss this report with your doctor at your next visit."]
    rendered = render(a, "en", checked.next_steps) + to_session_context(a, "lab_report")
    assert "HIV" not in rendered and "VDRL" not in rendered


def test_non_reactive_infection_tests_say_nothing():
    checked = check_document(doc(finding("HBsAg", "Negative")), T1, "en")
    assert checked.analysis.findings == [] and checked.next_steps == []


def test_gdm_and_rh_and_tsh_steps_in_hindi():
    report = doc(
        finding("Plasma glucose 2 hr (75 g)", "152", "mg/dL"),
        finding("Blood group", "A Rh negative"),
        finding("TSH", "3.4", "mIU/L"),
    )
    checked = check_document(report, T2, "hi")
    assert checked.level == "MEDIUM"
    assert len(checked.next_steps) == 3
    assert all(any("ऀ" <= ch <= "ॿ" for ch in s) for s in checked.next_steps)


def test_rh_negative_step_not_after_delivery():
    checked = check_document(doc(finding("Blood group", "O negative")), PP, "en")
    assert checked.next_steps == []


def test_child_report_uses_child_cutoffs():
    kid = Who("child", child_age_days=400)
    checked = check_document(doc(finding("Haemoglobin", "9.0", "g/dL")), kid, "en")
    assert checked.level == "NONE"
    assert any("syrup" in s for s in checked.next_steps)
