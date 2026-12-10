"""Answer guards from the client review sheet (step 3)."""

from __future__ import annotations

import unittest

from app.chains.answer_guards import (
    drop_unrequested_meat,
    is_know_more_offer,
    rename_old_counsellor,
    strip_doses,
    strip_citation_markers,
    strip_stray_tags,
    which_child_note,
)

PREGNANT_WITH_CHILD = (
    "She is 24 weeks pregnant.\n"
    "Her baby: Kabir (boy), 9 months old.\n"
    'She is pregnant and also has a child: when she says "my baby" / "मेरा बच्चा" / '
    '"mera baccha" and it could mean either, ask which one before child-specific advice.'
)


class Citations(unittest.TestCase):
    def test_markers_removed(self) -> None:
        self.assertEqual(
            strip_citation_markers("Soft stool is normal. [5]\nSee a doctor [6, 9]."),
            "Soft stool is normal.\nSee a doctor.",
        )

    def test_other_brackets_kept(self) -> None:
        text = "Take it [as advised] and call 112."
        self.assertEqual(strip_citation_markers(text), text)


class StrayTagsAndNames(unittest.TestCase):
    def test_invented_tag_removed(self) -> None:
        self.assertEqual(
            strip_stray_tags("क्या आप कबीर के बारे में पूछ रही हैं? 🤱\n\n[[ASK FIRST: Which child]]"),
            "क्या आप कबीर के बारे में पूछ रही हैं? 🤱",
        )

    def test_old_counsellor_name(self) -> None:
        self.assertEqual(
            rename_old_counsellor("Perinatal counsellors help. A perinatal counselor listens."),
            "VivaMama counsellors help. A VivaMama counsellor listens.",
        )
        self.assertEqual(
            rename_old_counsellor("पेरिनेटल काउंसलर मदद करते हैं।"), "VivaMama काउंसलर मदद करते हैं।"
        )


class Doses(unittest.TestCase):
    def test_dose_item_and_bracket_removed(self) -> None:
        answer = (
            "* Continue folic acid throughout pregnancy.\n"
            "* Some women need a higher dose of folic acid (5 mg/day) until 12 weeks.\n"
            "* Take 400 mcg folic acid daily.\n"
            "Drink 2-3 litres of water."
        )
        out = strip_doses(answer)
        self.assertNotIn("mg", out)
        self.assertNotIn("mcg", out)
        self.assertIn("Continue folic acid", out)
        self.assertIn("2-3 litres", out)

    def test_dose_in_sentence_removed(self) -> None:
        self.assertEqual(strip_doses("Take 60 mg iron every day."), "Take iron every day.")
        self.assertEqual(strip_doses("रोज़ 400 माइक्रोग्राम फोलिक एसिड लें।"), "रोज़ फोलिक एसिड लें।")

    def test_non_doses_kept(self) -> None:
        text = "Drink 500 ml water and add 300 kcal a day."
        self.assertEqual(strip_doses(text), text)


class KnowMore(unittest.TestCase):
    def test_reading_offers(self) -> None:
        for line in [
            "Would you like to know more about iron-rich foods? 💬",
            "क्या आप बच्चे के आहार के बारे में जानना चाहेंगी? 💬",
            "Kya aap aur jaanna chahengi?",
            "Shall I tell you more about exercises safe for pregnancy? 💬",
        ]:
            with self.subTest(line=line):
                self.assertTrue(is_know_more_offer(line))

    def test_action_offers_are_fine(self) -> None:
        for line in [
            "Shall I make a simple vegetarian meal plan for one day? 💬",
            "क्या मैं आपके लिए एक दिन का शाकाहारी खाने का प्लान बना दूँ? 💬",
        ]:
            with self.subTest(line=line):
                self.assertFalse(is_know_more_offer(line))


class Meat(unittest.TestCase):
    ANSWER = (
        "Foods rich in folate:\n"
        "* **Leafy greens:** palak, methi.\n"
        "* **Liver:** also a source of folate.\n"
        "* Avoid raw or undercooked eggs.\n"
        "Fish curry is popular in some regions."
    )

    def test_meat_item_dropped_when_diet_unknown(self) -> None:
        out = drop_unrequested_meat(self.ANSWER, ["foods rich in folate?"])
        self.assertNotIn("Liver", out)
        self.assertIn("palak", out)
        self.assertIn("Avoid raw or undercooked eggs", out)  # a warning, kept
        self.assertIn("Fish curry", out)  # not a list item, kept

    def test_kept_when_she_mentioned_it(self) -> None:
        for said in ["I eat chicken and eggs", "मैं अंडा खाती हूँ", "I am non-veg"]:
            with self.subTest(said=said):
                self.assertEqual(drop_unrequested_meat(self.ANSWER, [said]), self.ANSWER)

    def test_never_empties_the_list(self) -> None:
        answer = "Options:\n* Chicken soup\n* Fish curry"
        self.assertEqual(drop_unrequested_meat(answer, ["what to eat"]), answer)


class WhichChild(unittest.TestCase):
    def test_ambiguous_message_gets_note(self) -> None:
        for text in ["मेरे बच्चे का दूध नहीं होता है पूरा।", "my baby is not sleeping", "mera baccha khana nahi khata"]:
            with self.subTest(text=text):
                note = which_child_note(PREGNANT_WITH_CHILD, text)
                self.assertIsNotNone(note)
                self.assertIn("Kabir, or the baby she is expecting", note)

    def test_clear_messages_get_none(self) -> None:
        for text in [
            "मेरा एक 9 महीने का दूसरा बच्चा भी है, वो काली पॉटी करता है",
            "Kabir is not eating",
            "my baby is kicking less today",
            "पेट में बच्चे की हलचल कम है",
            "I feel tired",
        ]:
            with self.subTest(text=text):
                self.assertIsNone(which_child_note(PREGNANT_WITH_CHILD, text))

    def test_no_note_without_the_guidance(self) -> None:
        self.assertIsNone(
            which_child_note("She is 3 months postpartum.\nHer baby: Asha (girl).", "my baby cries")
        )

    def test_several_children(self) -> None:
        ctx = (
            "Her babies: Asha (girl), 2 months old; Ravi (boy), 3 years old.\n"
            "She has more than one child: ... ask which one before child-specific advice."
        )
        note = which_child_note(ctx, "my baby has a fever")
        self.assertIn("Asha or Ravi", note)


if __name__ == "__main__":
    unittest.main()
