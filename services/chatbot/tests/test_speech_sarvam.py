"""BUG-005: the natural read-aloud voice (Sarvam), its cache and daily limit."""

import asyncio
import unittest
from unittest import mock

from app.speech import sarvam


class FakeRedis:
    def __init__(self):
        self.data = {}

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None):
        self.data[key] = value

    async def incrby(self, key, n):
        self.data[key] = self.data.get(key, 0) + n
        return self.data[key]

    async def decrby(self, key, n):
        self.data[key] = self.data.get(key, 0) - n
        return self.data[key]

    async def expire(self, key, seconds):
        return True


def run(coro):
    return asyncio.run(coro)


class SplitTests(unittest.TestCase):
    def test_short_text_is_one_piece(self):
        self.assertEqual(sarvam.split_for_sarvam("Rest well."), ["Rest well."])

    def test_long_text_cut_at_sentence_ends_under_the_limit(self):
        text = "यह एक वाक्य है। " * 400
        pieces = sarvam.split_for_sarvam(text, max_chars=500)
        self.assertGreater(len(pieces), 1)
        self.assertTrue(all(len(p) <= 500 for p in pieces))
        self.assertTrue(all(p.endswith("।") for p in pieces))

    def test_one_huge_sentence_is_still_cut(self):
        pieces = sarvam.split_for_sarvam("word " * 1000, max_chars=300)
        self.assertTrue(all(len(p) <= 300 for p in pieces))


class SynthesizeTests(unittest.TestCase):
    def setUp(self):
        self.redis = FakeRedis()
        patches = [
            mock.patch.object(sarvam, "_get_redis", return_value=self.redis),
            mock.patch.object(sarvam.settings, "tts_provider", "sarvam"),
            mock.patch.object(sarvam.settings, "sarvam_api_key", "test-key"),
            mock.patch.object(sarvam.settings, "tts_daily_char_limit", 100),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.calls = []

        async def fake_call(client, text, language, voice, pace):
            self.calls.append((text, language, voice, pace))
            return b"MP3:" + text.encode()

        p = mock.patch.object(sarvam, "_call_sarvam", side_effect=fake_call)
        p.start()
        self.addCleanup(p.stop)

    def test_second_play_comes_from_cache(self):
        audio, cached = run(sarvam.synthesize("Rest well.", "en-IN", "priya", "normal", "u1"))
        self.assertEqual(audio, b"MP3:Rest well.")
        self.assertFalse(cached)
        audio2, cached2 = run(sarvam.synthesize("Rest well.", "en-IN", "priya", "normal", "u1"))
        self.assertEqual(audio2, audio)
        self.assertTrue(cached2)
        self.assertEqual(len(self.calls), 1)

    def test_other_voice_or_pace_is_new_audio(self):
        run(sarvam.synthesize("Rest well.", "en-IN", "priya", "normal", "u1"))
        run(sarvam.synthesize("Rest well.", "en-IN", "kavya", "normal", "u1"))
        run(sarvam.synthesize("Rest well.", "en-IN", "priya", "slow", "u1"))
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self.calls[2][3], "slow")

    def test_daily_limit_blocks_and_is_per_user(self):
        run(sarvam.synthesize("a" * 80, "en-IN", "priya", "normal", "u1"))
        with self.assertRaises(sarvam.SpeechLimitReached):
            run(sarvam.synthesize("b" * 30, "en-IN", "priya", "normal", "u1"))
        # Another user is not affected, and a cached reply is still free for u1.
        run(sarvam.synthesize("b" * 30, "en-IN", "priya", "normal", "u2"))
        _, cached = run(sarvam.synthesize("a" * 80, "en-IN", "priya", "normal", "u1"))
        self.assertTrue(cached)

    def test_failed_call_is_refunded(self):
        async def failing(*a, **k):
            raise sarvam.SpeechUnavailable("sarvam status 500")

        with mock.patch.object(sarvam, "_call_sarvam", side_effect=failing):
            with self.assertRaises(sarvam.SpeechUnavailable):
                run(sarvam.synthesize("a" * 90, "en-IN", "priya", "normal", "u1"))
        # The 90 failed characters were given back, so this still fits under 100.
        run(sarvam.synthesize("c" * 90, "en-IN", "priya", "normal", "u1"))

    def test_switched_off_means_phone_voice(self):
        with mock.patch.object(sarvam.settings, "tts_provider", "off"):
            with self.assertRaises(sarvam.SpeechUnavailable):
                run(sarvam.synthesize("Rest well.", "en-IN", "priya", "normal", "u1"))
        self.assertEqual(self.calls, [])

    def test_long_reply_is_several_requests_joined_in_order(self):
        text = "First sentence here. " * 200  # about 4,200 characters
        with mock.patch.object(sarvam.settings, "tts_daily_char_limit", 0):
            audio, _ = run(sarvam.synthesize(text, "en-IN", "priya", "normal", "u1"))
        self.assertGreater(len(self.calls), 1)
        self.assertEqual(audio, b"".join(b"MP3:" + c[0].encode() for c in self.calls))


class EndpointTests(unittest.TestCase):
    def test_bad_voice_is_rejected(self):
        from pydantic import ValidationError

        from app.api.main import SpeechSynthesizeRequest

        with self.assertRaises(ValidationError):
            SpeechSynthesizeRequest(text="hi", language="en-IN", voice="nobody", user_id="u1")
        ok = SpeechSynthesizeRequest(sample=True, language="hi-IN", voice="kavya", user_id="u1")
        self.assertEqual(ok.pace, "normal")


if __name__ == "__main__":
    unittest.main()
