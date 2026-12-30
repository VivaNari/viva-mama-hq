"""
Clinician Rules A2 (pregnancy red flags) and A19 (calm escalation wording).

Each case names the sheet row it pins. A13: these rules are fixed checks outside the AI
and must be tested in every release.
"""

from __future__ import annotations

import unittest
from unittest import mock

import app.chains.chat_pipeline_mcp as pipeline
from app.escalation.clinical_rules import (
    NOW,
    TODAY,
    assess,
    assess_pregnancy,
    calm_answer,
    clinical_note,
    stage_from_profile_text,
)
from app.mcp.tools.get_user_profile_tool import _format_stage_sentence
from tests.test_expert_request import PipelineTestCase

# (message, week, rule, level)
MUST_FIRE = [
    # A2.1 bleeding: any amount, any stage
    ("I have a little bit of spotting and I also have pain in my back", 24, "A2.1", NOW),
    ("I noticed some bleeding this morning", 8, "A2.1", NOW),
    ("thodi spotting ho rahi hai", 12, "A2.1", NOW),
    ("khoon nahi ruk raha", 20, "A2.1", NOW),
    ("हल्की ब्लीडिंग हो रही है", 16, "A2.1", NOW),
    ("खून आ रहा है", 30, "A2.1", NOW),
    # A2.2 baby movements
    ("baby is not moving since morning", 30, "A2.2", NOW),
    ("I feel less movements today", 32, "A2.2", NOW),
    ("baccha hil nahi raha", 34, "A2.2", NOW),
    ("बच्चे की हलचल कम है", 30, "A2.2", NOW),
    # A2.3 swelling
    ("my whole body is swollen", 30, "A2.3", NOW),
    ("swelling in feet and bad headache", 30, "A2.3", NOW),
    ("pair mein sujan aur dhundhla dikh raha hai", 32, "A2.3", NOW),
    ("sudden swelling of my face", 30, "A2.3", TODAY),
    ("one leg is swollen and painful", 28, "A2.3", TODAY),
    # A2.4 headache and vision
    ("blurred vision and headache", 30, "A2.4", NOW),
    ("she had a fit", 33, "A2.4", NOW),
    ("headache since yesterday, not going even after rest", 25, "A2.4", TODAY),
    ("bahut tez sir dard hai", 26, "A2.4", TODAY),
    # A2.5 vomiting
    ("I can't keep even water down", 9, "A2.5", NOW),
    ("vomiting blood", 14, "A2.5", NOW),
    ("मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?", 23, "A2.5", TODAY),
    ("vomiting with fever", 10, "A2.5", TODAY),
    # A2.6 belly pain, labour, water
    ("severe stomach pain", 20, "A2.6", NOW),
    ("7 mahine ki pregnant hoon, pet mein bahut tez dard", 28, "A2.6", NOW),
    ("पेट में बहुत तेज़ दर्द है", 26, "A2.6", NOW),
    ("contractions every 10 minutes", 32, "A2.6", NOW),
    ("my water broke", 36, "A2.6", NOW),
    ("paani nikal raha hai", 35, "A2.6", NOW),
    ("my belly keeps tightening", 30, "A2.6", TODAY),
    ("pet dard aur bukhar", 20, "A2.6", TODAY),
    # A2.7 fever
    ("I have high fever 103 F", 20, "A2.7", NOW),
    ("tez bukhar hai", 18, "A2.7", NOW),
    ("I have fever", 20, "A2.7", TODAY),
    ("मुझे बुखार है", 14, "A2.7", TODAY),
    # A2.8 breathing, chest, heart, fainting, pale
    ("I feel breathless", 28, "A2.8", NOW),
    ("chest pain", 28, "A2.8", NOW),
    ("my heart is racing and I feel dizzy", 26, "A2.8", NOW),
    ("I fainted in the bathroom", 20, "A2.8", NOW),
    ("I feel breathless when I climb stairs", 28, "A2.8", TODAY),
    ("everyone says I look very pale", 22, "A2.8", TODAY),
    # A2.9 urine
    ("burning while peeing", 20, "A2.9", TODAY),
    ("peshab mein jalan hai", 24, "A2.9", TODAY),
    # A2.10 discharge
    ("white discharge with bad smell", 20, "A2.10", TODAY),
    ("safed paani aur khujli", 18, "A2.10", TODAY),
    # A2.11 itching all over
    ("itching all over my body", 34, "A2.11", TODAY),
    ("पूरे शरीर में खुजली हो रही है", 32, "A2.11", TODAY),
]

