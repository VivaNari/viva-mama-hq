"""Tracker 10.1: report summaries explain, never interpret (Guardrail 8; Clinician Rules A10, A12)."""

from __future__ import annotations

from app.attachments import report_rules as rr
from app.attachments.analysis import lint, lint_text, render, to_session_context
from app.attachments.critical_values import check_document
from app.attachments.schemas import AnalysisOutput, Finding
from app.attachments.test_readings import Who

W8 = Who("mother", "pregnancy", 8)
W12 = Who("mother", "pregnancy", 12)
W16 = Who("mother", "pregnancy", 16)
W20 = Who("mother", "pregnancy", 20)
W23 = Who("mother", "pregnancy", 23)
PP = Who("mother", "postpartum", 4)


def doc(**kw) -> AnalysisOutput:
    base = dict(out_of_scope=False, document_title="Lab report")
    base.update(kw)
    return AnalysisOutput(**base)


def finding(name="TSH", explanation="TSH is a hormone that controls the thyroid.") -> Finding:
    return Finding(
        name=name,
        value="2.0",
        unit="mIU/L",
        reference_range="0.4-4.5",
        range_source="report",
        status="normal",
        plain_explanation=explanation,
    )


# ---------------------------------------------------------------- never interpret


def test_viva_never_calls_a_result_normal_or_reassures():
    a = doc(
        summary="This is a thyroid test. Your result is normal and nothing to worry about.",
        findings=[
            finding(
                explanation="TSH is a hormone that controls the thyroid. "
                "Low haemoglobin is common in pregnancy. A high value can indicate a problem."
            )
        ],
        narrative_points=["A little protein in urine can be normal in pregnancy.", "Urine sugar: nil"],
        questions_for_doctor=["Is my result normal?", "When should I repeat this test?"],
    )
    clean, hits = lint(a)
    assert clean.summary == "This is a thyroid test."
    assert clean.findings[0].plain_explanation == "TSH is a hormone that controls the thyroid."
    assert clean.narrative_points == ["Urine sugar: nil"]
    assert clean.questions_for_doctor == ["When should I repeat this test?"]
    assert hits == 5


def test_judging_words_dropped_in_hindi():
    text = "यह थायरॉइड की जाँच है। आपका नतीजा सामान्य है। गर्भावस्था में यह आम है। हीमोग्लोबिन थोड़ा कम है।"
    assert lint_text(text, interpret=True) == ("यह थायरॉइड की जाँच है।", 3)


def test_the_health_records_summary_keeps_its_own_rules():
    # lint_text without interpret is what app.records.health_summary uses: unchanged.
    assert lint_text("Your Hb was normal in October.") == ("Your Hb was normal in October.", 0)


def test_neutral_explanations_are_kept():
    text = "Haemoglobin carries oxygen in your blood. It is checked at every visit."
    assert lint_text(text, interpret=True) == (text, 0)


# ---------------------------------------------------------------- the doctor's words


def test_doctor_impression_is_quoted_word_for_word():
    a = doc(
        summary="This is a scan report.",
        doctor_impression="Single live intrauterine gestation. Normal study.",
    )
    clean, _ = lint(a)
    assert clean.doctor_impression == "Single live intrauterine gestation. Normal study."
    text = render(clean, "en")
    assert "**What your doctor wrote**\n> Single live intrauterine gestation. Normal study." in text
    assert "**डॉक्टर ने क्या लिखा है**" in render(clean, "hi")
    assert "Doctor wrote (word for word): Single live" in to_session_context(clean, "ultrasound_report")


def test_infection_sentences_leave_the_impression():
    a = doc(doctor_impression="HBsAg reactive. Advised review with physician.")
    checked = check_document(a, W16, "en")
    assert checked.analysis.doctor_impression == "Advised review with physician."


def test_within_range_line_does_not_claim_the_range_was_printed():
    a = doc(findings=[finding()])
    assert "All the values I could read are within their range." in render(a, "en")


# ---------------------------------------------------------------- ultrasound


def test_no_comment_on_ultrasound_measurements():
    a = doc(
        document_title="Obstetric USG",
        summary="This scan looks at your baby. The baby's weight is 320 g, at the 40th percentile.",
        findings=[finding("EFW", "Estimated weight of the baby.")],
        narrative_points=["The AFI is 12 cm.", "The placenta is at the back wall of the womb."],
        questions_for_doctor=["What does the BPD mean?", "When is my next scan?"],
        doctor_impression="Single live fetus, EFW 320 g. AFI 12 cm.",
    )
    checked = check_document(a, W16, "en", category="ultrasound_report")
    out = checked.analysis
    assert out.findings == []
    assert out.summary == "This scan looks at your baby."
    assert out.narrative_points == ["The placenta is at the back wall of the womb."]
    assert out.questions_for_doctor == ["When is my next scan?"]
    assert out.doctor_impression == "Single live fetus, EFW 320 g. AFI 12 cm."  # quoted, not commented


