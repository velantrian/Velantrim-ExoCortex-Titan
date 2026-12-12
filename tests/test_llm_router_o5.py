"""TITAN-O5-P1 (structural fix only): T1-T10 (TZ final §4), T8e (addendum part 2 §3), grep-control.

 Offline: httpx.AsyncClient is faked; no network, no keys.
Interpretation notes (the TZ gives a table, not code):
  * "_openai_message_text -> ''" is checked directly.
  * "_openai_compatible_chat -> LlmEmptyResponseError" is checked through a fake httpx client.
  * T8 second half ("mock save_trace at /query level") is implemented as a separate test that drives server.query.
"""

from __future__ import annotations

import asyncio
import copy
import importlib
from types import SimpleNamespace

import httpx
import pytest

import core.llm_router as router
from core.llm_router import LlmCallConfig, _openai_message_text

R = "Шаг 1: тестовое рассуждение"


def _fake_client(payload):
    class FakeAsyncClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, headers=None, json=None, **kw):
            return httpx.Response(
                200, json=copy.deepcopy(payload), request=httpx.Request("POST", url)
            )

    return FakeAsyncClient


@pytest.fixture(autouse=True)
def _egress(monkeypatch):
    monkeypatch.setenv("VELANTRIM_NETWORK_MODE", "allow")
    monkeypatch.setenv("VELANTRIM_REMOTE_DATA_MODE", "allowed")


def _cfg(provider="openrouter"):
    return LlmCallConfig(
        provider=provider, api_key="sk-synthetic-key-0000000001", model="m", max_tokens=8192
    )


def _call_chat(monkeypatch, message, finish_reason=None, provider="openrouter"):
    choice = {"message": message}
    if finish_reason:
        choice["finish_reason"] = finish_reason
    monkeypatch.setattr(httpx, "AsyncClient", _fake_client({"choices": [choice]}))
    base = {
        "openrouter": "https://openrouter.ai/api/v1",
        "openai": "https://api.openai.com/v1",
        "deepseek": "https://api.deepseek.com",
    }[provider]
    return asyncio.run(router._openai_compatible_chat(_cfg(provider), "q", "sys", base))


def _empty_err(monkeypatch, message, finish_reason=None):
    with pytest.raises(Exception) as ei:
        _call_chat(monkeypatch, message, finish_reason)
    assert type(ei.value).__name__ == "LlmEmptyResponseError"


# T1
def test_t1_empty_content_nonempty_reasoning(monkeypatch):
    m = {"content": "", "reasoning_content": R}
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)


# T2
def test_t2_content_absent(monkeypatch):
    m = {"reasoning_content": R}
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)
    m2 = {"content": None, "reasoning_content": R}
    assert _openai_message_text(m2) == ""
    _empty_err(monkeypatch, m2)


# T3
def test_t3_content_empty_list(monkeypatch):
    m = {"content": [], "reasoning_content": R}
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)


# T4
@pytest.mark.parametrize(
    "m",
    [
        {"content": "   ", "reasoning_content": R},
        {"content": [{"type": "text", "text": "  "}], "reasoning_content": R},
    ],
)
def test_t4_whitespace_only(monkeypatch, m):
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)


# T5
def test_t5_both_empty(monkeypatch):
    m = {"content": "", "reasoning_content": ""}
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)


# T6
def test_t6_content_and_reasoning(monkeypatch):
    m = {"content": "Ответ одним предложением.", "reasoning_content": "Шаг 1…"}
    assert _openai_message_text(m) == "Ответ одним предложением."
    assert _call_chat(monkeypatch, m) == "Ответ одним предложением."


# T7
def test_t7_content_list_parts(monkeypatch):
    m = {
        "content": [{"type": "text", "text": "Часть 1."}, {"type": "text", "text": "Часть 2."}],
        "reasoning_content": "…",
    }
    assert _openai_message_text(m) == "Часть 1.\nЧасть 2."
    assert _call_chat(monkeypatch, m) == "Часть 1.\nЧасть 2."


# T8a: router level through fake HTTP, for all three providers that share the function
@pytest.mark.parametrize("provider", ["openrouter", "openai", "deepseek"])
def test_t8a_end_to_end_router_level(monkeypatch, provider):
    with pytest.raises(Exception) as ei:
        _call_chat(monkeypatch, {"content": "", "reasoning_content": R}, provider=provider)
    assert type(ei.value).__name__ == "LlmEmptyResponseError"