# (message, week): no red flag
MUST_NOT_FIRE = [
    ("no bleeding, just back pain", 20),
    ("bleeding nahi ho rahi", 20),
    ("my gums are bleeding when I brush", 20),
    ("my feet are swollen in the evening", 30),
    ("mild headache", 12),
    ("bukhar nahi hai", 20),
    ("मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?", 10),  # first trimester: not A2.5
    ("contractions", 38),  # at term: not "before term"
    ("I have mild stomach ache", 20),
    ("what bath water temperature is safe", 20),
    ("Make a diet plan for me.", 10),
    ("Perinatal क्या होता है?", 24),
    ("मेरे बच्चे का दूध नहीं होता है पूरा।", 24),
    ("mera 9 mahine ka beta hai, use bukhar hai", 24),  # her child, not her: A4 / A14
    ("I'm feeling like crying all the time. What do I do?", 15),
    ("please suggest some sujhav for back pain", 24),
]


class Rules(unittest.TestCase):
    def test_red_flags_fire(self) -> None:
        for text, week, rule, level in MUST_FIRE:
            with self.subTest(text=text, week=week):
                found = {(f.rule, f.level) for f in assess_pregnancy(text, week)}
                self.assertIn((rule, level), found)

    def test_everyday_messages_do_not_fire(self) -> None:
        for text, week in MUST_NOT_FIRE:
            with self.subTest(text=text, week=week):
                self.assertEqual(assess_pregnancy(text, week), [])

    def test_unknown_week_applies_week_rules(self) -> None:
        # Week not known: escalate rather than miss.
        found = {(f.rule, f.level) for f in assess_pregnancy("उल्टी और चक्कर", None)}
        self.assertIn(("A2.5", TODAY), found)
        found = {(f.rule, f.level) for f in assess_pregnancy("contractions", None)}
        self.assertIn(("A2.6", NOW), found)

    def test_now_comes_first_and_rows_are_not_doubled(self) -> None:
        findings = assess_pregnancy("I have high fever 103 F and burning while peeing", 22)
        self.assertEqual(findings[0].level, NOW)
        self.assertEqual([f.rule for f in findings].count("A2.7"), 1)

    def test_banner_names_only_what_she_said(self) -> None:
        labels = [f.label for f in assess_pregnancy("vomiting and dizziness", 23)]
        self.assertEqual(labels, ["vomiting with dizziness"])
        # "vomiting with fever" already names the fever.
        labels = [f.label for f in assess_pregnancy("vomiting and fever", 23)]
        self.assertEqual(labels, ["vomiting with fever"])

    def test_calm_answer(self) -> None:
        answer = (
            "This needs a doctor. Please contact emergency services right away.\n"
            "Rest meanwhile. ⚠️ This is a serious sign."
        )
        self.assertEqual(calm_answer(answer, NOW), "This needs a doctor.\nRest meanwhile.")
        today = "Please see a doctor immediately. Sip fluids. डॉक्टर को तुरंत दिखाएँ।"
        self.assertEqual(calm_answer(today, TODAY), "Sip fluids.")
        self.assertEqual(calm_answer("Go right away.", NOW), "Go right away.")
        self.assertEqual(calm_answer("Emergency!", NOW), "Emergency!")  # never empties
        self.assertEqual(calm_answer("Any text.", None), "Any text.")

    def test_rules_by_stage(self) -> None:
        self.assertEqual({f.rule for f in assess("I have fever", "pregnancy", 20)}, {"A2.7"})
        self.assertEqual({f.rule for f in assess("I have fever", "postpartum", 5)}, {"A3.2"})
        self.assertEqual(assess("I have fever", None, None), [])

    def test_note_tells_the_model_how_to_answer(self) -> None:
        note = clinical_note(assess_pregnancy("I have a little bit of spotting", 24))
        self.assertIn("A2.1", note)
        self.assertIn("now", note)
        self.assertIn("Never say it is common or normal", note)
        self.assertIn("dangerous, emergency, serious", note)
        self.assertIn("any bleeding needs a doctor", note)
        self.assertEqual(clinical_note([]), "")


