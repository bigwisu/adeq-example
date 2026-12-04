"""Test the ADK callback with stand-in objects. Skipped when google-adk is not installed."""

import importlib
import json
import os
from types import SimpleNamespace

import pytest

pytest.importorskip("google.adk")

os.environ.setdefault("GOOGLE_API_KEY", "test")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")

# Tests the agent folder named by ADEQ_AGENT_DIR (default: example_org).
# The copy must keep the names LOG_PATH and after_model_callback.
agent = importlib.import_module(os.getenv("ADEQ_AGENT_DIR", "example_org") + ".agent")


def make(reply_text, user_text="4"):
    part = SimpleNamespace(text=reply_text)
    response = SimpleNamespace(content=SimpleNamespace(parts=[part]))
    ctx = SimpleNamespace(
        user_content=SimpleNamespace(parts=[SimpleNamespace(text=user_text)]),
        _invocation_context=SimpleNamespace(session=SimpleNamespace(id="s1")),
    )
    return ctx, response, part


def read_log(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]


def test_strips_state_shows_text_and_logs(tmp_path, monkeypatch):
    log = tmp_path / "log.jsonl"
    monkeypatch.setattr(agent, "LOG_PATH", str(log))
    ctx, resp, part = make('A 4.\n<state>{"Tag": "QUANTIFY_V1", "V1_self": 4}</state>')
    out = agent.after_model_callback(ctx, resp)
    assert out is resp
    assert part.text == "A 4."
    row = read_log(log)[0]
    assert row["V1_self"] == 4 and row["session_id"] == "s1" and row["user_input"] == "4"


def test_state_only_reply_is_logged_and_suppressed(tmp_path, monkeypatch):
    log = tmp_path / "log.jsonl"
    monkeypatch.setattr(agent, "LOG_PATH", str(log))
    ctx, resp, _ = make('<state>{"Tag": "PROBE_V1"}</state>')
    assert agent.after_model_callback(ctx, resp) is None
    assert read_log(log)[0]["Tag"] == "PROBE_V1"


def test_plain_reply_is_passed_through_without_a_log_line(tmp_path, monkeypatch):
    log = tmp_path / "log.jsonl"
    monkeypatch.setattr(agent, "LOG_PATH", str(log))
    ctx, resp, part = make("Just text.")
    assert agent.after_model_callback(ctx, resp) is resp
    assert part.text == "Just text."
    assert not log.exists()


def test_tool_call_turn_without_text_is_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "LOG_PATH", str(tmp_path / "log.jsonl"))
    ctx, _, _ = make("x")
    resp = SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(text=None)]))
    assert agent.after_model_callback(ctx, resp) is resp
