"""Show that the structure tests catch the edit mistakes they claim to catch.

A researcher who adapts the prompt relies on tests/test_prompt_structure.py to catch
slips. This file proves that reliance: it adds a fourth variable to a copy of the
example (the adapted copy must pass), then breaks the copy in seven ways and
checks that each break makes the structure tests fail.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SOURCE = (ROOT / "example_org" / "agent.py").read_text(encoding="utf-8")

NEW_LOOP = """
**LOOP V4: Workload pressure (a barrier: 5 = very high pressure)**

- **PROBE_V4, Anchor:** Find one recent day when the amount of work felt like too much.
  *(State: `{"Tag": "PROBE_V4"}`)*
- **PROBE_V4, Deepen:** Find out what was on the plate and who or what added to it.
- **PROBE_V4, Elicit:** Find out what the participant would take off the plate first.
- **ASK_QUANTIFY_V4:** Reflect their point in one sentence. Ask how heavy the workload is in a typical week. Scale ends: 1 = very light, 5 = very heavy. A high number is a bad result.
  *(Execute: `gen_options("1,2,3,4,5")` then stop)*
- **QUANTIFY_V4:** After the button press, reply briefly and warmly, then move to the close.
  *(State: `{"Tag": "QUANTIFY_V4", "V4_self": [n], "V4_narrative": "..."}`)*
"""


def adapted(text):
    """The example with a fourth variable added, as a researcher or the skill would do it."""
    text = text.replace('"QUANTIFY_V3"`.', '"QUANTIFY_V3"`, `"PROBE_V4"`, `"QUANTIFY_V4"`.')
    return text.replace("\n#### PHASE 3: CLOSE", NEW_LOOP + "\n#### PHASE 3: CLOSE", 1)


MISTAKES = {
    "tag used but not declared": lambda s: s.replace('`"PROBE_V4"`, `"QUANTIFY_V4"`.', '`"PROBE_V4"`.'),
    "Deepen step missing": lambda s: s.replace("PROBE_V4, Deepen", "PROBE_V4, Dig"),
    "no buttons on the rating step": lambda s: re.sub(
        r'(ASK_QUANTIFY_V4.*?\n)\s*\*\(Execute: `gen_options\("1,2,3,4,5"\)` then stop\)\*', r"\1", s, flags=re.S
    ),
    "narrative key missing": lambda s: s.replace('"V4_narrative"', '"V4_note"'),
    "question written into the flow": lambda s: s.replace(
        "Find out what was on the plate", "Find out what was on the plate?"
    ),
    "sample dialogue added": lambda s: s.replace("### BASE KNOWLEDGE", 'Sam: "Hi there"\n### BASE KNOWLEDGE'),
    "variable numbering has a gap": lambda s: s.replace("LOOP V4", "LOOP V5"),
}


def run_structure_tests(agent_dir):
    env = {**os.environ, "ADEQ_AGENT_DIR": str(agent_dir)}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_prompt_structure.py"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def make_copy(tmp_path, text):
    folder = tmp_path / "copy_org"
    folder.mkdir()
    (folder / "agent.py").write_text(text, encoding="utf-8")
    return folder


def test_adapted_copy_with_a_fourth_variable_passes(tmp_path):
    result = run_structure_tests(make_copy(tmp_path, adapted(SOURCE)))
    assert result.returncode == 0, result.stdout[-800:]


@pytest.mark.parametrize("name", sorted(MISTAKES))
def test_each_edit_mistake_is_caught(tmp_path, name):
    broken = MISTAKES[name](adapted(SOURCE))
    assert broken != adapted(SOURCE), f"mutation '{name}' changed nothing"
    result = run_structure_tests(make_copy(tmp_path, broken))
    assert result.returncode != 0, f"structure tests did not catch: {name}"