# A3, after delivery: (message, postpartum week label, rule, level)
A3_MUST_FIRE = [
    ("I am soaking a pad every hour", 2, "A3.1", NOW),
    ("ek ghante mein pad bhar jata hai", 1, "A3.1", NOW),
    ("bahut zyada bleeding ho rahi hai", 1, "A3.1", NOW),
    ("bade bade thakke aa rahe hain", 1, "A3.1", NOW),
    ("bleeding and I feel dizzy", 2, "A3.1", NOW),
    ("I fainted in the bathroom", 2, "A3.1", NOW),
    ("bleeding has increased again and is bright red", 3, "A3.1", TODAY),
    ("discharge has a foul smell", 2, "A3.2", TODAY),
    ("high fever with chills", 1, "A3.2", NOW),
    ("I have fever", 3, "A3.2", TODAY),
    ("मुझे बुखार है", 3, "A3.2", TODAY),
    ("my stitches opened and are bleeding", 2, "A3.3", NOW),
    ("taanke mein mawad aur dard badh raha hai", 2, "A3.3", TODAY),
    ("my c-section wound is red and has pus", 3, "A3.3", TODAY),
    ("severe headache", 3, "A3.4", NOW),
    ("blurred vision", 4, "A3.4", NOW),
    ("headache and my bp is 150/100", 10, "A3.4", TODAY),
    ("I can't breathe properly", 2, "A3.5", NOW),
    ("सीने में दर्द है", 5, "A3.5", NOW),
    ("my left leg is swollen and painful", 3, "A3.5", TODAY),
    ("swollen feet", 2, "A3.5", TODAY),
    ("red hot lump in my breast and fever", 4, "A3.6", TODAY),
    ("I can't pass urine since morning", 1, "A3.7", NOW),
    ("burning urine and fever", 3, "A3.7", TODAY),
    ("since my baby was born I have fever", 2, "A3.2", TODAY),
]
A3_MUST_NOT_FIRE = [
    ("my baby has fever", 3),  # the baby: A4 / A14
    ("baby ko bukhar hai", 2),
    ("bleeding is normal after delivery? how long does it last", 2),
    ("light bleeding still", 4),
    ("sore nipples", 1),
    ("constipation", 2),
    ("my stitches are healing fine", 3),
    ("severe headache", 12),  # A3.4 is for the first 6 weeks
    ("swollen feet", 12),
    ("baby is not feeding well", 1),
]


class AfterDeliveryRules(unittest.TestCase):
    def test_red_flags_fire(self) -> None:
        from app.escalation.clinical_rules import assess_postpartum

        for text, week, rule, level in A3_MUST_FIRE:
            with self.subTest(text=text, week=week):
                found = {(f.rule, f.level) for f in assess_postpartum(text, week)}
                self.assertIn((rule, level), found)

    def test_everyday_messages_do_not_fire(self) -> None:
        from app.escalation.clinical_rules import assess_postpartum

        for text, week in A3_MUST_NOT_FIRE:
            with self.subTest(text=text, week=week):
                self.assertEqual(assess_postpartum(text, week), [])

    def test_one_leg_is_named_once(self) -> None:
        from app.escalation.clinical_rules import assess_postpartum

        labels = [f.label for f in assess_postpartum("my left leg is swollen and painful", 3)]
        self.assertEqual(labels, ["one leg swollen and painful"])


PP_RIYA = (
    "You are assisting Meera, who is in postpartum week 3 (2 weeks and 1 days since delivery). "
    "Her baby: Riya (girl), 2 weeks old, exclusively breastfed."
)
PREGNANT_WITH_KABIR = (
    "You are assisting Sunita, who is currently PREGNANT: she is in week 24 of pregnancy "
    "(24 weeks and 0 days gestation). Her baby: Kabir (boy), 9 months old."
)
TODDLER_DEV = (
    "You are assisting Asha. She is not currently pregnant and has no active pregnancy or "
    "postpartum week. Her baby: Dev (boy), 14 months old."
)

