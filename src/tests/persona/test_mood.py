import json
import random
from datetime import timedelta

import pytest

from geralt.core.contract import parse_time
from geralt.persona.mood import (
    STATES,
    detect_situations,
    load_lines,
    mood_state,
    pick_line,
    visual_style,
)


@pytest.mark.parametrize(
    "mood, expected",
    [
        (85, "happy"),
        (84.9, "fine"),
        (60, "fine"),
        (59.9, "grumpy"),
        (35, "grumpy"),
        (34.9, "sad"),
        (15, "sad"),
        (14.9, "dying"),
    ],
)
def test_mood_state_thresholds(mood, expected):
    assert mood_state(mood, alive=True) == expected


def test_dead_overrides_mood():
    assert mood_state(90, alive=False) == "dead"


def test_visual_style():
    assert visual_style(100, True) == {
        "scale": 1.0,
        "grayscale": 0.0,
        "rotate_deg": 0,
        "opacity": 1.0,
    }
    # The photos already show the decay, so the CSS only hints at it (2026-12-07).
    weak = visual_style(20, True)
    assert weak["scale"] == pytest.approx(0.88)
    assert weak["grayscale"] == pytest.approx(0.4)
    assert weak["rotate_deg"] == -2
    assert visual_style(80, False) == {
        "scale": 0.85,
        "grayscale": 0.5,
        "rotate_deg": -2,
        "opacity": 0.9,
    }


def _snapshot_at_13(make_snapshot, make_point, **state):
    point = make_point(60, soil_moisture=20, air_temperature=16, toxicity=70, light=1000)
    snapshot = make_snapshot(points=[point], sim_time=point["time"], events=[])
    snapshot["state"].update(state)
    return snapshot


def test_detect_situations_from_state_and_point(make_snapshot, make_point):
    snapshot = _snapshot_at_13(make_snapshot, make_point, pests="aphids")
    assert detect_situations(snapshot) == ["pests", "toxic", "thirsty", "cold", "dark"]


def test_recent_events_win(make_snapshot, make_point):
    snapshot = _snapshot_at_13(make_snapshot, make_point)
    sim_time = parse_time(snapshot["sim_time"])

    def water_event(minutes_before):
        time = (sim_time - timedelta(minutes=minutes_before)).isoformat()
        return {"time": time, "kind": "water", "source": "user", "detail": "watered"}

    snapshot["events"] = [water_event(10)]
    assert detect_situations(snapshot)[0] == "just_watered"
    snapshot["events"] = [water_event(31)]
    assert "just_watered" not in detect_situations(snapshot)


def test_dead_has_no_situations(make_snapshot, make_point):
    snapshot = _snapshot_at_13(make_snapshot, make_point, pests="aphids", alive=False)
    assert detect_situations(snapshot) == []


LINES = {
    "by_state": {state: [f"{state} line"] for state in STATES},
    "by_situation": {"thirsty": ["a", "b"], "cold": []},
}


def test_pick_line_prefers_situation_and_avoids_repeat():
    for seed in range(20):
        assert pick_line(LINES, "fine", ["thirsty"], "a", random.Random(seed)) == "b"
    assert pick_line(LINES, "fine", [], None, random.Random(1)) == "fine line"


def test_pick_line_falls_back_to_state_when_situation_empty():
    assert pick_line(LINES, "grumpy", ["cold"], None, random.Random(1)) == "grumpy line"


def test_pick_line_repeats_when_it_is_the_only_line():
    assert pick_line(LINES, "fine", [], "fine line", random.Random(1)) == "fine line"


@pytest.mark.parametrize("content", [None, '{"by_state": 3}', "not json"])
def test_fallback_lines_when_file_missing(tmp_path, content):
    path = tmp_path / "lines.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    lines = load_lines(path)
    for state in STATES:
        assert lines["by_state"][state][0]


def test_load_lines_reads_valid_file(tmp_path):
    path = tmp_path / "lines.json"
    path.write_text(json.dumps(LINES), encoding="utf-8")
    assert load_lines(path)["by_situation"]["thirsty"] == ["a", "b"]


def _valid_lines() -> dict:
    return {"by_state": {s: [f"{s} line"] for s in STATES}, "by_situation": {"thirsty": ["a"]}}


@pytest.mark.parametrize(
    "breakage",
    [
        lambda d: d["by_situation"].update(thirsty="Water me, witcher"),
        lambda d: d["by_situation"].update(thirsty=[42]),
        lambda d: d["by_state"].update(happy=[42]),
        lambda d: d["by_state"].update(happy="Fine day"),
    ],
)
def test_fallback_lines_when_values_are_wrongly_typed(tmp_path, breakage):
    document = _valid_lines()
    breakage(document)
    path = tmp_path / "lines.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    lines = load_lines(path)
    for group in (lines["by_state"], lines["by_situation"]):
        for choices in group.values():
            assert isinstance(choices, list)
            assert all(isinstance(line, str) and line for line in choices)
