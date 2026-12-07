from datetime import datetime, timedelta, timezone

import pytest

from geralt.analysis import health
from geralt.core.contract import UNITS, validate_geralt_snapshot
from geralt.sim import events
from geralt.sim.model import PlantModel, fallback_assess

MIDNIGHT = datetime(2026, 12, 6, 0, 0, tzinfo=timezone.utc)
TICK = 120.0


def _run(model: PlantModel, hours: float) -> list[dict]:
    happened = []
    for _ in range(int(hours * 3600 / TICK)):
        happened += model.tick(TICK)
    return happened


def _snapshot(model: PlantModel) -> dict:
    now = model.sim_time.isoformat()
    return {
        "schema_version": 2,
        "kind": "geralt",
        "status": "running",
        "source_mode": "simulation",
        "started_at": now,
        "published_at": now,
        "time_scale": 120,
        "sim_time": now,
        "units": dict(UNITS),
        "points": [model.point()],
        "state": model.state(),
        "toggles": dict(model.toggles),
        "events": [],
        "last_command_id": None,
    }


def _cmd(action: str, **fields) -> dict:
    return {"id": f"id-{action}", "issued_at": MIDNIGHT.isoformat(), "action": action, **fields}


def test_point_and_state_match_the_contract():
    model = PlantModel(seed=1, sim_start=MIDNIGHT)
    _run(model, 1)
    validate_geralt_snapshot(_snapshot(model))
    assert model.point()["time"] == model.sim_time.isoformat()


def test_day_is_brighter_than_night():
    model = PlantModel(seed=1, sim_start=MIDNIGHT)
    _run(model, 2)
    assert model.point()["light"] == 0
    _run(model, 11)  # 13:00
    assert model.point()["light"] > 5000


def test_care_off_kills_geralt_within_half_a_day():
    model = PlantModel(seed=2, sim_start=MIDNIGHT)
    for toggle in list(model.toggles):
        model.apply(_cmd("set_toggle", toggle=toggle, enabled=False))
    happened = _run(model, 12)
    assert model.state()["alive"] is False
    assert [e["kind"] for e in happened].count("death") == 1


def test_care_on_keeps_him_alive():
    model = PlantModel(seed=2, sim_start=MIDNIGHT)
    happened = _run(model, 24)
    assert model.state()["alive"] is True
    assert model.state()["health"] > 50
    assert any(e["kind"] == "water" and e["source"] == "automation" for e in happened)


def test_commands_change_the_plant():
    model = PlantModel(seed=3, sim_start=MIDNIGHT)
    soil = model.point()["soil_moisture"]
    [event] = model.apply(_cmd("water_now"))
    assert (event["kind"], event["source"]) == ("water", "user")
    assert model.point()["soil_moisture"] > soil
    model.apply(_cmd("set_toggle", toggle="grow_lamp", enabled=False))
    assert model.toggles["grow_lamp"] is False
    toxicity = model.state()["toxicity"]
    model.apply(_cmd("fertilize"))
    assert model.state()["toxicity"] > toxicity
    assert model.apply(_cmd("banish_pests")) == []  # no pests yet


def test_dead_geralt_only_listens_to_revive():
    model = PlantModel(seed=3, sim_start=MIDNIGHT)
    for toggle in list(model.toggles):
        model.apply(_cmd("set_toggle", toggle=toggle, enabled=False))
    _run(model, 12)
    assert model.apply(_cmd("water_now")) == []
    [event] = model.apply(_cmd("revive"))
    assert event["kind"] == "revive"
    assert model.state()["alive"] is True and model.state()["health"] >= 40
    assert model.apply(_cmd("revive")) == []  # already alive


def test_mood_reacts_within_twenty_real_seconds(monkeypatch):
    monkeypatch.setattr(
        health, "assess", lambda c: {"mood_target": 0.0, "health_per_hour": 0.0, "notices": []}
    )
    model = PlantModel(seed=4, sim_start=MIDNIGHT)
    before = model.state()["mood"]
    _run(model, 10 * TICK / 3600)  # 10 real seconds at time_scale 120
    assert before - model.state()["mood"] >= 15


