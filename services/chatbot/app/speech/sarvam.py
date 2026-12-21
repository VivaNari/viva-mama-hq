"""
Natural read-aloud voice through Sarvam AI (BUG-005).

The app cleans a reply for speech (no headings, numbers said in words, Hinglish
converted to Devanagari) and sends the text here. We turn it into MP3 with Sarvam's
Bulbul voice, keep the audio in Redis so replaying it is free, and cap what one user
can convert per day so one person cannot spend the credits.

The text is health advice she was given: it is never logged, only its length.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx

from app.settings import settings

logger = logging.getLogger(__name__)

SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
# Sarvam takes at most 2,500 characters a request; leave room for its own counting.
MAX_CHARS_PER_REQUEST = 2400
# The longest text one call may ask for. A long reply is a few requests.
MAX_TEXT_CHARS = 6000
REQUEST_TIMEOUT_S = 25

# The voices she can pick from, all of the model in settings.sarvam_tts_model
# (bulbul:v3). The app and the core API keep the same ids. Change them together.
VOICES = ("simran", "pooja", "ishita", "suhani", "rupali", "kavya")
DEFAULT_VOICE = "simran"

# Her speed choice, as Sarvam's pace (0.5-2.0).
PACES = {"slow": 0.85, "normal": 1.0, "fast": 1.2}
LANGUAGES = ("hi-IN", "en-IN")

# What a voice says when she taps its sample button.
SAMPLE_TEXT = {
    "hi-IN": "नमस्ते, मैं वीवा हूँ। मैं आपके और आपके बच्चे के स्वास्थ्य से जुड़े सवालों में मदद करती हूँ।",
    "en-IN": "Hello, I am Veeva. I can help with questions about your health and your baby's.",
}

_CACHE_PREFIX = "tts:v1:"
_LIMIT_PREFIX = "tts:chars:"
# India has no daylight saving; a fixed offset needs no tz database in the image.
_INDIA = timezone(timedelta(hours=5, minutes=30))


class SpeechUnavailable(Exception):
    """No audio this time: the voice is switched off or Sarvam failed. Use the phone voice."""


class SpeechLimitReached(Exception):
    """She has used today's read-aloud allowance."""


_redis = None
_redis_failed = False


def _get_redis():
    """The Redis client, or None when Redis is down: then no cache and no daily limit."""
    global _redis, _redis_failed
    if _redis is None and not _redis_failed:
        try:
            import redis.asyncio as aioredis

            _redis = aioredis.from_url(
                settings.redis_url, socket_timeout=3, socket_connect_timeout=3
            )
        except Exception as e:  # pragma: no cover - only when the URL is invalid
            logger.warning(f"TTS cache disabled: {type(e).__name__}")
            _redis_failed = True
    return _redis


def split_for_sarvam(text: str, max_chars: int = MAX_CHARS_PER_REQUEST) -> list[str]:
    """Pieces of at most `max_chars`, cut at sentence ends (., !, ?, ।) where possible."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []
    sentences = re.findall(r"[^.!?।]+[.!?।]*\s*", text) or [text]
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) > max_chars:
            pieces.append(current.strip())
            current = ""
        while len(sentence) > max_chars:  # one enormous sentence: cut at a space
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:]
        current += sentence
    if current.strip():
        pieces.append(current.strip())
    return [p for p in pieces if p]


def cache_key(text: str, language: str, voice: str, pace: str) -> str:
    raw = "|".join(
        [settings.sarvam_tts_model, settings.sarvam_tts_dict_id, language, voice, pace, text]
    )
    return _CACHE_PREFIX + hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def _reserve_chars(user_id: str, chars: int) -> Optional[str]:
    """Count `chars` against her daily allowance. Returns the key to refund on failure."""
    limit = settings.tts_daily_char_limit
    r = _get_redis()
    if not limit or r is None:
        return None
    # India's date, so her allowance starts again at midnight where she is, as the app says.
    key = f"{_LIMIT_PREFIX}{user_id}:{datetime.now(_INDIA):%Y%m%d}"
    try:
        used = await r.incrby(key, chars)
        if used == chars:
            await r.expire(key, 2 * 24 * 3600)
    except Exception as e:
        logger.warning(f"TTS limit check skipped: {type(e).__name__}")
        return None
    if used > limit:
        await _refund(key, chars)
        raise SpeechLimitReached()
    return key


async def _refund(key: Optional[str], chars: int) -> None:
    r = _get_redis()
    if key and r is not None:
        try:
            await r.decrby(key, chars)
        except Exception:
            pass


async def _call_sarvam(client: httpx.AsyncClient, text: str, language: str, voice: str, pace: str) -> bytes:
    body = {
        "text": text,
        "language_code": language,
        "model": settings.sarvam_tts_model,
        "speaker": voice,
        "pace": PACES[pace],
        "output_audio_codec": "mp3",
        "speech_sample_rate": 24000,
    }
    if settings.sarvam_tts_dict_id:
        body["dict_id"] = settings.sarvam_tts_dict_id
    resp = await client.post(
        SARVAM_TTS_URL,
        json=body,
        headers={"api-subscription-key": settings.sarvam_api_key},
    )
    if resp.status_code != 200:
        # Status only: Sarvam's error body can repeat the text.
        raise SpeechUnavailable(f"sarvam status {resp.status_code}")
    audios = resp.json().get("audios") or []
    if not audios:
        raise SpeechUnavailable("sarvam returned no audio")
    return base64.b64decode("".join(audios))


async def synthesize(
    text: str, language: str, voice: str, pace: str, user_id: str
) -> tuple[bytes, bool]:
    """MP3 bytes for `text`, and whether they came from the cache."""
    if settings.tts_provider != "sarvam" or not settings.sarvam_api_key:
        raise SpeechUnavailable("tts off")
    text = text.strip()
    if not text:
        raise ValueError("empty text")

    key = cache_key(text, language, voice, pace)
    r = _get_redis()
    if r is not None:
        try:
            cached = await r.get(key)
            if cached:
                return bytes(cached), True
        except Exception as e:
            logger.warning(f"TTS cache read skipped: {type(e).__name__}")

    limit_key = await _reserve_chars(user_id, len(text))
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_S) as client:
            parts = await asyncio.gather(
                *(_call_sarvam(client, p, language, voice, pace) for p in split_for_sarvam(text))
            )
    except SpeechUnavailable:
        await _refund(limit_key, len(text))
        raise
    except Exception as e:
        await _refund(limit_key, len(text))
        raise SpeechUnavailable(type(e).__name__) from e

    # MP3 is a stream of frames, so the pieces play back to back when joined.
    audio = b"".join(parts)
    if r is not None:
        try:
            await r.set(key, audio, ex=settings.tts_cache_ttl_seconds)
        except Exception as e:
            logger.warning(f"TTS cache write skipped: {type(e).__name__}")
    return audio, False
