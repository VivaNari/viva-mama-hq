"""Tracker 6.4: Vertex 429s are waited out, and typed BP / Hb keep their fixed step."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app.actions.fallback import fallback_extract
from app.actions.pipeline import run_log_actions
from app.llm import retry
from app.llm.retry import invoke_with_backoff, is_rate_limited
from app.memory.redis_memory import RedisSessionMemory, _InProcessStore


class ResourceExhausted(Exception):
    """Same name as google.api_core.exceptions.ResourceExhausted."""


def run(coro):
    return asyncio.run(coro)


class TestBackoff(unittest.TestCase):
    def setUp(self) -> None:
        self.p = patch.object(retry, "MIN_ATTEMPT_S", 0.0)
        self.p.start()

    def tearDown(self) -> None:
        self.p.stop()

    def call(self, fn, timeout_s=5.0):
        return run(
            invoke_with_backoff(fn, None, timeout_s=timeout_s, request_id="t", label="x", backoff_s=(0.01, 0.01))
        )

    def test_recognises_a_429_however_wrapped(self) -> None:
        self.assertTrue(is_rate_limited(ResourceExhausted("429 Resource exhausted")))
        wrapped = RuntimeError("call failed")
        wrapped.__cause__ = ResourceExhausted("quota")
        self.assertTrue(is_rate_limited(wrapped))
        self.assertFalse(is_rate_limited(ValueError("schema")))

    def test_a_429_is_retried_until_it_works(self) -> None:
        calls = []

        def fn(_):
            calls.append(1)
            if len(calls) < 3:
                raise ResourceExhausted("429 Resource exhausted")
            return "ok"

        self.assertEqual(self.call(fn), "ok")
        self.assertEqual(len(calls), 3)

    def test_gives_up_after_the_last_wait(self) -> None:
        def fn(_):
            raise ResourceExhausted("429 Resource exhausted")

        with self.assertRaises(ResourceExhausted):
            self.call(fn)

    def test_other_errors_are_not_retried(self) -> None:
        calls = []

        def fn(_):
            calls.append(1)
            raise ValueError("schema")

        with self.assertRaises(ValueError):
            self.call(fn)
        self.assertEqual(len(calls), 1)

    def test_no_retry_without_time_for_it(self) -> None:
        calls = []

        def fn(_):
            calls.append(1)
            raise ResourceExhausted("429")

        with patch.object(retry, "MIN_ATTEMPT_S", 10.0), self.assertRaises(ResourceExhausted):
            self.call(fn, timeout_s=5.0)
        self.assertEqual(len(calls), 1)


class TestFallbackPatterns(unittest.TestCase):
    def bp(self, text):
        r = fallback_extract(text)
        return None if r is None else [(l.systolic, l.diastolic) for l in r.logs if l.kind == "bp"]

    def test_blood_pressure(self) -> None:
        self.assertEqual(self.bp("my bp is 148/96"), [(148, 96)])
        self.assertEqual(self.bp("bp 150/112"), [(150, 112)])
        self.assertEqual(self.bp("138/88 and 136/86"), [(138, 88), (136, 86)])
        self.assertEqual(self.bp("मेरा बीपी 146/94 है"), [(146, 94)])
        self.assertEqual(self.bp("BP 140 over 90 today"), [(140, 90)])

    def test_not_blood_pressure(self) -> None:
        self.assertIsNone(fallback_extract("my scan is on 12/10"))
        self.assertIsNone(fallback_extract("I can call 24/7"))
        self.assertIsNone(fallback_extract("what foods help with iron?"))

    def test_a_question_about_a_value_is_not_hers(self) -> None:
        self.assertIsNone(fallback_extract("is 140/90 high in pregnancy?"))
        r = fallback_extract("my bp is 150/100, is that dangerous?")
        self.assertTrue(r.has_question)

    def test_haemoglobin(self) -> None:
        r = fallback_extract("my hb is 9.8")
        self.assertEqual([(l.kind, l.value) for l in r.logs], [("hb", 9.8)])
        r = fallback_extract("मेरा हीमोग्लोबिन 6.5 है")
        self.assertEqual(r.logs[0].value, 6.5)
        self.assertIsNone(fallback_extract("my hb is 98"))

    def test_an_earlier_day(self) -> None:
        self.assertTrue(fallback_extract("yesterday my bp was 150/100").past_day)


class TestFailedReaderStillGetsTheFixedStep(unittest.TestCase):
    def setUp(self) -> None:
        self.memory = RedisSessionMemory(window_size=4)
        self.memory._is_fallback = True
        self.memory._r = _InProcessStore(window_size=4)

    def turn(self, text):
        with patch("app.actions.pipeline.extract_logs", new=AsyncMock(return_value=None)):
            return run(run_log_actions(text, "s1", self.memory, "test"))

    def test_high_reading_asks_for_a_recheck(self) -> None:
        # Live 2026-12-08: this went to a general AI answer during a 429.
        outcome = self.turn("my bp is 148/96")
        self.assertTrue(outcome.handled_fully)
        self.assertIn("rest for 10 to 15 minutes", outcome.reply)

    def test_danger_reading_is_now(self) -> None:
        self.assertIn("see a doctor now", self.turn("bp 150/112").banner)

    def test_nothing_clear_goes_to_the_answer_as_before(self) -> None:
        outcome = self.turn("my bp was high last month, what should I eat?")
        self.assertFalse(outcome.handled_fully)
        self.assertEqual(outcome.banner, "")
