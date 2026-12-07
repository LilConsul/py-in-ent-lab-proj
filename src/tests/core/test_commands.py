import json
from datetime import datetime, timedelta

import pytest

from geralt.core.commands import append_command, controls_enabled, read_new_commands


def test_append_then_read_roundtrip(tmp_path):
    path = tmp_path / "commands.jsonl"
    first = append_command(path, "set_toggle", toggle="auto_water", enabled=False)
    second = append_command(path, "water_now")
    commands, offset, problems = read_new_commands(path, 0)
    assert commands == [first, second]
    assert first["toggle"] == "auto_water" and first["enabled"] is False
    assert isinstance(first["id"], str) and first["id"] != second["id"]
    assert offset == path.stat().st_size
    assert problems == []


def test_read_from_offset_returns_only_new(tmp_path):
    path = tmp_path / "commands.jsonl"
    append_command(path, "fertilize")
    _, offset, _ = read_new_commands(path, 0)
    assert read_new_commands(path, offset)[0] == []
    third = append_command(path, "revive")
    commands, _, _ = read_new_commands(path, offset)
    assert commands == [third]


def test_partial_line_waits(tmp_path):
    path = tmp_path / "commands.jsonl"
    first_line = json.dumps({"id": "a", "action": "water_now"}) + "\n"
    path.write_bytes((first_line + '{"id": "x", "act').encode())
    commands, offset, _ = read_new_commands(path, 0)
    assert [c["id"] for c in commands] == ["a"]
    assert offset == len(first_line.encode())
    with path.open("ab") as stream:
        stream.write(b'ion": "fertilize"}\n')
    commands, _, problems = read_new_commands(path, offset)
    assert [c["action"] for c in commands] == ["fertilize"]
    assert problems == []


def test_malformed_and_unknown_lines_are_skipped(tmp_path):
    path = tmp_path / "commands.jsonl"
    lines = [
        "not json",
        json.dumps({"action": "dance"}),
        json.dumps({"id": "f", "action": "fertilize"}),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    commands, offset, problems = read_new_commands(path, 0)
    assert [c["id"] for c in commands] == ["f"]
    assert len(problems) == 2
    assert offset == path.stat().st_size


def test_missing_file_reads_nothing(tmp_path):
    assert read_new_commands(tmp_path / "none.jsonl", 7) == ([], 7, [])


@pytest.mark.parametrize(
    "action, fields",
    [
        ("dance", {}),
        ("set_toggle", {"toggle": "disco", "enabled": True}),
        ("set_toggle", {"toggle": "auto_water", "enabled": "yes"}),
    ],
)
def test_append_rejects_bad_commands(tmp_path, action, fields):
    path = tmp_path / "commands.jsonl"
    with pytest.raises(ValueError):
        append_command(path, action, **fields)
    assert not path.exists()


def test_controls_disabled_for_demo_and_stale(make_snapshot):
    live = make_snapshot()
    published = datetime.fromisoformat(live["published_at"])
    assert controls_enabled(live, published + timedelta(seconds=2)) == (True, "")
    for snapshot, now in [
        (make_snapshot(source_mode="demo"), published),
        (make_snapshot(status="completed"), published),
        (live, published + timedelta(seconds=11)),
    ]:
        enabled, reason = controls_enabled(snapshot, now)
        assert enabled is False
        assert reason
