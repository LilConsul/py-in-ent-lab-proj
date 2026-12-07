import json
from datetime import datetime, timezone

import pytest

from geralt.core.commands import append_command
from geralt.core.contract import MAX_POINTS, read_geralt_snapshot
from geralt.sim import collector as collector_module
from geralt.sim.collector import Collector, create_session, main, write_snapshot
from geralt.sim.model import PlantModel

START = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def session(tmp_path):
    return create_session(tmp_path)


@pytest.fixture
def collector(session):
    return Collector(session, PlantModel(seed=1, sim_start=START), seed=1)


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_session_folders_are_unique(tmp_path):
    first, second = create_session(tmp_path), create_session(tmp_path)
    assert first != second and first.is_dir() and second.is_dir()
    assert first.parent == tmp_path


def test_write_snapshot_is_atomic(tmp_path):
    path = tmp_path / "latest.json"
    write_snapshot(path, {"a": 1})
    write_snapshot(path, {"a": 2})
    assert _json(path) == {"a": 2}
    assert [p.name for p in tmp_path.iterdir()] == ["latest.json"]


def test_step_writes_valid_latest_and_raw(collector, session):
    for _ in range(3):
        collector.step()
    snapshot = read_geralt_snapshot(session / "latest.json")
    assert snapshot["status"] == "running"
    assert snapshot["source_mode"] == "simulation"
    assert len(snapshot["points"]) == 3
    assert len((session / "raw.jsonl").read_text(encoding="utf-8").splitlines()) == 3
    assert _json(session / "session.json")["status"] == "running"


def test_commands_apply_and_set_last_command_id(collector, session):
    collector.step()
    command = append_command(session / "commands.jsonl", "water_now")
    snapshot = collector.step()
    assert snapshot["last_command_id"] == command["id"]
    assert any(e["kind"] == "water" and e["source"] == "user" for e in snapshot["events"])


def test_bad_command_lines_are_skipped(collector, session):
    path = session / "commands.jsonl"
    path.write_text('not json\n{"id": "x", "action": "dance"}\n', encoding="utf-8")
    command = append_command(path, "set_toggle", toggle="grow_lamp", enabled=False)
    snapshot = collector.step()
    assert snapshot["toggles"]["grow_lamp"] is False
    assert snapshot["last_command_id"] == command["id"]


def test_half_written_command_waits_for_its_newline(collector, session):
    path = session / "commands.jsonl"
    path.write_text('{"id": "a", "action": "water_n', encoding="utf-8")
    assert collector.step()["last_command_id"] is None
    with path.open("a", encoding="utf-8") as stream:
        stream.write('ow"}\n')
    assert collector.step()["last_command_id"] == "a"


def test_windows_are_bounded(collector):
    for _ in range(MAX_POINTS + 10):
        snapshot = collector.step()
    assert len(snapshot["points"]) == MAX_POINTS


def _only_session(tmp_path):
    [session] = [p for p in tmp_path.iterdir() if p.is_dir()]
    return session


def test_main_runs_ticks_and_completes(tmp_path):
    code = main(["--ticks", "3", "--interval", "0", "--output", str(tmp_path)])
    assert code == 0
    session = _only_session(tmp_path)
    assert _json(session / "session.json")["status"] == "completed"
    assert _json(session / "session.json")["ticks"] == 3
    assert read_geralt_snapshot(session / "latest.json")["status"] == "completed"


def test_interrupt_marks_interrupted(tmp_path, monkeypatch):
    calls = {"n": 0}
    original = PlantModel.tick

    def tick(self, sim_dt_seconds):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt
        return original(self, sim_dt_seconds)

    monkeypatch.setattr(PlantModel, "tick", tick)
    code = main(["--ticks", "10", "--interval", "0", "--output", str(tmp_path)])
    assert code == 130
    session = _only_session(tmp_path)
    assert _json(session / "session.json")["status"] == "interrupted"
    assert read_geralt_snapshot(session / "latest.json")["status"] == "interrupted"


def test_invalid_snapshot_fails_and_keeps_the_last_good_file(tmp_path, monkeypatch):
    calls = {"n": 0}
    original = PlantModel.point

    def point(self):
        calls["n"] += 1
        result = original(self)
        if calls["n"] >= 3:
            result["mood"] = float("nan")
        return result

    monkeypatch.setattr(PlantModel, "point", point)
    code = main(["--ticks", "10", "--interval", "0", "--output", str(tmp_path)])
    assert code == 1
    session = _only_session(tmp_path)
    assert _json(session / "session.json")["status"] == "failed"
    snapshot = read_geralt_snapshot(session / "latest.json")  # still valid
    assert snapshot["status"] == "failed"
    assert len(snapshot["points"]) == 2


def test_default_output_is_the_sessions_folder():
    assert collector_module.SESSIONS_DIR.name == "sessions"


def test_write_snapshot_retries_while_a_reader_holds_the_file(tmp_path, monkeypatch):
    """Windows refuses to replace a file another process is reading at that moment."""
    from pathlib import Path

    original = Path.replace
    failures = {"left": 3}

    def busy_replace(self, target):
        if failures["left"]:
            failures["left"] -= 1
            raise PermissionError(5, "Access is denied")
        return original(self, target)

    monkeypatch.setattr(Path, "replace", busy_replace)
    write_snapshot(tmp_path / "latest.json", {"a": 1})
    assert _json(tmp_path / "latest.json") == {"a": 1}


def test_write_snapshot_gives_up_when_the_file_stays_locked(tmp_path, monkeypatch):
    from pathlib import Path

    def locked(self, target):
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(PermissionError):
        write_snapshot(tmp_path / "latest.json", {"a": 1})
    assert not (tmp_path / "latest.json.tmp").exists()


@pytest.mark.skipif(not hasattr(__import__("signal"), "SIGBREAK"), reason="Windows only")
def test_ctrl_break_marks_interrupted(tmp_path, monkeypatch):
    """`uv run app` stops the collector on Windows with CTRL_BREAK, not a hard kill."""
    import signal

    calls = {"n": 0}
    original = PlantModel.tick

    def tick(self, sim_dt_seconds):
        calls["n"] += 1
        if calls["n"] == 3:
            signal.raise_signal(signal.SIGBREAK)
        return original(self, sim_dt_seconds)

    monkeypatch.setattr(PlantModel, "tick", tick)
    code = main(["--ticks", "10", "--interval", "0", "--output", str(tmp_path)])
    assert code == 130
    assert _json(_only_session(tmp_path) / "session.json")["status"] == "interrupted"


def test_a_busy_latest_json_skips_one_publish_without_stopping(collector, session, monkeypatch):
    real = collector_module.write_snapshot
    busy = {"left": 1}

    def flaky(path, document):
        if path.name == "latest.json" and busy["left"]:
            busy["left"] -= 1
            raise PermissionError(5, "Access is denied")
        real(path, document)

    monkeypatch.setattr(collector_module, "write_snapshot", flaky)
    collector.step()
    collector.step()
    assert len(read_geralt_snapshot(session / "latest.json")["points"]) == 2


def test_finish_records_the_status_even_if_latest_json_stays_busy(collector, session, monkeypatch):
    collector.step()
    real = collector_module.write_snapshot

    def latest_locked(path, document):
        if path.name == "latest.json":
            raise PermissionError(5, "Access is denied")
        real(path, document)

    monkeypatch.setattr(collector_module, "write_snapshot", latest_locked)
    collector.finish("interrupted")
    assert _json(session / "session.json")["status"] == "interrupted"
