"""
Emotional-support mode (client review row 6, guardrails 9-10; tracker step 4).
"""

from __future__ import annotations

import unittest
from unittest import mock

import app.chains.chat_pipeline_mcp as pipeline
from app.chains.emotional import (
    is_services_question,
    drop_expert_lines,
    drop_questions,
    emotional_mode,
    is_emotional_distress,
    needs_support_line,
    profile_for_emotional_reply,
)
from app.experts.formatting import format_experts_for_prompt
from tests.test_expert_request import EXPERTS, PipelineTestCase

PSYCH = {
    "id": "e3",
    "name": "Ms Kavya Rao",
    "speciality": "Counselling Psychologist",
    "years_of_experience": 8,
    "name_variants": ["Ms Kavya Rao", "सुश्री काव्या राव"],
}

PROFILE = (
    "You are assisting Aisha, who is 15 weeks pregnant. "
    "Pregnancy conditions: high_bp, obesity. This is her first pregnancy. "
    "Current medications: labetalol. "
    "Her diet type (vegetarian or non-vegetarian) and any food allergies are NOT known."
)


class Detection(unittest.TestCase):
    def test_her_feelings(self) -> None:
        for text in [
            "I'm feeling like crying all the time. What do I do?",
            "I feel so low and alone since the delivery",
            "I can't cope with anything anymore",
            "I think I have postpartum depression",
            "nobody understands me at home",
            "मुझे बार-बार रोना आता है",
            "मन नहीं लगता किसी काम में",
            "bahut tension ho rahi hai, kuch accha nahi lagta",
        ]:
            with self.subTest(text=text):
                self.assertTrue(is_emotional_distress(text))

    def test_not_her_feelings(self) -> None:
        for text in [
            "my baby is crying all the time",
            "I'm worried about my baby's fever",
            "I have low milk supply",
            "What is postpartum depression?",
            "Make a diet plan for me.",
            "मेरा बच्चा रात भर रोता है",
            "I feel pain in my lower back",
        ]:
            with self.subTest(text=text):
                self.assertFalse(is_emotional_distress(text))

    def test_mode_carries_one_turn(self) -> None:
        prior = [
            {"role": "user", "content": "I feel so lonely these days"},
            {"role": "assistant", "content": "I'm sorry… what has been happening?"},
        ]
        self.assertTrue(emotional_mode("It's been two weeks, my husband doesn't help", prior))
        self.assertFalse(emotional_mode("how much water should I drink?", []))


class ServicesQuestion(unittest.TestCase):
    def test_about_vivamama_services(self) -> None:
        for text in [
            "तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?",
            "What do your counsellors do?",
            "Which experts do you have in the app?",
            "How do I book a call with the counsellor?",
            "How much does a counsellor call cost?",
            "aapke counsellor kya karte hain",
        ]:
            with self.subTest(text=text):
                self.assertTrue(is_services_question(text))

    def test_health_questions(self) -> None:
        for text in [
            "Perinatal क्या होता है?",
            "What is a lactation counselor?",
            "my baby has a fever",
            "Make a diet plan for me.",
            "I'm feeling like crying all the time. What do I do?",
        ]:
            with self.subTest(text=text):
                self.assertFalse(is_services_question(text))


class Guards(unittest.TestCase):
    def test_body_facts_removed_from_profile(self) -> None:
        out = profile_for_emotional_reply(PROFILE)
        self.assertNotIn("high_bp", out)
        self.assertNotIn("labetalol", out)
        self.assertIn("15 weeks pregnant", out)
        self.assertIn("first pregnancy", out)

    def test_expert_lines_dropped(self) -> None:
        answer = "I'm so sorry, Aisha.\nConnect with our VivaMama expert **Ms Kavya Rao, Counselling Psychologist**."
        self.assertEqual(drop_expert_lines(answer, [PSYCH]), "I'm so sorry, Aisha.")

    def test_support_line_once(self) -> None:
        self.assertTrue(needs_support_line("I'm here for you.", "", []))
        self.assertFalse(needs_support_line("Call 14416.", "", []))
        self.assertFalse(needs_support_line("Hi", "Tele-MANAS on 14416", []))
        prior = [{"role": "assistant", "content": "… call Tele-MANAS on 14416 …"}]
        self.assertFalse(needs_support_line("I'm here for you.", "", prior))


