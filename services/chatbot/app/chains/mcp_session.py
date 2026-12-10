"""
One long-lived MCP session to the context server (tracker 6.2b).

Before, every question started a new `context_server.py` subprocess (Python start-up,
imports, a new Mongo connection, the MCP handshake): about 1.3-1.8 s locally and 3-6.6 s
on Cloud Run, twice when the content fallback also ran. Now one subprocess is started
at warm-up and kept; calls from all requests share its session (MCP requests carry ids,
so concurrent calls are safe).

The session belongs to a background task, because the stdio client's context managers
must be entered and exited in the same task. If the subprocess dies, the next call
starts a new one; callers fall back to a one-off subprocess when no session can be had,
so a broken pool costs speed, never the answer.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)

START_TIMEOUT_S = 20.0


def server_params() -> StdioServerParameters:
    """How to start the context server (shared with the one-off fallback)."""
    module_dir = Path(__file__).resolve().parent.parent
    server_script = module_dir / "mcp" / "context_server.py"
    # PYTHONPATH is PREPENDED to the inherited value: in the container all third-party
    # packages (incl. the `mcp` SDK) are reachable only through it.
    child_env = os.environ.copy()
    existing = child_env.get("PYTHONPATH", "")
    child_env["PYTHONPATH"] = str(module_dir.parent) + (os.pathsep + existing if existing else "")
    return StdioServerParameters(command=sys.executable, args=[str(server_script)], env=child_env)


class PersistentMCPSession:
    def __init__(self) -> None:
        self._session: Optional[ClientSession] = None
        self._task: Optional[asyncio.Task] = None
        self._ready: Optional[asyncio.Event] = None
        self._stop: Optional[asyncio.Event] = None
        self._lock: Optional[asyncio.Lock] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def alive(self) -> bool:
        return self._session is not None and self._task is not None and not self._task.done()

    async def get(self) -> Optional[ClientSession]:
        """The shared session, starting it if needed; None when it cannot be started."""
        loop = asyncio.get_running_loop()
        if self._loop is not loop:
            # A new event loop (tests, a reloaded app): nothing from the old one is usable.
            self._session, self._task, self._lock, self._loop = None, None, asyncio.Lock(), loop
        if self.alive():
            return self._session
        async with self._lock:
            if self.alive():
                return self._session
            await self._start()
            return self._session

    async def _start(self) -> None:
        self._session = None
        self._ready = asyncio.Event()
        self._stop = asyncio.Event()
        self._task = asyncio.create_task(self._run(self._ready, self._stop))
        try:
            await asyncio.wait_for(self._ready.wait(), START_TIMEOUT_S)
        except asyncio.TimeoutError:
            logger.warning("MCP session did not start in time; using one-off sessions")
            await self.close()
        if self._session is not None:
            logger.info("MCP session started (shared)")

    async def _run(self, ready: asyncio.Event, stop: asyncio.Event) -> None:
        try:
            async with stdio_client(server_params()) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    self._session = session
                    ready.set()
                    await stop.wait()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.warning(f"MCP session ended: {type(e).__name__}: {e}")
        finally:
            self._session = None
            ready.set()

    def discard(self) -> None:
        """Drop a session that failed a call; the next `get` starts a new one."""
        if self._stop is not None:
            self._stop.set()
        self._session = None

    async def close(self) -> None:
        if self._stop is not None:
            self._stop.set()
        task, self._task, self._session = self._task, None, None
        if task is not None and not task.done():
            try:
                await asyncio.wait_for(task, 5.0)
            except (asyncio.TimeoutError, asyncio.CancelledError, Exception):
                task.cancel()


shared_mcp = PersistentMCPSession()