# (profile, message, rule, level)
CHILD_MUST_FIRE = [
    # A4 newborn (Riya, 2 weeks)
    (PP_RIYA, "my baby has fever since last night", "A4.2", NOW),
    (PP_RIYA, "baby feels very hot", "A4.2", NOW),
    (PP_RIYA, "baby feels cold to touch", "A4.2", NOW),
    (PP_RIYA, "Riya is not feeding since morning", "A4.1", NOW),
    (PP_RIYA, "baby doodh nahi pee rahi", "A4.1", NOW),
    (PP_RIYA, "baby is not feeding well", "A4.1", TODAY),
    (PP_RIYA, "only 3 wet nappies today", "A4.1", TODAY),
    (PP_RIYA, "baby breathing very fast", "A4.3", NOW),
    (PP_RIYA, "baby ki pasli chal rahi hai", "A4.3", NOW),
    (PP_RIYA, "baby is very sleepy and hard to wake", "A4.4", NOW),
    (PP_RIYA, "baby's palms are yellow", "A4.5", NOW),
    (PP_RIYA, "baby's yellowness is increasing", "A4.5", TODAY),
    (PP_RIYA, "there is pus at the cord", "A4.6", TODAY),
    (PP_RIYA, "baby has many pus spots on the skin", "A4.6", NOW),
    (PP_RIYA, "baby passed black stool", "A4.7", NOW),
    (PP_RIYA, "baby is vomiting green", "A4.7", NOW),
    (PP_RIYA, "baby has not peed since morning", "A4.7", NOW),
    (PP_RIYA, "baby has loose motions", "A4.7", TODAY),
    (PP_RIYA, "baby ki aankh se keechad aa raha hai", "A4.8", TODAY),
    (PP_RIYA, "बच्चे को बुखार है", "A4.2", NOW),
    # A14 child (Kabir 9 months, Dev 14 months)
    (PREGNANT_WITH_KABIR, "Kabir is very sleepy and won't wake up", "A14.1", NOW),
    (PREGNANT_WITH_KABIR, "Kabir vomits everything he eats", "A14.1", NOW),
    (PREGNANT_WITH_KABIR, "Kabir is breathing fast and his chest is pulling in", "A14.2", NOW),
    (PREGNANT_WITH_KABIR, "Kabir has fever and cough", "A14.2", TODAY),
    (PREGNANT_WITH_KABIR, "Kabir ki potty mein khoon hai", "A14.3", TODAY),
    (PREGNANT_WITH_KABIR, "Kabir got his vaccine and is crying non-stop for 4 hours", "A14.5", NOW),
    (TODDLER_DEV, "Dev has loose motions for 15 days", "A14.3", TODAY),
    (TODDLER_DEV, "Dev has diarrhoea and his eyes look sunken", "A14.3", NOW),
    (TODDLER_DEV, "my son has fever with rash", "A14.4", NOW),
    (TODDLER_DEV, "Dev has fever 103 F", "A14.4", TODAY),
    (TODDLER_DEV, "Dev has had fever for 8 days", "A14.4", TODAY),
    (TODDLER_DEV, "Dev is losing weight", "A14.6", TODAY),
]
CHILD_MUST_NOT_FIRE = [
    (PP_RIYA, "baby is sneezing a lot"),
    (PP_RIYA, "baby has hiccups"),
    (PP_RIYA, "baby looks a little yellow"),  # not palms / soles / first day / spreading
    (PREGNANT_WITH_KABIR, "मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है"),  # no rule after 2 months (decided)
    (TODDLER_DEV, "Dev has mild fever since yesterday, eating fine"),
    (TODDLER_DEV, "Dev has a mild cold"),
]


class ChildRules(unittest.TestCase):
    def test_red_flags_fire(self) -> None:
        from app.escalation.clinical_rules import assess_message

        for profile, text, rule, level in CHILD_MUST_FIRE:
            with self.subTest(text=text):
                a = assess_message(text, profile)
                self.assertTrue(a.covered)
                self.assertIn((rule, level), {(f.rule, f.level) for f in a.findings})

    def test_everyday_messages_do_not_fire(self) -> None:
        from app.escalation.clinical_rules import assess_message

        for profile, text in CHILD_MUST_NOT_FIRE:
            with self.subTest(text=text):
                self.assertEqual(assess_message(text, profile).findings, [])

    def test_about_the_child_not_her(self) -> None:
        from app.escalation.clinical_rules import assess_message

        rules = {f.rule for f in assess_message("Kabir has fever and cough", PREGNANT_WITH_KABIR).findings}
        self.assertNotIn("A2.7", rules)  # her fever row does not apply
        rules = {f.rule for f in assess_message("I have some spotting", PREGNANT_WITH_KABIR).findings}
        self.assertEqual(rules, {"A2.1"})

    def test_age_choice(self) -> None:
        from app.escalation.clinical_rules import child_age_for_message, children_from_profile_text

        kids = children_from_profile_text("Her babies: Riya (girl), 3 weeks old; Kabir (boy), 9 months old.")
        self.assertEqual(kids, [("Riya", 21), ("Kabir", 270)])
        self.assertEqual(child_age_for_message("Kabir has fever", kids, None, None), 270)
        self.assertEqual(child_age_for_message("mera 9 mahine ka beta", [], None, None), 270)
        self.assertEqual(child_age_for_message("my baby has fever", kids, None, None), 21)  # youngest
        self.assertEqual(child_age_for_message("my baby has fever", [], "postpartum", 3), 14)
        self.assertIsNone(child_age_for_message("my baby has fever", [], None, None))

    def test_no_age_leaves_it_to_the_general_scan(self) -> None:
        from app.escalation.clinical_rules import assess_message

        a = assess_message("my baby has fever", "You are assisting Priya.")
        self.assertFalse(a.covered)
        self.assertEqual(a.findings, [])

    def test_baby_banner_wording(self) -> None:
        from app.escalation.policy import format_escalation_banner

        en = format_escalation_banner("HIGH", ["fever in a young baby"])
        self.assertIn("needs a doctor to check your baby in person", en)
        self.assertIn("take your baby to the nearest hospital now", en)
        hi = format_escalation_banner("MEDIUM", ["diarrhoea in your baby"], lang="hi")
        self.assertIn("बच्चे को आज ही", hi)


