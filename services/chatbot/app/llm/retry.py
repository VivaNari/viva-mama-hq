"""
Retrying a model call that Vertex turned away with 429 "Resource exhausted" (tracker 6.4).

Gemini 2.5 Flash on Vertex draws on a shared pool for the region (dynamic shared quota):
there is no per-project limit to raise, and a 429 means asia-south1 was busy for a
moment. The SDK already retries twice; when that is not enough, wait a little longer
and try again, as long as the call's own time limit allows. Data stays in India: the
global endpoint is not an option.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Any, Callable, Sequence

logger = logging.getLogger(__name__)

# Waits before the 2nd and 3rd attempt, with +/-25% jitter so turns don't retry in step.
BACKOFF_S: Sequence[float] = (2.0, 5.0)
# Not worth another attempt with less time than this left.
MIN_ATTEMPT_S = 4.0


def is_rate_limited(error: BaseException) -> bool:
    """A 429 from Vertex, however the SDK wrapped it."""
    seen = 0
    e: BaseException | None = error
    while e is not None and seen < 5:
        name = type(e).__name__
        text = str(e).lower()
        if name in ("ResourceExhausted", "TooManyRequests") or "resource exhausted" in text or (
            "429" in text and ("quota" in text or "rate" in text or "exhausted" in text)
        ):
            return True
        e = e.__cause__ or e.__context__
        seen += 1
    return False


async def invoke_with_backoff(
    fn: Callable[[Any], Any],
    arg: Any,
    *,
    timeout_s: float,
    request_id: str,
    label: str,
    backoff_s: Sequence[float] = BACKOFF_S,
) -> Any:
    """
    `fn(arg)` in a worker thread within `timeout_s` overall. On a 429, wait and try
    again while time allows; any other error, or the last 429, is raised as it came.
    Raises asyncio.TimeoutError when the time runs out.
    """
    loop = asyncio.get_event_loop()
    deadline = time.monotonic() + timeout_s
    for attempt in range(len(backoff_s) + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise asyncio.TimeoutError
        try:
            return await asyncio.wait_for(loop.run_in_executor(None, fn, arg), timeout=remaining)
        except asyncio.TimeoutError:
            raise
        except Exception as e:  # noqa: BLE001 - re-raised unless it is a 429 we can wait out
            if attempt == len(backoff_s) or not is_rate_limited(e):
                raise
            wait = backoff_s[attempt] * random.uniform(0.75, 1.25)
            if deadline - time.monotonic() - wait < MIN_ATTEMPT_S:
                raise
            logger.warning(
                f"[{request_id}] {label}: Vertex 429, retry {attempt + 1} in {wait:.1f}s"
            )
            await asyncio.sleep(wait)
    raise asyncio.TimeoutError  # pragma: no cover - the loop always returns or raises


__all__ = ["BACKOFF_S", "invoke_with_backoff", "is_rate_limited"]
