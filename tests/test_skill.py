"""Check the adeq-design-survey skill file: valid header, and every file it points to exists.

The skill is text for an AI assistant, so these tests only catch drift: a renamed file
or a deleted section that the skill still refers to.
"""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
SKILL = ROOT / ".agents" / "skills" / "adeq-design-survey" / "SKILL.md"
TEXT = SKILL.read_text(encoding="utf-8")


def test_header_has_name_and_description():
    head = TEXT.split("---")[1]
    assert re.search(r"^name: adeq-design-survey$", head, re.M)
    assert re.search(r"^description: .{40,}", head, re.M)


def test_files_the_skill_names_exist():
    for rel in ("example_org/agent.py", "docs/DEPLOYING.md"):
        assert rel in TEXT, rel
        assert (ROOT / rel).exists(), rel


def test_sections_the_skill_points_to_exist():
    deploying = (ROOT / "docs" / "DEPLOYING.md").read_text(encoding="utf-8")
    for n in re.findall(r"DEPLOYING\.md`, section (\d+)", TEXT):
        assert re.search(rf"^## {n}\. ", deploying, re.M), f"section {n}"


def test_skill_keeps_the_participant_rating_rule():
    assert "participant's own" in TEXT
    assert "Never infer it from the narrative" in TEXT


def test_skill_names_no_private_infrastructure():
    # The skill is published. It must not point to private services or code.
    for word in ("Firestore", "firebase", "service account", "Secret Manager"):
        assert word.lower() not in TEXT.lower(), word