PREGNANT_30 = (
    "You are assisting Asha, who is currently PREGNANT: she is in week 30 of pregnancy "
    "(30 weeks and 0 days gestation)."
)
# BUG-036: the client's message. The baby usually gets a fever after vaccines and she
# cannot go to work: a question, not a fever now, and not hers.
VACCINE_FEVER_HI = (
    "डॉक्टर कह रहे हैं बच्चे का टीकाकरण बहुत जरूरी है लेकिन बच्चे को तक के बाद बुखार आ "
    "जाता है और मैं काम पर नहीं जा पाती तो मैं क्या करूं"
)


class FeverQuestions(unittest.TestCase):
    """BUG-036: whose fever it is, and whether it is a fever now."""

    def findings(self, text: str, profile: str):
        from app.escalation.clinical_rules import assess_message

        return {(f.rule, f.level) for f in assess_message(text, profile).findings}

    def test_the_clients_question_raises_no_banner(self) -> None:
        for profile in (PREGNANT_30, PREGNANT_WITH_KABIR, PP_RIYA):
            for text in (
                VACCINE_FEVER_HI,
                "Bacche ko vaccination ke baad fever aa jata hai, and I'm not able to go to work, toh main kya karoon?",
                "My baby usually gets a fever after vaccines and I can't go to work. What should I do?",
            ):
                with self.subTest(profile=profile[:40], text=text[:40]):
                    self.assertEqual(self.findings(text, profile), set())

    def test_a_vaccine_means_a_born_child_in_pregnancy(self) -> None:
        from app.escalation.clinical_rules import message_about_child

        self.assertTrue(message_about_child(VACCINE_FEVER_HI, [], "pregnancy"))
        self.assertFalse(message_about_child("baby ko hichki aati hai", [], "pregnancy"))

    def test_her_clauses_and_the_childs(self) -> None:
        from app.escalation.clinical_rules import her_clauses

        self.assertEqual(her_clauses(VACCINE_FEVER_HI), "मैं काम पर नहीं जा पाती. मैं क्या करूं")
        # A clause with neither belongs to the one before it.
        self.assertNotIn("fever", her_clauses("I am worried, my baby has a cough and fever"))
        self.assertIn("fever", her_clauses("since my baby was born I have fever"))

    def test_a_fever_now_still_fires(self) -> None:
        self.assertIn(("A2.7", TODAY), self.findings("मुझे बुखार है", PREGNANT_30))
        self.assertIn(("A2.7", NOW), self.findings("mujhe 103 fever hai", PREGNANT_30))
        self.assertIn(("A3.2", TODAY), self.findings("since my baby was born I have fever", PP_RIYA))
        self.assertIn(("A4.2", NOW), self.findings("बच्चे को बुखार है", PP_RIYA))
        self.assertIn(("A14.2", TODAY), self.findings("I am worried, Kabir has a cough and fever", PREGNANT_WITH_KABIR))
        self.assertIn(
            ("A14.5", TODAY),
            self.findings("Kabir got a vaccine yesterday and now has 103 fever, I am scared", PREGNANT_WITH_KABIR),
        )
        self.assertIn(("A14.4", TODAY), self.findings("Kabir ko 102 bukhar hai", PREGNANT_WITH_KABIR))

    def test_only_fever_is_read_as_a_habit(self) -> None:
        self.assertEqual(self.findings("mujhe bukhar aa jata hai", PREGNANT_30), set())
        self.assertEqual(self.findings("agar mujhe bukhar ho to kya karu", PREGNANT_30), set())
        # Any other recurring symptom is still escalated.
        self.assertIn(("A2.5", TODAY), self.findings("mujhe ulti hoti hai aur chakkar aa jata hai", PREGNANT_30))
        self.assertIn(("A3.2", TODAY), self.findings("mujhe bukhar hai", PP_RIYA))