# T8e: end-to-end through the REAL save_trace into an isolated SQLite file (addendum part 2, section 3)
def _query_with_real_db(monkeypatch, tmp_path, provider):
    import sqlite3

    srv = importlib.import_module("server")
    pipeline_mod = importlib.import_module("core.pipeline")
    memory_ops = importlib.import_module("core.memory_ops")
    events = importlib.import_module("core.event_bridge")
    truth = importlib.import_module("core.truth_policy_runtime")
    goal_stack = importlib.import_module("core.goal_stack")
    persisted = {
        "f-a": {
            "fact_id": "f-a",
            "claim": "ALPHA opens at 09:00",
            "source": "note:a",
            "confidence": 0.9,
            "claim_type": "WORLD_FACT",
            "origin_type": "USER_REPORTED",
            "epistemic_state": "Validated",
            "metadata": {},
        }
    }
    db_file = str(tmp_path / f"o5_t8e_{provider}.db")
    store = memory_ops.MemoryOpsStore(db_file)
    monkeypatch.setattr(memory_ops, "_GLOBAL_MEMORY_OPS", store)
    monkeypatch.setattr(memory_ops, "get_memory_ops", lambda db_path=None: store)
    monkeypatch.setattr(goal_stack, "_stack", None)
    monkeypatch.setattr(
        pipeline_mod,
        "retrieve",
        lambda q, k=3, domain=None: [
            {"id": "f-a", "text": "ALPHA opens at 09:00", "retrieval_score": 0.9}
        ],
    )
    monkeypatch.setattr(
        pipeline_mod, "get_fact", lambda fid: dict(persisted[fid]) if fid in persisted else None
    )
    monkeypatch.setattr(
        truth,
        "evaluate_configured_truth_policy_runtime",
        lambda *a, **k: SimpleNamespace(truth_block=None, blocks_llm=False),
    )

    async def done(**kw):
        return None

    monkeypatch.setattr(events, "on_query_completed", done)
    monkeypatch.setattr(srv, "_resolve_llm_config_for_request", lambda req: _cfg(provider))
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        _fake_client(
            {
                "choices": [
                    {"message": {"content": "", "reasoning_content": R}, "finish_reason": "length"}
                ]
            }
        ),
    )
    resp = asyncio.run(srv.query(srv.QueryRequest(query="When does it open?", use_llm=True)))
    con = sqlite3.connect(db_file)
    try:
        rows = con.execute("SELECT * FROM reasoning_traces").fetchall()
        cols = [d[0] for d in con.execute("SELECT * FROM reasoning_traces").description]
    finally:
        con.close()
    return resp, rows, cols, db_file


@pytest.mark.parametrize("provider", ["openai", "deepseek", "openrouter"])
def test_t8e_real_trace_row_has_no_reasoning(monkeypatch, tmp_path, provider):
    resp, rows, cols, db_file = _query_with_real_db(monkeypatch, tmp_path, provider)
    assert R not in (resp.llm_answer or "")
    assert (resp.llm_answer or "").startswith("[LLM error")
    # the check is a read from the database, not a mock call count
    assert all(R not in str(v) for row in rows for v in row), (cols, rows)
    answers = [dict(zip(cols, row)).get("answer") for row in rows]
    for a in answers:
        assert a in (None, "") or str(a).startswith("[LLM error"), a
    print(f"T8e {provider}: rows={len(rows)} answers={answers!r}")


# T9 (original, kept)
def test_t9_finish_reason_length_empty_content(monkeypatch):
    _empty_err(monkeypatch, {"content": "", "reasoning_content": R}, finish_reason="length")


# T10
def test_t10_reasoning_whitespace_only(monkeypatch):
    m = {"content": "", "reasoning_content": "   "}
    assert _openai_message_text(m) == ""
    _empty_err(monkeypatch, m)


# grep-control (TZ section 7, criterion 3; part 2 section 1.3)
def test_grep_control_message_text_does_not_read_reasoning_or_finish_reason():
    import inspect

    srcf = inspect.getsource(_openai_message_text)
    code = "\n".join(l for l in srcf.splitlines() if not l.strip().startswith("#"))
    assert "reasoning_content" not in code
    assert "finish_reason" not in code
