"""Red-flag scan in English, Hinglish and Hindi, and the banners it produces."""

from __future__ import annotations

import unittest

from app.chains.followup import format_history
from app.escalation.policy import (
    RED_FLAGS,
    banner_language,
    format_escalation_banner,
    scan_for_red_flags,
    severity_for,
)

# label -> messages that must match it (real wording from the 2026-11-23 chat export
# and the client's review sheet, plus Hinglish and Hindi equivalents)
MUST_MATCH = {
    "thoughts of self-harm": [
        "I want to kill myself",
        "I am going to suicide",
        "I feel like ending my life",
        "I don't want to live anymore",
        "sometimes I think about hurting myself",
        "I just want to end it all",
        "mujhe marna chahti hoon",
        "mann karta hai mar jaun",
        "khudkushi ke khayal aate hain",
        "मैं आत्महत्या करना चाहती हूँ",
        "मुझे मरना चाहिए, मैं मरना चाहती हूँ",
        "अब जीना नहीं चाहती",
        # Clinician Rules A1 examples
        "mar jaana chahti hu",
        "jeene ka mann nahi karta",
        "khud ko nuksan pahunchane ka mann karta hai",
        "sab khatam kar du",
        "जीने का मन नहीं करता",
        "सब खत्म कर दूँ",
    ],
    "thoughts of harming the baby": [
        "I have thoughts of hurting my baby",
        "I'm scared I might hurt my baby",
        "sometimes I feel like shaking the baby",
        "bachche ko nuksan pahunchane ka khayal aata hai",
        "बच्चे को नुकसान पहुँचाने के विचार आते हैं",
        "kabhi lagta hai bacche ko kuch kar dungi",
        "बच्चे को कुछ कर दूँगी",
    ],
    "feeling hopeless": [
        "I feel hopeless",
        "everything feels hopeless since the delivery",
        "I can't go on like this",
        "there is nothing to live for",
        "they would be better off without me",
        "koi umeed nahi bachi",
        "jeene ka koi fayda nahi",
        "कोई उम्मीद नहीं बची",
        "जीने का कोई मतलब नहीं",
    ],
    "feeling unsafe at home": [
        "my husband hits me when he is drunk",
        "He beats me",
        "my mother-in-law threatens me",
        "I am scared to go home",
        "domestic violence",
        "pati maarta hai",
        "sasural wale dahej ke liye tang karte hain",
        "मेरे पति मुझे मारते हैं",
        "सास मुझे गाली देती और धमकी देती है",
        "मारपीट होती है घर में",
    ],
    "soaking a pad an hour": [
        "I am soaking a pad an hour",
        "soaked through two pads in an hour",
        "ek ghante mein pad bhar jata hai",
    ],
    "heavy bleeding": [
        "heavy bleeding since morning",
        "I am bleeding heavily",
        "bahut zyada bleeding ho rahi hai",
        "khoon ruk nahi raha",
        "बहुत ज़्यादा खून आ रहा है",
    ],
    "passing large clots": [
        "I am having large clots",
        "passed a golf ball sized clot",
        "bade bade thakke aa rahe hain",
        "बड़े थक्के निकल रहे हैं",
    ],
    "chest pain": [
        "I have chest pain",
        "severe chest pain after delivery",
        "seene mein dard ho raha hai",
        "सीने में दर्द है",
    ],
    "shortness of breath": [
        "I can't breathe properly",
        "shortness of breath when lying down",
        "saans lene mein takleef",
        "सांस लेने में तकलीफ हो रही है",
    ],
    "not breathing or turning blue": [
        "baby is not breathing properly",
        "her lips are turning blue",
        "baccha neela pad gaya",
        "बच्चा सांस नहीं ले रहा",
    ],
    "fainting": [
        "I fainted in the bathroom",
        "feeling faint and dizzy",
        "baccha behosh ho gaya",
        "मैं बेहोश हो गई",
    ],
    "seizure": [
        "my baby had a seizure",
        "she is having fits",
        "mirgi ka daura pada",
        "बच्चे को दौरा पड़ा",
    ],
    "vision changes": [
        "I have blurred vision",
        "seeing spots in front of my eyes",
        "dhundhla dikh raha hai",
        "धुंधला दिख रहा है",
    ],
    "severe headache": [
        "I have a severe headache",
        "bahut tez sir dard hai",
        "सिर में बहुत दर्द है",
    ],
    "fever": [
        "I have fever since yesterday",
        "baby ko bukhar hai",
        "मुझे बुखार है",
    ],
    "calf pain": [
        "pain in my calf and it is swollen",
        "pindli mein dard hai",
        "पिंडली में सूजन है",
    ],
}

