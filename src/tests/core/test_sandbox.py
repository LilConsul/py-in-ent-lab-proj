from geralt.core.commands import append_command, read_new_commands
from geralt.core.contract import validate_geralt_snapshot
from geralt.core.sandbox import apply_commands, load_sandbox


def _cmd(action: str, **fields) -> dict:
    return {
        "id": f"id-{action}",
        "issued_at": "2026-12-06T16:00:00+00:00",
        "action": action,
        **fields,
    }


def test_no_commands_returns_the_snapshot_unchanged(make_snapshot):
    snapshot = make_snapshot()
    assert apply_commands(snapshot, []) == snapshot


def test_toggle_flips_and_logs_a_user_event(make_snapshot):
    snapshot = make_snapshot()
    result = apply_commands(snapshot, [_cmd("set_toggle", toggle="auto_water", enabled=False)])
    assert result["toggles"]["auto_water"] is False
    assert snapshot["toggles"]["auto_water"] is True  # the original is untouched
    event = result["events"][-1]
    assert (event["kind"], event["source"], event["time"]) == ("toggle", "user", result["sim_time"])
    assert result["last_command_id"] == "id-set_toggle"


def test_water_raises_soil_and_mood(make_snapshot, make_point):
    snapshot = make_snapshot(points=[make_point(0, soil_moisture=10.0, mood=20.0)])
    snapshot["state"]["mood"] = 20.0
    result = apply_commands(snapshot, [_cmd("water_now")])
    assert result["points"][-1]["soil_moisture"] > 40
    assert result["state"]["mood"] > 20
    assert result["events"][-1]["kind"] == "water"


def test_fertilize_adds_toxicity(make_snapshot):
    snapshot = make_snapshot()
    before = snapshot["state"]["toxicity"]
    result = apply_commands(snapshot, [_cmd("fertilize")] * 3)
    assert result["state"]["toxicity"] > before
    assert result["state"]["toxicity"] <= 100
    assert [e["kind"] for e in result["events"][-3:]] == ["fertilize"] * 3


def test_banish_pests_clears_them(make_snapshot):
    snapshot = make_snapshot()
    snapshot["state"]["pests"] = "aphids"
    result = apply_commands(snapshot, [_cmd("banish_pests")])
    assert result["state"]["pests"] is None
    assert result["events"][-1]["kind"] == "pests_banished"


def test_revive_brings_a_dead_geralt_back(make_snapshot):
    snapshot = make_snapshot()
    snapshot["state"].update(alive=False, health=0.0, mood=0.0)
    result = apply_commands(snapshot, [_cmd("revive")])
    assert result["state"]["alive"] is True
    assert result["state"]["health"] >= 40
    assert result["events"][-1]["kind"] == "revive"


def test_revive_does_nothing_to_a_living_geralt(make_snapshot):
    snapshot = make_snapshot()
    result = apply_commands(snapshot, [_cmd("revive")])
    assert result["state"] == snapshot["state"]
    assert result["last_command_id"] == "id-revive"


def test_result_is_still_a_valid_snapshot(make_snapshot):
    snapshot = make_snapshot()
    commands = [_cmd(a) for a in ("water_now", "fertilize", "banish_pests", "revive")] * 60
    result = apply_commands(snapshot, commands)
    validate_geralt_snapshot(result)


def test_load_sandbox_reads_commands_written_by_the_dashboard(tmp_path, make_snapshot):
    path = tmp_path / "demo" / "commands.jsonl"
    snapshot = make_snapshot()
    assert load_sandbox(snapshot, path) == snapshot  # no file yet
    written = append_command(path, "set_toggle", toggle="grow_lamp", enabled=False)
    result = load_sandbox(snapshot, path)
    assert result["toggles"]["grow_lamp"] is False
    assert result["last_command_id"] == written["id"]
    assert read_new_commands(path, 0)[0] == [written]


def test_care_raises_health(make_snapshot):
    snapshot = make_snapshot()
    snapshot["state"].update(health=20.0, pests="aphids")
    for action in ("water_now", "banish_pests"):
        result = apply_commands(snapshot, [_cmd(action)])
        assert result["state"]["health"] >= 25, action