class EmotionalPipeline(PipelineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.experts = [*EXPERTS, PSYCH]
        test = self

        async def fake_context(user_id, request_id):
            return pipeline.UserContextResult(
                profile_context=PROFILE,
                recovery_context="",
                expert_directory=format_experts_for_prompt(
                    {"found": True, "experts": test.experts}
                ),
                products_directory="",
                has_profile=True,
                has_recovery=False,
                experts=test.experts,
                counsellor_fee=99,
            )

        p = mock.patch.object(pipeline, "fetch_user_context", fake_context)
        p.start()
        self.patches.append(p)

    def test_crying_gets_conversation_and_support_line(self) -> None:
        self.replies = [
            "I'm really sorry you're feeling this way, Aisha. Thank you for telling me. "
            "What has been happening, and how long have you felt like this?\n"
            "Connect with our VivaMama expert **Ms Kavya Rao, Counselling Psychologist**.\n"
            "Shall I share a breathing exercise? 💬\n[[FOLLOWUP: breathing exercise]]"
        ]
        r = self.chat("I'm feeling like crying all the time. What do I do?")
        prompt = self.prompts[0]
        self.assertIn("EMOTIONAL SUPPORT MODE", prompt)
        self.assertNotIn("high_bp", prompt)
        self.assertNotIn("labetalol", prompt)
        self.assertNotIn("Kavya Rao", r.answer)
        self.assertNotIn("Shall I", r.answer)
        self.assertIn("VivaMama counsellor", r.answer)
        self.assertIn("14416", r.answer)
        self.assertEqual(r.suggested_experts, [])
        self.assertTrue(r.answer.startswith("I'm really sorry"))
        self.assertIn("A call costs ₹99", r.answer)
        self.assertTrue(r.suggest_counsellor)
        self.assertIn("=== VIVAMAMA SERVICES ===", prompt)
        self.assertIn("₹99 per call", prompt)

        # Next turn: still a conversation, and the support line is not repeated.
        self.replies = ["That sounds really hard. I'm here with you."]
        r2 = self.chat("It's been two weeks, my husband doesn't help at all")
        self.assertIn("EMOTIONAL SUPPORT MODE", self.prompts[1])
        self.assertNotIn("14416", r2.answer)
        self.assertFalse(r2.suggest_counsellor)

    def test_hindi_support_line(self) -> None:
        self.replies = ["मुझे बहुत दुख है कि आप ऐसा महसूस कर रही हैं। क्या हो रहा है, मुझे बताइए?"]
        r = self.chat("मुझे बार-बार रोना आता है")
        self.assertIn("टेली-मानस", r.answer)
        self.assertIn("VivaMama काउंसलर", r.answer)
        self.assertIn("₹99 की है", r.answer)

    def test_factual_answer_goes_to_counsellor_not_psychologist(self) -> None:
        self.replies = [
            "पेरिनेटल काउंसलर माँ के मानसिक स्वास्थ्य का ध्यान रखते हैं।\n"
            "हमारी VivaMama विशेषज्ञ **Ms Kavya Rao, Counselling Psychologist** से जुड़ें।"
        ]
        r = self.chat("तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?")
        self.assertNotIn("Kavya", r.answer)
        self.assertNotIn("पेरिनेटल", r.answer)
        self.assertIn("VivaMama काउंसलर माँ के", r.answer)
        self.assertIn("14416", r.answer)
        self.assertEqual(r.suggested_experts, [])

    def test_counsellor_mention_gets_how_to_reach(self) -> None:
        self.replies = ["Perinatal means pregnancy and the year after.\nTalk to a VivaMama counsellor."]
        r = self.chat("What does perinatal mean?")
        self.assertIn("tap **Experts** above the chat", r.answer)

    def test_services_question_skips_retrieval(self) -> None:
        self.replies = ["VivaMama counsellors are your first point of contact."]
        r = self.chat("What do your counsellors do?")
        self.assertEqual(self.rag_calls, [])
        self.assertIn("asking about VivaMama's own services", self.prompts[0])
        self.assertTrue(r.suggest_counsellor)

    def test_explicit_psychologist_request_is_kept(self) -> None:
        self.replies = ["You can book **Ms Kavya Rao, Counselling Psychologist** in **Experts**."]
        r = self.chat("Do you have a psychologist I can talk to?")
        self.assertIn("Kavya Rao", r.answer)

    def test_factual_question_is_not_emotional(self) -> None:
        self.replies = ["Postpartum depression is … \nToday, note how you feel each evening."]
        r = self.chat("What is postpartum depression?")
        self.assertFalse(r.suggest_counsellor)
        self.assertNotIn("EMOTIONAL SUPPORT MODE", self.prompts[0])
        self.assertIn("high_bp", self.prompts[0])


class MoodOfferAsksOneQuestion(PipelineTestCase):
    """BUG-008: with the mood check offer, the offer is the only question in the reply."""

    def setUp(self) -> None:
        super().setUp()

        # The offer needs a stage the rules can read (as in test_screening).
        async def fake_context(user_id, request_id):
            return pipeline.UserContextResult(
                profile_context="The user is a mother who is in postpartum week 3.",
                recovery_context="",
                expert_directory=format_experts_for_prompt({"found": True, "experts": [*EXPERTS, PSYCH]}),
                products_directory="",
                has_profile=True,
                has_recovery=False,
                experts=[*EXPERTS, PSYCH],
                counsellor_fee=99,
            )

        p = mock.patch.object(pipeline, "fetch_user_context", fake_context)
        p.start()
        self.patches.append(p)

    def _second_turn(self, first: str, second: str, reply: str):
        self.replies = ["I'm really sorry you're feeling this way. I'm here with you."]
        self.chat(first)
        self.replies = [reply]
        return self.chat(second), self.prompts[1]

    def test_english(self) -> None:
        r, prompt = self._second_turn(
            "I'm feeling like crying all the time. What do I do?",
            "It's been two weeks, I feel low every day",
            "It sounds like you have been carrying these feelings for a while. Thank you for "
            "sharing this with me.\n\nWhat has been happening that makes you feel this way? "
            "Is there anything specific that triggers these feelings?",
        )
        self.assertIn("MOOD CHECK OFFER", prompt)
        self.assertIn("Ask her NO questions", prompt)
        self.assertNotIn("at most two gentle questions", prompt)
        # The offer note comes last, after the emotional note.
        self.assertGreater(prompt.index("MOOD CHECK OFFER"), prompt.index("EMOTIONAL SUPPORT MODE"))
        self.assertIn("Shall we do it? (yes / no)", r.answer)
        self.assertNotIn("What has been happening", r.answer)
        self.assertNotIn("triggers", r.answer)
        self.assertEqual(r.answer.count("?"), 1)
        self.assertIn("Thank you for sharing this with me.", r.answer)

    def test_hindi(self) -> None:
        r, _ = self._second_turn(
            "मुझे बार-बार रोना आता है",
            "दो हफ्ते से मन बहुत उदास रहता है",
            "मुझे बहुत दुख है कि आप ऐसा महसूस कर रही हैं। आपने बताया, धन्यवाद। "
            "क्या हो रहा है, मुझे बताइए? यह कब से है?",
        )
        self.assertIn("(हाँ / नहीं)", r.answer)
        self.assertNotIn("क्या हो रहा है", r.answer)
        self.assertEqual(r.answer.count("?"), 1)
        self.assertIn("धन्यवाद।", r.answer)

    def test_no_offer_keeps_her_questions(self) -> None:
        # First emotional turn: no offer yet, so the gentle questions stay.
        self.replies = ["I'm so sorry. What has been happening?"]
        r = self.chat("I'm feeling like crying all the time. What do I do?")
        self.assertNotIn("MOOD CHECK OFFER", self.prompts[0])
        self.assertIn("at most two gentle questions", self.prompts[0])
        self.assertIn("What has been happening?", r.answer)


class DropQuestions(unittest.TestCase):
    def test_keeps_statements_and_lines(self) -> None:
        text = "I hear you. That sounds hard.\n\nWhat happened? How long has it been?"
        self.assertEqual(drop_questions(text), "I hear you. That sounds hard.")

    def test_hinglish(self) -> None:
        text = "Aap akeli nahi hain. Kya hua, mujhe bataiye? Main yahan hoon."
        self.assertEqual(drop_questions(text), "Aap akeli nahi hain. Main yahan hoon.")

    def test_only_questions_left_unchanged(self) -> None:
        self.assertEqual(drop_questions("How are you?"), "How are you?")


class CrisisPipeline(EmotionalPipeline):
    """Clinician Rules A1 / Guardrail 9: self-harm → Tele-MANAS only, never the counsellor."""

    def test_self_harm_goes_to_tele_manas_only(self) -> None:
        self.replies = [
            "Thank you for telling me, Aisha. You are not alone.\n"
            "Please call Tele-MANAS on 14416 now.\n"
            "You can also request a call with a VivaMama counsellor in the app.\n"
            "Try some slow breathing to calm down. 💬\n[[FOLLOWUP: breathing]]"
        ]
        r = self.chat("I don't want to live anymore")
        self.assertIn("CRISIS SUPPORT", self.prompts[0])
        self.assertNotIn("EMOTIONAL SUPPORT MODE", self.prompts[0])
        self.assertNotIn("high_bp", self.prompts[0])
        self.assertEqual(self.rag_calls, [])
        self.assertIn("14416", r.answer)
        self.assertNotIn("VivaMama counsellor", r.answer)
        self.assertNotIn("A call costs", r.answer)
        self.assertNotIn("[[", r.answer)
        self.assertFalse(r.suggest_counsellor)
        self.assertEqual(r.suggested_experts, [])

        # Later in the same conversation: still no counsellor line or button.
        self.replies = ["I'm here with you. Please do call 14416. Talk to a VivaMama counsellor too."]
        r2 = self.chat("I still feel so low and alone")
        self.assertIn("CRISIS SUPPORT", self.prompts[1])
        self.assertNotIn("counsellor", r2.answer)
        self.assertFalse(r2.suggest_counsellor)

    def test_hindi_crisis(self) -> None:
        self.replies = ["आपने बताया, इसके लिए धन्यवाद। कृपया अभी 14416 पर कॉल करें।\nVivaMama काउंसलर से भी बात करें।"]
        r = self.chat("जीने का मन नहीं करता")
        self.assertIn("CRISIS SUPPORT", self.prompts[0])
        self.assertNotIn("काउंसलर", r.answer)
        self.assertIn("14416", r.answer)
        self.assertFalse(r.suggest_counsellor)

    def test_low_mood_is_not_a_crisis(self) -> None:
        self.replies = ["I'm sorry you're feeling this way. What has been happening?"]
        r = self.chat("I feel so low and alone since the delivery")
        self.assertNotIn("CRISIS SUPPORT", self.prompts[0])
        self.assertIn("EMOTIONAL SUPPORT MODE", self.prompts[0])
        self.assertTrue(r.suggest_counsellor)


if __name__ == "__main__":
    unittest.main()


class ServicesBlock(unittest.TestCase):
    def test_live_fees(self) -> None:
        from app.experts.formatting import format_services_for_prompt

        self.assertIn("₹99 per call", format_services_for_prompt(99))
        self.assertIn("the fee is shown when she requests", format_services_for_prompt(None))
        line = format_experts_for_prompt(
            {"found": True, "experts": [{"name": "Dr A", "speciality": "Gynaecologist", "fee": 700}]}
        )
        self.assertIn("₹700 per online consultation", line)

    def test_support_line_without_fee(self) -> None:
        from app.chains.emotional import support_line

        self.assertNotIn("₹", support_line("en", None))
        self.assertNotIn("{fee}", support_line("hi", None))


class SupportLineByHour(unittest.TestCase):
    """Guardrail 9 (final): the suggestion matches what happens at that hour (India time)."""

    def _at(self, hour: int, minute: int = 0):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        return datetime(2026, 12, 4, hour, minute, tzinfo=ZoneInfo("Asia/Kolkata"))

    def test_hours_boundaries(self) -> None:
        from app.chains.emotional import counsellors_available

        self.assertFalse(counsellors_available(self._at(8, 59)))
        self.assertTrue(counsellors_available(self._at(9, 0)))
        self.assertTrue(counsellors_available(self._at(17, 59)))
        self.assertFalse(counsellors_available(self._at(18, 0)))
        self.assertFalse(counsellors_available(self._at(23, 30)))

    def test_utc_time_is_read_as_india_time(self) -> None:
        from datetime import datetime, timezone

        from app.chains.emotional import counsellors_available

        # 04:00 UTC = 09:30 IST
        self.assertTrue(counsellors_available(datetime(2026, 12, 4, 4, 0, tzinfo=timezone.utc)))

    def test_open_hours_lead_with_the_counsellor(self) -> None:
        from app.chains.emotional import support_line

        for lang in ("en", "hi"):
            line = support_line(lang, 99, self._at(11))
            with self.subTest(lang=lang):
                self.assertIn("14416", line)
                self.assertLess(line.find("VivaMama"), line.find("14416"))

    def test_after_hours_lead_with_tele_manas(self) -> None:
        from app.chains.emotional import support_line

        for lang in ("en", "hi"):
            line = support_line(lang, 99, self._at(21))
            with self.subTest(lang=lang):
                self.assertIn("VivaMama", line)
                self.assertLess(line.find("14416"), line.find("VivaMama"))
                self.assertIn("₹99", line)
        self.assertIn("talk to someone now, call Tele-MANAS", support_line("en", None, self._at(2)))


class Bug006LowMood(unittest.TestCase):
    """BUG-006: common ways of saying it are heard, and the caring reply stays short."""

    def test_everyday_phrases_are_heard(self):
        from app.chains.emotional import is_emotional_distress

        for t in ("my mood is bad", "Mood is very low these days", "I am in a bad mood",
                  "aaj mood kharab hai", "mood off hai yaar", "mera dil nahi lagta",
                  "मेरा मूड खराब है", "दिल नहीं लगता"):
            with self.subTest(text=t):
                self.assertTrue(is_emotional_distress(t))

    def test_ordinary_mood_words_are_not(self):
        from app.chains.emotional import is_emotional_distress

        for t in ("my mood is good today", "what is a mood stabiliser?", "food for good mood"):
            with self.subTest(text=t):
                self.assertFalse(is_emotional_distress(t))

    def test_long_list_reply_becomes_short_with_questions_last(self):
        from app.chains.emotional import shape_emotional_reply

        long = (
            "I'm so sorry you're feeling this way, Sumi. Thank you for telling me.\n\n"
            "**Things that may help:**\n"
            "- Rest when the baby sleeps.\n- Eat small meals.\n- Go for a short walk.\n"
            "- Talk to your partner.\n\n"
            "Many new mothers feel like this. It is not your fault. You are doing your best. "
            "It can get better with support.\n\n"
            "How long have you been feeling low? What has been happening recently?"
        )
        out = shape_emotional_reply(long)
        self.assertNotIn("- ", out)
        self.assertNotIn("**", out)
        body, questions = out.rsplit("\n\n", 1)
        self.assertEqual(questions, "How long have you been feeling low? What has been happening recently?")
        self.assertLessEqual(body.count(".") + questions.count("?"), 5)
        self.assertTrue(body.startswith("I'm so sorry you're feeling this way, Sumi."))

    def test_hindi_reply(self):
        from app.chains.emotional import shape_emotional_reply

        out = shape_emotional_reply("मुझे दुख है। आप अकेली नहीं हैं। आप कब से ऐसा महसूस कर रही हैं?")
        self.assertEqual(out, "मुझे दुख है। आप अकेली नहीं हैं।\n\nआप कब से ऐसा महसूस कर रही हैं?")

    def test_only_a_list_keeps_its_points(self):
        from app.chains.emotional import shape_emotional_reply

        self.assertEqual(shape_emotional_reply("- Rest well.\n- Eat well."), "Rest well. Eat well.")
