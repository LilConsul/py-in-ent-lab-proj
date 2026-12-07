"""The commands.jsonl channel from the dashboard back to the collector (spec §5.2).

The dashboard appends one JSON object per line; the collector remembers a byte
offset and reads only complete new lines, so a half-written line is never lost.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from geralt.core.contract import ACTIONS, FRESH_SECONDS, TOGGLES, parse_time


def _problem(command: dict) -> str | None:
    """Return why a command is invalid, or None when it is a valid command."""
    if not isinstance(command, dict):
        return "a command must be a JSON object"
    if not isinstance(command.get("id"), str):
        return "a command needs a text id"
    action = command.get("action")
    if action not in ACTIONS:
        return f"unknown action {action!r}"
    if action == "set_toggle":
        if command.get("toggle") not in TOGGLES:
            return f"unknown toggle {command.get('toggle')!r}"
        if not isinstance(command.get("enabled"), bool):
            return "set_toggle needs a boolean 'enabled'"
    return None


def append_command(path: Path, action: str, **fields) -> dict:
    """Validate, then append one command as a single JSON line; return what was written."""
    command = {
        "id": uuid4().hex,
        "issued_at": datetime.now(timezone.utc).isoformat(),
        "action": action,
        **fields,
    }
    problem = _problem(command)
    if problem:
        raise ValueError(f"Invalid command: {problem}.")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(command) + "\n")
    return command


def read_new_commands(path: Path, offset: int) -> tuple[list[dict], int, list[str]]:
    """Read complete lines after `offset`; return (commands, new offset, problems).

    A trailing fragment without a newline stays unread until it is completed.
    Malformed or unknown lines are reported in `problems` and skipped.
    """
    try:
        with Path(path).open("rb") as stream:
            stream.seek(offset)
            data = stream.read()
    except FileNotFoundError:
        return [], offset, []
    complete, newline, _fragment = data.rpartition(b"\n")
    if not newline:
        return [], offset, []
    commands, problems = [], []
    for raw in complete.split(b"\n"):
        if not raw.strip():
            continue
        try:
            command = json.loads(raw.decode("utf-8"))
        except UnicodeDecodeError, json.JSONDecodeError:
            problems.append(f"not JSON: {raw[:60]!r}")
            continue
        problem = _problem(command)
        if problem:
            problems.append(problem)
        else:
            commands.append(command)
    return commands, offset + len(complete) + 1, problems


def controls_enabled(snapshot: dict, now: datetime) -> tuple[bool, str]:
    """Commands make sense only for a live, fresh simulation snapshot."""
    if snapshot.get("source_mode") != "simulation":
        return False, "Controls work only with a live simulation, not the demo."
    if snapshot.get("status") != "running":
        return False, f"The collector is {snapshot.get('status')}, not running."
    age = (now - parse_time(snapshot["published_at"])).total_seconds()
    if age > FRESH_SECONDS:
        return False, f"The snapshot is {age:.0f} s old; is the collector still running?"
    return True, ""
