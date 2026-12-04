"""Pin the event shape a front end must read to draw the rating buttons.

The agent only returns a tool result. A separate front end draws the buttons.
This test runs the real ADK runner with a scripted model (no API key, no network)
and checks the event that carries the button labels, and that the participant
never sees the hidden state tag. If a future ADK version changes the event
shape, this test fails and the integration notes in docs/DEPLOYING.md need review.

It tests the agent folder named by ADEQ_AGENT_DIR (default: example_org).
"""

import asyncio
import importlib
import json
import os

import pytest

pytest.importorskip("google.adk")

os.environ.setdefault("GOOGLE_API_KEY", "test")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")

from google.adk.agents.llm_agent import Agent  # noqa: E402
from google.adk.models.base_llm import BaseLlm  # noqa: E402
from google.adk.models.llm_response import LlmResponse  # noqa: E402
from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

example = importlib.import_module(os.getenv("ADEQ_AGENT_DIR", "example_org") + ".agent")


class ScriptedModel(BaseLlm):
    """Returns the next scripted list of parts on each call."""

    model: str = "scripted"
    script: list = []
    calls: int = 0

    async def generate_content_async(self, llm_request, stream=False):
        parts = self.script[min(self.calls, len(self.script) - 1)]
        object.__setattr__(self, "calls", self.calls + 1)
        yield LlmResponse(content=types.Content(role="model", parts=parts))


def run_turn(script, log_path, monkeypatch):
    monkeypatch.setattr(example, "LOG_PATH", str(log_path))
    scripted_agent = Agent(
        name="contract",
        model=ScriptedModel(script=script),
        tools=[example.gen_options],
        after_model_callback=example.after_model_callback,
        instruction="unused",
    )

    async def go():
        service = InMemorySessionService()
        runner = Runner(agent=scripted_agent, app_name="contract", session_service=service)
        await service.create_session(app_name="contract", user_id="u", session_id="s1")
        message = types.Content(role="user", parts=[types.Part(text="Hello")])
        return [e async for e in runner.run_async(user_id="u", session_id="s1", new_message=message)]

    return asyncio.run(go())


def all_parts(events):
    return [p for e in events if e.content for p in (e.content.parts or [])]


def test_button_labels_arrive_as_a_function_response_the_front_end_can_read(tmp_path, monkeypatch):
    script = [
        [
            types.Part(text='Ready to start?\n<state>{"Tag": "V0_Context"}</state>'),
            types.Part(function_call=types.FunctionCall(name="gen_options", args={"values": "Ready,Later"})),
        ],
        [types.Part(text="")],
    ]
    events = run_turn(script, tmp_path / "log.jsonl", monkeypatch)
    responses = [p.function_response for p in all_parts(events) if p.function_response]
    assert len(responses) == 1
    assert responses[0].name == "gen_options"
    # The front end parses this string as a JSON array and draws one button per item.
    assert json.loads(responses[0].response["result"]) == ["Ready", "Later"]


def test_participant_never_receives_the_state_tag(tmp_path, monkeypatch):
    script = [
        [types.Part(text='Ready to start?\n<state>{"Tag": "V0_Context"}</state>')],
    ]
    events = run_turn(script, tmp_path / "log.jsonl", monkeypatch)
    visible = " ".join(p.text for p in all_parts(events) if p.text)
    assert "Ready to start?" in visible
    assert "<state>" not in visible and "V0_Context" not in visible
    logged = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert logged["Tag"] == "V0_Context"