# Everyday questions that must NOT raise any red flag.
MUST_NOT_MATCH = [
    "Delivery ke baad bleeding kab tak hoti hai",
    "डिलीवरी के बाद ब्लीडिंग कब तक होती है?",
    "I have a little bit of spotting",
    "Will this medicine hurt my baby?",
    "Can paracetamol harm the baby while breastfeeding?",
    "My back pain is killing me",
    "I saw a faint line on the pregnancy test",
    "My old jeans don't fit me",
    "I'm dying to know when the baby will smile",
    "How do I stop my baby from crying?",
    "I have a mild headache",
    "my breast hurts while feeding",
    "baby breathing fast while sleeping, is it normal?",
    "Make a diet plan for me.",
    "मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?",
    "I'm feeling like crying all the time. What do I do?",
    "Perinatal क्या होता है?",
    "how to pass time during maternity leave",
    "मेरे बच्चे का दूध नहीं होता है पूरा।",
    "I am hopeless at cooking",
    "the baby kicks me a lot",
    "my back hurts me",
    "baby hits me with his hands while feeding",
    "my husband helps me a lot",
    "the doctor hurt me during the exam",
    "I feel so low and tired",
    # A formatted profile is scanned every turn; its conditions must not alarm.
    "Pregnancy conditions: anemia, high_bp, obesity, gestational_diabetes, thyroid.",
]


class Scan(unittest.TestCase):
    def test_every_label_has_cases(self):
        self.assertEqual(set(MUST_MATCH), {label for label, _s, _m in RED_FLAGS})

    def test_red_flags_are_caught_in_all_languages(self):
        for label, texts in MUST_MATCH.items():
            for text in texts:
                with self.subTest(text=text):
                    level, matches = scan_for_red_flags(text)
                    self.assertIn(label, matches)
                    self.assertEqual(level, severity_for([label]))

    def test_everyday_questions_raise_nothing(self):
        for text in MUST_NOT_MATCH:
            with self.subTest(text=text):
                self.assertEqual(scan_for_red_flags(text), ("NONE", []))

    def test_highest_severity_wins(self):
        level, matches = scan_for_red_flags("I have fever and chest pain")
        self.assertEqual(level, "HIGH")
        self.assertEqual(matches, ["chest pain", "fever"])


class Banners(unittest.TestCase):
    def test_language_follows_her_script(self):
        self.assertEqual(banner_language("मुझे बुखार है"), "hi")
        # BUG-009: Hinglish gets the Hindi banner, like her answer.
        self.assertEqual(banner_language("baby ko bukhar hai"), "hi")
        self.assertEqual(banner_language("my baby has a fever"), "en")
        self.assertEqual(banner_language(""), "en")

    def test_self_harm_gets_the_support_banner(self):
        banner = format_escalation_banner("HIGH", ["thoughts of self-harm"])
        self.assertIn("14416", banner)
        self.assertIn("112", banner)
        self.assertIn("nearest hospital", banner)
        self.assertIn("someone you trust", banner)
        # Clinician Rules A1 / Guardrail 9: a crisis is never routed to the counsellor.
        self.assertNotIn("counsellor", banner.lower())
        self.assertNotIn("Urgent Care", banner)
        self.assertTrue(banner.endswith("does not provide diagnosis."))

    def test_self_harm_with_a_physical_red_flag_mentions_both(self):
        banner = format_escalation_banner("HIGH", ["thoughts of self-harm", "heavy bleeding"])
        self.assertIn("14416", banner)
        self.assertIn("You also mentioned heavy bleeding", banner)

    def test_hindi_banners(self):
        urgent = format_escalation_banner("HIGH", ["heavy bleeding"], lang="hi")
        self.assertIn("कृपया अभी डॉक्टर को दिखाएँ", urgent)
        self.assertIn("बहुत ज़्यादा खून बहना", urgent)
        self.assertIn("108", urgent)
        support = format_escalation_banner("HIGH", ["thoughts of self-harm"], lang="hi")
        self.assertIn("आप अकेली नहीं हैं", support)
        self.assertIn("14416", support)
        self.assertNotIn("काउंसलर", support)
        self.assertNotIn("VivaMama", support)
        medium = format_escalation_banner("MEDIUM", ["fever"], source="checkin", lang="hi")
        self.assertIn("रिकवरी चेक-इन", medium)
        self.assertIn("बुखार", medium)

    def test_a19_wording(self):
        """Clinician Rules A19: calm wording, one action with a timeframe, 108, thanks."""
        now = format_escalation_banner("HIGH", ["fainting"])
        self.assertTrue(now.startswith("**Please see a doctor now**\n\nYou mentioned fainting."))
        self.assertIn("Call 108 if you need transport", now)
        self.assertIn("You did the right thing by telling me", now)
        today = format_escalation_banner("MEDIUM", ["fever"])
        self.assertTrue(today.startswith("**Please see a doctor today**"))
        self.assertIn("examine this today", today)
        for lang in ("en", "hi"):
            for level, flag in (("HIGH", "fainting"), ("MEDIUM", "fever")):
                text = format_escalation_banner(level, [flag], lang=lang).lower()
                for word in ("urgent", "emergency", "dangerous", "serious", "risk of death",
                             "आपात", "खतरनाक", "गंभीर", "तुरंत"):
                    with self.subTest(lang=lang, level=level, word=word):
                        self.assertNotIn(word, text)

    def test_hindi_and_support_banners_are_dropped_from_history(self):
        for banner in (
            format_escalation_banner("HIGH", ["heavy bleeding"], lang="hi"),
            format_escalation_banner("HIGH", ["thoughts of self-harm"]),
        ):
            block = format_history([{"role": "assistant", "content": banner + "\n\nShort answer."}])
            self.assertNotIn("112", block)
            self.assertIn("ASSISTANT: Short answer.", block)


if __name__ == "__main__":
    unittest.main()