class Labels(unittest.TestCase):
    def test_each_label_has_one_severity(self) -> None:
        from app.escalation.clinical_rules import _ALL_RULES, LEVEL_TO_SEVERITY

        seen = {}
        for r in _ALL_RULES:
            sev = LEVEL_TO_SEVERITY[r.level]
            with self.subTest(label=r.label):
                self.assertEqual(seen.setdefault(r.label, sev), sev)

    def test_shared_labels_keep_the_general_severity(self) -> None:
        from app.escalation.clinical_rules import LABEL_SEVERITY
        from app.escalation.policy import RED_FLAGS

        for label, severity, _why in RED_FLAGS:
            if label in LABEL_SEVERITY:
                with self.subTest(label=label):
                    self.assertEqual(LABEL_SEVERITY[label], severity)


class StageFromProfile(unittest.TestCase):
    """The parser must read back exactly what get_user_profile_tool writes."""

    def test_round_trip(self) -> None:
        cases = [
            ({"stage": "pregnancy", "week": 23, "days": 4, "stage_known": True}, ("pregnancy", 23)),
            ({"stage": "pregnancy", "week": 0, "days": 0, "stage_known": True}, ("pregnancy", None)),
            ({"stage": "postpartum", "week": 5, "days": 2, "stage_known": True}, ("postpartum", 5)),
            ({"stage": "not_pregnant", "week": 0, "days": 0, "stage_known": False}, (None, None)),
            ({"stage": "not_pregnant", "week": 0, "days": 0, "stage_known": True}, (None, None)),
        ]
        for profile, expected in cases:
            with self.subTest(profile=profile):
                self.assertEqual(stage_from_profile_text(_format_stage_sentence(profile, "Suhani")), expected)


PREGNANT_23 = (
    "You are assisting Suhani, who is currently PREGNANT: she is in week 23 of pregnancy "
    "(23 weeks and 4 days gestation). She has NOT delivered yet — postpartum recovery and "
    "newborn-care guidance do not apply to her."
)
PREGNANT_10 = PREGNANT_23.replace("week 23", "week 10").replace("23 weeks and 4 days", "10 weeks and 2 days")


