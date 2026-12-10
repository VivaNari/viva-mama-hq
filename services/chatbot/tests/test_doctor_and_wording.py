"""
Clinician Rules A18 (Viva guides, her doctor decides) and A13 (no "government", no
private-body names).
"""

from __future__ import annotations

import unittest

from app.chains.answer_guards import mentions_doctor_advice, neutral_wording
from tests.test_clinical_rules import PregnancyPipeline


class DoctorAdvice(unittest.TestCase):
    def test_she_quotes_her_doctor(self) -> None:
        for text in [
            "My doctor said I should take 2 iron tablets a day",
            "my gynae prescribed calcium after meals",
            "doctor ne kaha hai bed rest karo",
            "Doctor ne mujhe iron ki goli di hai",
            "डॉक्टर ने मुझे आयरन की गोली दी है",
            "डॉक्टर ने बताया कि सब ठीक है",
            "as per my doctor I need bed rest",
        ]:
            with self.subTest(text=text):
                self.assertTrue(mentions_doctor_advice(text))

    def test_other_doctor_mentions(self) -> None:
        for text in [
            "Should I see a doctor?",
            "which doctor should I consult",
            "Dr Vibha Bansal is good",
            "book a doctor for me",
            "डॉक्टर को कब दिखाना चाहिए?",
        ]:
            with self.subTest(text=text):
                self.assertFalse(mentions_doctor_advice(text))


class NeutralWording(unittest.TestCase):
    def test_rewrites(self) -> None:
        cases = {
            "According to FOGSI guidelines, iron should be taken daily.": "Iron should be taken daily.",
            "You can get free IFA at a government hospital.": "You can get free IFA at a public hospital.",
            "The government provides free IFA tablets.": "The public health system provides free IFA tablets.",
            "Take calcium (FOGSI 2021) after meals.": "Take calcium after meals.",
            "FIGO recommends a balanced diet.": "Clinical guidelines recommend a balanced diet.",
            "आप सरकारी अस्पताल में जांच करा सकती हैं।": "आप सार्वजनिक अस्पताल में जांच करा सकती हैं।",
        }
        for before, after in cases.items():
            with self.subTest(before=before):
                self.assertEqual(neutral_wording(before), after)

    def test_leaves_other_text_alone(self) -> None:
        for text in [
            "Go to the nearest hospital.",
            "Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**.",
            "Call Tele-MANAS on 14416.",
            "",
        ]:
            with self.subTest(text=text):
                self.assertEqual(neutral_wording(text), text)


class Pipeline(PregnancyPipeline):
    def test_doctor_note_in_prompt(self) -> None:
        self.replies = ["Keep taking them as your doctor said."]
        self.chat("My doctor said I should take 2 iron tablets a day. Is that too much?")
        self.assertIn("what her own doctor said", self.prompts[0])

    def test_government_removed_from_answer(self) -> None:
        self.replies = ["According to FOGSI, you can get free IFA at a government hospital."]
        r = self.chat("Where can I get iron tablets?")
        self.assertNotIn("government", r.answer.lower())
        self.assertNotIn("FOGSI", r.answer)
        self.assertIn("public hospital", r.answer)

    def test_new_red_flag_still_escalated_when_doctor_said_fine(self) -> None:
        # A18 exception: a warning sign she reports now is escalated anyway.
        self.replies = ["This needs a doctor to check you in person now."]
        r = self.chat("My doctor said everything is fine, but now I have some bleeding")
        self.assertIn("what her own doctor said", self.prompts[0])
        self.assertIn("CLINICAL RED FLAG", self.prompts[0])
        self.assertTrue(r.answer.startswith("**Please see a doctor now**"))


if __name__ == "__main__":
    unittest.main()


class MoreWording(unittest.TestCase):
    def test_adjective_and_subject(self) -> None:
        self.assertEqual(
            neutral_wording("You can get free iron tablets from government-run civil hospitals."),
            "You can get free iron tablets from public civil hospitals.",
        )
        self.assertEqual(neutral_wording("**Government supply:** good quality."), "**Public supply:** good quality.")

    def test_leaked_instruction_dropped(self) -> None:
        from app.chains.answer_guards import drop_meta_sentences

        self.assertEqual(
            drop_meta_sentences("रुकें।\n\nआपकी सुरक्षा के लिए, इस समय कोई फॉलो-अप ऑफ़र नहीं है।"), "रुकें।"
        )
        self.assertEqual(drop_meta_sentences("Rest. No follow-up offer here."), "Rest.")
        self.assertEqual(drop_meta_sentences("Rest."), "Rest.")
