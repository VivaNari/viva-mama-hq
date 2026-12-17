"""6.2b: user context and content come from one shared MCP session, with a one-off fallback."""

import asyncio
import contextlib
import json
from types import SimpleNamespace

import pytest

import app.chains.chat_pipeline_mcp as pipeline


def _result(text):
    return SimpleNamespace(content=[SimpleNamespace(text=text)])


class FakeSession:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []

    async def initialize(self):
        return None

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        if self.fail:
            raise ConnectionError("closed")
        return _result(
            {
                "get_user_profile": "The user is a mother who is in postpartum week 3.",
                "get_active_recommendations": "Rest well.",
                "get_all_experts": json.dumps({"experts": [{"id": "e1", "name": "Dr A"}]}),
                "get_all_products": "",
                "get_relevant_contents": "Article: latch basics",
            }[name]
        )


class FakeShared:
    def __init__(self, session, alive=True):
        self.session = session
        self._alive = alive
        self.discarded = False

    async def get(self):
        return self.session

    def alive(self):
        return self._alive

    def discard(self):
        self.discarded = True


@pytest.fixture
def one_off(monkeypatch):
    """Replace the one-off subprocess path; records whether it was used."""
    used = {"count": 0}
    session = FakeSession()

    @contextlib.asynccontextmanager
    async def fake_stdio(_params):
        used["count"] += 1
        yield (None, None)

    @contextlib.asynccontextmanager
    async def fake_client(_r, _w):
        yield session

    monkeypatch.setattr(pipeline, "stdio_client", fake_stdio)
    monkeypatch.setattr(pipeline, "ClientSession", fake_client)
    pipeline.clear_user_context_cache()
    return used


def test_user_context_uses_the_shared_session(monkeypatch, one_off):
    shared = FakeShared(FakeSession())
    monkeypatch.setattr(pipeline, "shared_mcp", shared)
    ctx = asyncio.run(pipeline.fetch_user_context("6e7a00000000000000000006", "r1"))
    assert ctx.has_profile and ctx.experts[0]["id"] == "e1"
    assert one_off["count"] == 0
    # BUG-014: her check-in answers (get_active_recommendations) are not fetched by default.
    assert shared.session.calls == ["get_user_profile", "get_all_experts", "get_all_products"]


def test_user_context_fetches_checkin_only_when_turned_on(monkeypatch, one_off):
    from app.settings import settings

    monkeypatch.setattr(settings, "use_checkin_context", True)
    shared = FakeShared(FakeSession())
    monkeypatch.setattr(pipeline, "shared_mcp", shared)
    asyncio.run(pipeline.fetch_user_context("6e7a00000000000000000009", "r1b"))
    assert shared.session.calls == [
        "get_user_profile", "get_active_recommendations", "get_all_experts", "get_all_products"
    ]


def test_user_context_falls_back_when_no_shared_session(monkeypatch, one_off):
    monkeypatch.setattr(pipeline, "shared_mcp", FakeShared(None))
    ctx = asyncio.run(pipeline.fetch_user_context("6e7a00000000000000000007", "r2"))
    assert ctx.has_profile and one_off["count"] == 1


def test_user_context_retries_one_off_when_the_shared_session_died(monkeypatch, one_off):
    shared = FakeShared(FakeSession(fail=True), alive=False)
    monkeypatch.setattr(pipeline, "shared_mcp", shared)
    ctx = asyncio.run(pipeline.fetch_user_context("6e7a00000000000000000008", "r3"))
    assert ctx.has_profile and one_off["count"] == 1 and shared.discarded


def test_content_uses_shared_then_falls_back(monkeypatch, one_off):
    monkeypatch.setattr(pipeline, "shared_mcp", FakeShared(FakeSession()))
    assert asyncio.run(pipeline.fetch_content_context("latch", "r4")) == "Article: latch basics"
    assert one_off["count"] == 0
    dead = FakeShared(FakeSession(fail=True), alive=False)
    monkeypatch.setattr(pipeline, "shared_mcp", dead)
    assert asyncio.run(pipeline.fetch_content_context("latch", "r5")) == "Article: latch basics"
    assert one_off["count"] == 1 and dead.discarded


def test_checkin_rule_only_in_prompt_with_checkin_data():
    """BUG-014: without check-in data the prompt does not tell the model to cite one."""
    def prompt(recovery: str) -> str:
        return pipeline.build_prompt(
            pipeline.SYSTEM_PROMPT, "The user is a mother who is in postpartum week 3.", recovery,
            "", "", True, bool(recovery), "", "", "What should I eat?", "r6",
        )

    assert "RECOVERY CHECK-IN ATTRIBUTION" not in prompt("")
    assert "recently logged recovery check-in" not in prompt("")
    assert "RECOVERY CHECK-IN ATTRIBUTION" in prompt("Q: Fever? A: Yes")
