"""Check that INSTRUCTION in agent.py follows the ADEQ structure and that it matches the state schema.

These checks need no API key. They catch the usual edit mistakes when a researcher
adapts the prompt: a variable with no rating step, a state tag that is not allowed,
or a stray variable name that would leak into the visible text.

They check the agent folder named by ADEQ_AGENT_DIR (default: example_org), so a
copied and edited agent can be tested with:  ADEQ_AGENT_DIR=my_org pytest -q
"""

import ast
import os
import re
from pathlib import Path

AGENT_DIR = os.getenv("ADEQ_AGENT_DIR", "example_org")


def load_instruction():
    """Read INSTRUCTION from agent.py without importing it, so no ADK or key is needed."""
    tree = ast.parse((Path(__file__).parent.parent / AGENT_DIR / "agent.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INSTRUCTION" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("INSTRUCTION not found in agent.py")


PROMPT = load_instruction()
FLOW = PROMPT.split("#### PHASE 2")[1].split("#### PHASE 3")[0]
VARIABLES = sorted(set(re.findall(r"LOOP (V\d+)", FLOW)), key=lambda v: int(v[1:]))


def allowed_tags():
    line = next(l for l in PROMPT.splitlines() if l.startswith("Allowed values for"))
    return set(re.findall(r'"([A-Za-z0-9_]+)"', line.split(":", 1)[1]))


def test_prompt_has_numbered_variables():
    # One or more variables, numbered V1, V2, ... without gaps.
    assert VARIABLES, "no 'LOOP Vn' block found in PHASE 2"
    assert VARIABLES == [f"V{i}" for i in range(1, len(VARIABLES) + 1)]


def test_every_variable_has_the_four_steps():
    for v in VARIABLES:
        assert f"PROBE_{v}, Anchor" in FLOW, v
        assert f"PROBE_{v}, Deepen" in FLOW, v
        assert f"PROBE_{v}, Elicit" in FLOW, v
        assert f"ASK_QUANTIFY_{v}" in FLOW, v
        assert f"QUANTIFY_{v}:" in FLOW, v


def test_every_rating_step_shows_buttons_and_stores_the_self_score():
    for v in VARIABLES:
        block = FLOW.split(f"LOOP {v}")[1].split("**LOOP")[0].split("#### PHASE")[0]
        assert 'gen_options("1,2,3,4,5")' in block, v
        assert f'"{v}_self"' in block, v
        assert f'"{v}_narrative"' in block, v


def test_state_tags_used_in_the_prompt_are_declared():
    declared = allowed_tags()
    used = set(re.findall(r'"Tag": "([A-Za-z0-9_]+)"', PROMPT))
    assert used <= declared, used - declared


def test_every_declared_tag_is_used():
    declared = allowed_tags()
    used = set(re.findall(r'"Tag": "([A-Za-z0-9_]+)"', PROMPT))
    assert declared <= used, declared - used


def test_prompt_forbids_variable_names_in_visible_text():
    assert "NO VARIABLE NAMES" in PROMPT


def test_flow_describes_goals_and_gives_no_question_wording():
    # Models copy quoted or question-form text. The flow must say what to find out.
    assert "?" not in FLOW


def test_prompt_has_no_sample_dialogue():
    # Sample turns invite the model to copy them. A line that starts with a speaker name
    # and a quote, such as   Sam: "..."   or   **User:** "..."   is a sample turn.
    sample_turn = re.compile(r'^\s*\**[A-Z][A-Za-z]+\**:\s*"')
    assert not [l for l in PROMPT.splitlines() if sample_turn.match(l)]


def test_prompt_forbids_copying_wording():
    assert "NO COPIED WORDING" in PROMPT