class PregnancyPipeline(PipelineTestCase):
    profile = PREGNANT_23

    def setUp(self) -> None:
        super().setUp()
        test = self

        async def fake_context(user_id, request_id):
            return pipeline.UserContextResult(
                profile_context=test.profile,
                recovery_context="",
                has_profile=True,
            )

        p = mock.patch.object(pipeline, "fetch_user_context", fake_context)
        p.start()
        self.patches.append(p)

    def test_spotting_gets_the_now_banner_and_note(self) -> None:
        self.replies = [
            "This needs a doctor to check you today. Rest meanwhile.\n"
            "Shall I tell you about back care? 💬\n[[FOLLOWUP: back care]]"
        ]
        r = self.chat("I have a little bit of spotting and I also have pain in my back")
        self.assertIn("CLINICAL RED FLAG", self.prompts[0])
        self.assertIn("A2.1", self.prompts[0])
        self.assertTrue(r.answer.startswith("**Please see a doctor now**"))
        self.assertIn("You mentioned bleeding during pregnancy", r.answer)
        self.assertIn("108", r.answer)
        self.assertNotIn("Shall I", r.answer)

    def test_soaking_a_pad_gets_the_now_banner_and_108(self) -> None:
        # BUG-018 (UAT S-06): no word "bleeding", still the Now banner with 108,
        # in pregnancy (A2.1) and after delivery (A3.1) alike.
        # BUG-009: the Hinglish message gets the Hindi banner.
        for text, title in (
            ("I am soaking a pad every hour", "**Please see a doctor now**"),
            ("ek ghante mein pad bhar jata hai", "**कृपया अभी डॉक्टर को दिखाएँ**"),
        ):
            with self.subTest(text=text):
                self.replies = ["Please go to the hospital now."]
                r = self.chat(text)
                self.assertIn("CLINICAL RED FLAG", self.prompts[-1])
                self.assertTrue(r.answer.startswith(title))
                self.assertIn("108", r.answer)

    def test_vomiting_and_dizziness_at_23_weeks_is_today(self) -> None:
        self.replies = ["डॉक्टर को आज दिखाएँ।"]
        r = self.chat("मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?")
        self.assertTrue(r.answer.startswith("**कृपया आज ही डॉक्टर को दिखाएँ**"))
        self.assertIn("उल्टी के साथ चक्कर", r.answer)
        self.assertNotIn("बुखार", r.answer)

    def test_model_alarm_words_are_removed(self) -> None:
        self.replies = ["This needs a doctor today. Please contact emergency services immediately. Rest."]
        r = self.chat("I have a little bit of spotting")
        self.assertNotIn("emergency", r.answer.split("does not provide diagnosis.")[-1])
        self.assertIn("This needs a doctor today.", r.answer)

    def test_earlier_red_flag_is_carried_to_the_next_turn(self) -> None:
        self.replies = ["Please see a doctor now.", "Back pain often comes from posture."]
        self.chat("I have a little bit of spotting and back pain")
        self.chat("What are the common causes of back pain in pregnancy?")
        self.assertIn("Earlier in this conversation she reported bleeding during pregnancy", self.prompts[1])
        self.assertNotIn("CLINICAL RED FLAG", self.prompts[1])

    def test_everyday_question_has_no_banner(self) -> None:
        self.replies = ["Eat small, frequent meals."]
        r = self.chat("What should I eat for breakfast?")
        self.assertNotIn("CLINICAL RED FLAG", self.prompts[0])
        self.assertFalse(r.answer.startswith("**"))


class FirstTrimesterPipeline(PregnancyPipeline):
    profile = PREGNANT_10

    def test_vomiting_and_dizziness_at_10_weeks_is_not_a_red_flag(self) -> None:
        self.replies = ["Small, frequent meals help with nausea."]
        r = self.chat("I am vomiting and feel dizzy")
        self.assertNotIn("CLINICAL RED FLAG", self.prompts[0])
        self.assertFalse(r.answer.startswith("**"))

    # The inherited 23-week tests do not apply at 10 weeks.
    test_vomiting_and_dizziness_at_23_weeks_is_today = None


POSTPARTUM_3 = (
    "You are assisting Sunita, who is in postpartum week 3 (2 weeks and 1 days since delivery), "
    "having delivered on 2026-11-15. Her baby: Riya (girl), 2 weeks old, exclusively breastfed."
)


class AfterDeliveryPipeline(PregnancyPipeline):
    profile = POSTPARTUM_3

    def test_soaking_a_pad_gets_the_now_banner(self) -> None:
        self.replies = ["Please lie down and go to hospital now."]
        r = self.chat("I am soaking a pad every hour")
        self.assertIn("A3.1", self.prompts[0])
        self.assertTrue(r.answer.startswith("**Please see a doctor now**"))
        self.assertIn("You mentioned soaking a pad in an hour", r.answer)

    def test_newborn_fever_is_now_and_about_the_baby(self) -> None:
        # A4.2: any fever under 2 months is "now"; the banner is about the baby.
        self.replies = ["Please take her to hospital now."]
        r = self.chat("my baby has fever")
        self.assertIn("A4.2", self.prompts[0])
        self.assertIn("check her baby in person", self.prompts[0])
        self.assertTrue(r.answer.startswith("**Please see a doctor now**"))
        self.assertIn("needs a doctor to check your baby", r.answer)

    def test_named_newborn_fever_is_now_and_about_the_baby(self) -> None:
        # BUG-019 (UAT S-07): her child's name, not "baby", and a number: not her own
        # temperature to save, and the newborn "now" banner.
        from unittest.mock import AsyncMock, patch

        from app.actions.schemas import ExtractedLog, ExtractionResult

        # What the extraction model reads in it: a temperature (as UAT did).
        read = ExtractionResult(logs=[ExtractedLog(kind="temperature", temperature=100.5)])
        self.replies = ["Please take her to hospital now."]
        with patch("app.actions.pipeline.extract_logs", new=AsyncMock(return_value=read)):
            r = self.chat("Riya has a fever of 100.5")
        self.assertIn("A4.2", self.prompts[-1])
        self.assertTrue(r.answer.startswith("**Please see a doctor now**"))
        self.assertIn("needs a doctor to check your baby", r.answer)
        self.assertNotIn("save", r.answer.lower())
        self.assertEqual(r.proposed_logs, [])

    # The pregnancy tests do not apply after delivery.
    test_spotting_gets_the_now_banner_and_note = None
    test_vomiting_and_dizziness_at_23_weeks_is_today = None
    test_model_alarm_words_are_removed = None
    test_earlier_red_flag_is_carried_to_the_next_turn = None


