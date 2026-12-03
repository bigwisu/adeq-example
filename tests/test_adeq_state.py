import json

import adeq_state as s


def test_extracts_state_and_strips_tag():
    text = 'A 4, so mostly aligned.\n<state>{"Tag": "QUANTIFY_V1", "V1_self": 4}</state>'
    visible, state = s.extract_state(text)
    assert visible == "A 4, so mostly aligned."
    assert state == {"Tag": "QUANTIFY_V1", "V1_self": 4}


def test_no_tag_returns_text_and_empty_state():
    visible, state = s.extract_state("Just text. ")
    assert visible == "Just text."
    assert state == {}


def test_state_only_reply_has_empty_visible_text():
    visible, state = s.extract_state('<state>{"Tag": "PROBE_V1"}</state>')
    assert visible == ""
    assert state == {"Tag": "PROBE_V1"}


def test_code_fence_inside_tag_is_removed():
    text = '<state>\n```json\n{"Tag": "PROBE_V2"}\n```\n</state>'
    assert s.extract_state(text)[1] == {"Tag": "PROBE_V2"}


def test_invalid_json_gives_empty_state_but_still_strips_tag():
    visible, state = s.extract_state("Hello <state>{not json}</state>")
    assert visible == "Hello"
    assert state == {}


def test_non_object_json_gives_empty_state():
    assert s.extract_state("x <state>[1, 2]</state>")[1] == {}


def test_append_log_writes_one_json_line_with_state_merged(tmp_path):
    path = tmp_path / "sub" / "log.jsonl"
    s.append_log(path, "sess1", "4", "A 4.", {"Tag": "QUANTIFY_V1", "V1_self": 4})
    s.append_log(path, "sess1", "Yes", "Done.", {})
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert rows[0]["session_id"] == "sess1"
    assert rows[0]["V1_self"] == 4
    assert rows[0]["Tag"] == "QUANTIFY_V1"
    assert "timestamp" in rows[0]
    assert "Tag" not in rows[1]


def test_append_log_keeps_non_ascii(tmp_path):
    path = tmp_path / "log.jsonl"
    s.append_log(path, "s", "Siap", "Sepakat — lanjut", {})
    assert "Sepakat — lanjut" in path.read_text(encoding="utf-8")