def test_lab_reports_keep_their_values():
    a = doc(findings=[finding()])
    assert len(check_document(a, W16, "en", category="lab_report").analysis.findings) == 1


# ---------------------------------------------------------------- A10: a doctor today


def test_printed_scan_findings_need_a_doctor_today():
    for flag, label in [
        ("low_fluid", "low fluid around the baby"),
        ("high_fluid", "more fluid than usual around the baby"),
        ("low_lying_placenta", "a low-lying placenta"),
        ("growth_lag", "the baby's growth noted as behind"),
        ("marked_unclear", "a finding marked unclear"),
    ]:
        checked = check_document(doc(report_flags=[flag]), W16, "en")
        assert (checked.level, checked.matches) == ("MEDIUM", [label]), flag


def test_marked_abnormal_is_said_once_with_the_specific_finding():
    checked = check_document(doc(report_flags=["marked_abnormal", "low_lying_placenta"]), W16, "en")
    assert checked.matches == ["a low-lying placenta"]
    checked = check_document(doc(report_flags=["marked_abnormal"]), W16, "en")
    assert checked.matches == ["a finding your doctor has marked for review"]


def test_flag_labels_in_hindi():
    checked = check_document(doc(report_flags=["low_fluid"]), W16, "hi")
    assert checked.matches == ["बच्चे के आसपास पानी कम होना"]


def test_no_flags_no_banner():
    assert check_document(doc(), W16, "en").level == "NONE"


# ---------------------------------------------------------------- scans by week


def test_scan_due_for_her_week():
    assert "dating scan" in rr.scan_reminder("pregnancy", 8, doc(), "en")
    assert "NT scan" in rr.scan_reminder("pregnancy", 12, doc(), "en")
    assert "anomaly scan is due" in rr.scan_reminder("pregnancy", 20, doc(), "en")
    assert "If you have not had it yet" in rr.scan_reminder("pregnancy", 23, doc(), "en")
    for week in (4, 16, 17, 25, 34):
        assert rr.scan_reminder("pregnancy", week, doc(), "en") is None, week
    assert rr.scan_reminder("postpartum", 2, doc(), "en") is None
    assert rr.scan_reminder(None, None, doc(), "en") is None


def test_no_reminder_for_the_scan_she_just_shared():
    assert rr.scan_reminder("pregnancy", 20, doc(document_title="Anomaly scan (TIFFA)"), "en") is None
    assert rr.scan_reminder("pregnancy", 12, doc(document_title="NT / NB scan"), "en") is None
    assert rr.scan_reminder("pregnancy", 23, doc(doctor_impression="Level II scan: no comment"), "en") is None
    # Another scan does not count.
    assert rr.scan_reminder("pregnancy", 20, doc(document_title="NT scan"), "en") is not None


def test_reminder_is_a_next_step_in_her_language():
    steps = check_document(doc(), W20, "hi").next_steps
    assert len(steps) == 1 and "एनॉमली स्कैन" in steps[0] and "20 हफ़्ते" in steps[0]
    assert check_document(doc(), W8, "en").next_steps[0].startswith("At 8 weeks, the dating scan")


def test_no_reminder_on_a_saved_record_or_a_childs_report():
    assert check_document(doc(), W20, "en", scan_reminders=False).next_steps == []
    kid = Who("child", "pregnancy", 20, child_age_days=300)
    assert check_document(doc(), kid, "en").next_steps == []
    assert check_document(doc(), PP, "en").next_steps == []


def test_restating_a_value_as_high_or_low_is_dropped():
    assert lint_text("Your blood pressure is 142/92 mmHg, which is considered high.", True)[1] == 1
    assert lint_text("High blood pressure during pregnancy needs medical attention.", True)[1] == 1
    assert lint_text("आपका हीमोग्लोबिन कम है।", True)[1] == 1
    kept = "A 'trace' amount means a very small amount was found."
    assert lint_text(kept, True) == (kept, 0)


def test_heart_rate_and_abnormalities_lines_are_dropped():
    a = doc(narrative_points=["The baby's heart rate is 148 beats per minute.", "The baby's head is down."])
    out = check_document(a, W23, "en", category="ultrasound_report").analysis
    assert out.narrative_points == ["The baby's head is down."]
    assert lint_text("No major abnormalities were seen in the baby.", True)[1] == 1
    assert lint_text("This is an anomaly scan report.", True)[1] == 0


def test_scan_named_in_hindi_counts_as_done():
    a = doc(document_title="ऑब्स्टेट्रिक अल्ट्रासाउंड - एनोमली स्कैन")
    assert rr.scan_reminder("pregnancy", 23, a, "hi") is None
    out = check_document(doc(narrative_points=["शिशु के दिल की धड़कन 148 बीपीएम है।",
                                               "प्लेसेंटा का निचला किनारा 1.5 सेमी दूर है।"]), W23, "hi",
                         category="ultrasound_report").analysis
    assert out.narrative_points == []