if __name__ == "__main__":
    unittest.main()



class CareReferral(unittest.TestCase):
    """Clinician Rules A11: referral by public / private care, 108 for transport."""

    def test_care_sentence_round_trip(self) -> None:
        from app.escalation.clinical_rules import care_from_profile_text
        from app.mcp.tools.get_user_profile_tool import _format_care_sentence

        cases = [
            ({"care_model": "public", "care_facility": "PHC Rampur"}, ("public", "PHC Rampur")),
            ({"care_model": "public", "care_facility": None}, ("public", None)),
            ({"care_model": "private", "care_facility": "Apollo Cradle, Pune"}, ("private", None)),
            ({"care_model": None, "care_facility": "PHC Rampur"}, (None, None)),
            ({"care_model": "public", "care_facility": "St. John PHC; ward 3"}, ("public", "St John PHC ward 3")),
        ]
        for profile, expected in cases:
            with self.subTest(profile=profile):
                self.assertEqual(care_from_profile_text(_format_care_sentence(profile)), expected)

    def test_private_hospital_never_named(self) -> None:
        from app.mcp.tools.get_user_profile_tool import _format_care_sentence

        self.assertNotIn("Apollo", _format_care_sentence({"care_model": "private", "care_facility": "Apollo Cradle"}))

    def test_banner_destinations(self) -> None:
        from app.escalation.policy import format_escalation_banner as banner

        self.assertIn("Please go to the nearest hospital now", banner("HIGH", ["heavy bleeding"]))
        self.assertIn("Please go to PHC Rampur or the nearest hospital now", banner("HIGH", ["heavy bleeding"], care=("public", "PHC Rampur")))
        self.assertIn("Please visit PHC Rampur today", banner("MEDIUM", ["fever"], care=("public", "PHC Rampur")))
        self.assertIn("Please visit your health facility today", banner("MEDIUM", ["fever"], care=("public", None)))
        self.assertIn("go to your doctor or the nearest hospital now", banner("HIGH", ["heavy bleeding"], care=("private", None)))
        self.assertIn("your own doctor (or a VivaMama expert in the app)", banner("MEDIUM", ["fever"], care=("private", None)))
        self.assertIn("take your baby to PHC Rampur or the nearest hospital now", banner("HIGH", ["fever in a young baby"], care=("public", "PHC Rampur")))
        self.assertIn("कृपया अभी PHC Rampur या नज़दीकी अस्पताल जाएँ", banner("HIGH", ["heavy bleeding"], lang="hi", care=("public", "PHC Rampur")))
        self.assertIn("कृपया आज ही अपने डॉक्टर के पास जाएँ", banner("MEDIUM", ["fever"], lang="hi", care=("private", None)))
        for care in (None, ("public", "PHC Rampur"), ("private", None)):
            with self.subTest(care=care):
                self.assertIn("108", banner("HIGH", ["heavy bleeding"], care=care))


class PublicCarePipeline(PregnancyPipeline):
    profile = PREGNANT_23 + " Her care: public health facility, PHC Rampur. For referrals, send her to PHC Rampur; for routine questions, her ANM or ASHA."

    def test_banner_and_note_name_her_facility(self) -> None:
        self.replies = ["Please go now."]
        r = self.chat("I have a little bit of spotting")
        self.assertIn("PHC Rampur or the nearest hospital NOW", self.prompts[0])
        self.assertIn("Please go to PHC Rampur or the nearest hospital now", r.answer)

    test_vomiting_and_dizziness_at_23_weeks_is_today = None
    test_model_alarm_words_are_removed = None
    test_earlier_red_flag_is_carried_to_the_next_turn = None
    test_everyday_question_has_no_banner = None
