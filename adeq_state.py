"""Pure helpers for the hidden state tag and the local session log.

No ADK import here, so the tests run without Google credentials.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple, Union

_STATE_RE = re.compile(r"<state>(.*?)</state>", re.DOTALL)
_FENCE_START = re.compile(r"^```(?:json)?\s*", re.IGNORECASE)
_FENCE_END = re.compile(r"\s*```$")


def extract_state(text: str) -> Tuple[str, Dict[str, Any]]:
    """Split a model reply into (visible text, state dict).

    The first <state>...</state> block is parsed as JSON. Every block is removed
    from the visible text. A block that is not valid JSON, or not an object,
    gives an empty dict.
    """
    match = _STATE_RE.search(text)
    if not match:
        return text.strip(), {}
    raw = _FENCE_END.sub("", _FENCE_START.sub("", match.group(1).strip()))
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {}
    state = parsed if isinstance(parsed, dict) else {}
    return _STATE_RE.sub("", text).strip(), state


def append_log(
    path: Union[str, Path],
    session_id: str,
    user_input: str,
    llm_response: str,
    state: Dict[str, Any],
) -> None:
    """Append one turn as a JSON line. State fields are merged into the record."""
    record: Dict[str, Any] = {
        "session_id": session_id,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "user_input": user_input,
        "llm_response": llm_response,
    }
    record.update(state)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