def test_same_seed_same_run():
    first, second = PlantModel(seed=5, sim_start=MIDNIGHT), PlantModel(seed=5, sim_start=MIDNIGHT)
    _run(first, 3)
    _run(second, 3)
    assert first.point() == second.point()


def test_uses_teammate_functions_when_present(monkeypatch):
    monkeypatch.setattr(
        health, "assess", lambda c: {"mood_target": 100.0, "health_per_hour": 5.0, "notices": []}
    )

    def pests_once(rng, state, sim_dt_seconds):
        if state["pests"]:
            return []
        return [
            {
                "kind": "pests_appeared",
                "source": "random",
                "detail": "Aphids",
                "effect": {"pests": "aphids"},
            }
        ]

    monkeypatch.setattr(events, "roll_events", pests_once)
    model = PlantModel(seed=6, sim_start=MIDNIGHT)
    happened = _run(model, 1)
    assert model.state()["pests"] == "aphids"
    assert happened[0]["time"] == (MIDNIGHT + timedelta(seconds=TICK)).isoformat()
    assert model.state()["mood"] > 90


@pytest.mark.parametrize(
    ("conditions", "worse"),
    [
        ({"soil_moisture": 10.0}, "soil_moisture"),
        ({"air_temperature": 30.0}, "air_temperature"),
        ({"pests": "aphids"}, "pests"),
    ],
)
def test_fallback_assess_explains_problems(conditions, worse):
    comfy = {
        "soil_moisture": 55.0,
        "light": 8000.0,
        "air_temperature": 21.0,
        "air_humidity": 50.0,
        "toxicity": 0.0,
        "pests": None,
        "daytime": True,
    }
    good = fallback_assess(comfy)
    bad = fallback_assess({**comfy, **conditions})
    assert good["mood_target"] > bad["mood_target"]
    assert good["health_per_hour"] > 0 > bad["health_per_hour"] or bad["mood_target"] < 80
    assert worse in [n["metric"] for n in bad["notices"] if n["severity"] != "ok"]


def test_a_crashing_assess_falls_back_instead_of_stopping(monkeypatch):
    from geralt.analysis import health

    def broken(conditions):
        raise KeyError("light")

    monkeypatch.setattr(health, "assess", broken)
    model = PlantModel(seed=1)
    model.tick(120)
    assert 0 <= model.health <= 100


def test_a_nan_assess_result_is_not_trusted(monkeypatch):
    from geralt.analysis import health

    monkeypatch.setattr(
        health,
        "assess",
        lambda c: {"mood_target": float("nan"), "health_per_hour": float("nan"), "notices": []},
    )
    model = PlantModel(seed=1)
    before = model.health
    model.tick(120)
    assert model.health != 100.0 or before == 100.0
    assert model.mood == model.mood  # not NaN


def test_a_crashing_roll_events_means_no_events(monkeypatch):
    from geralt.sim import events

    def broken(rng, state, dt):
        raise ValueError("oops")

    monkeypatch.setattr(events, "roll_events", broken)
    assert all(e["source"] != "random" for e in PlantModel(seed=1).tick(120))


def test_random_events_cannot_fake_their_time_or_source(monkeypatch):
    from geralt.sim import events

    monkeypatch.setattr(
        events,
        "roll_events",
        lambda rng, state, dt: [
            {
                "kind": "weather",
                "detail": "rain",
                "time": "1999-01-01T00:00:00+00:00",
                "source": "user",
            }
        ],
    )
    model = PlantModel(seed=1)
    [event] = [e for e in model.tick(120) if e["kind"] == "weather"]
    assert event["source"] == "random"
    assert event["time"] == model.sim_time.isoformat()
