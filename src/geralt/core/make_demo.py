"""Generate the demo snapshot: one simulated day of Geralt, from fine to nearly dead.

This is a small scripted model for the dashboard demo and for teammates to
develop against; it is NOT the issue 1 simulator. Regenerate the committed file with
`uv run python -m geralt.core.make_demo`.
"""

import json
import random
from datetime import datetime, timedelta, timezone
from math import pi, sin
from pathlib import Path

from geralt.core.contract import COMFORT, DEFAULT_TIME_SCALE, KIND, SCHEMA_VERSION, UNITS

DEMO_PATH = Path(__file__).with_name("demo.json")
SIM_START = datetime(2026, 12, 6, 0, 0, tzinfo=timezone.utc)
STARTED_AT = "2026-12-06T16:00:00+00:00"
PUBLISHED_AT = "2026-12-06T16:12:00+00:00"
STEP_MINUTES = 2
STEPS = 720

# (hour, kind, source, detail, effect): the scripted story of the day.
SCRIPT = [
    (5.0, "water", "automation", "Soil below 25%: auto-watered", None),
    (10.0, "weather_change", "random", "Clouds rolled in", {"weather": "cloudy"}),
    (12.0, "toggle", "user", "auto_water turned off", {"auto_water": False}),
    (12.0, "toggle", "user", "auto_window turned off", {"auto_window": False}),
    (12.5, "weather_change", "random", "The sun is back", {"weather": "sunny"}),
    (14.0, "pests_appeared", "random", "Spider mites spotted", {"pests": "spider_mite"}),
    (15.0, "fertilize", "user", "Swallow potion, dose 1", None),
    (15 + 1 / 6, "fertilize", "user", "Swallow potion, dose 2", None),
    (15 + 2 / 6, "fertilize", "user", "Swallow potion, dose 3", None),
    (
        17.0,
        "anomaly",
        "random",
        "Draft: air temperature -4 C",
        {"metric": "air_temperature", "delta": -4.0, "duration_s": 1200},
    ),
]


def _inside(metric: str, value: float) -> bool:
    low, high = COMFORT[metric]
    return value >= low and (high is None or value <= high)


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def build_demo(seed: int = 7) -> dict:
    """Return the deterministic demo snapshot for `seed`."""
    rng = random.Random(seed)
    soil, mood, health, toxicity = 32.0, 70.0, 95.0, 5.0
    weather, pests, boost = "sunny", None, 0.0
    toggles = {"auto_water": True, "auto_window": True, "grow_lamp": True}
    stuffiness, anomaly_until = 0.0, -1.0
    points, events = [], []
    script = list(SCRIPT)
    dt = STEP_MINUTES / 60

    for step in range(STEPS):
        hour = step * dt
        now = SIM_START + timedelta(minutes=step * STEP_MINUTES)
        while script and script[0][0] <= hour + 1e-9:
            _, kind, source, detail, effect = script.pop(0)
            event = {"time": now.isoformat(), "kind": kind, "source": source, "detail": detail}
            if effect:
                event["effect"] = effect
            events.append(event)
            if kind == "water":
                soil = min(75.0, soil + 38.0)
            elif kind == "weather_change":
                weather = effect["weather"]
            elif kind == "toggle":
                toggles.update(effect)
            elif kind == "pests_appeared":
                pests = effect["pests"]
            elif kind == "fertilize":
                toxicity += 23.0
                boost = 12.0
            elif kind == "anomaly":
                anomaly_until = hour + effect["duration_s"] / 3600

        daylight = max(0.0, sin(pi * (hour - 6) / 14)) if 6 <= hour <= 20 else 0.0
        sun = daylight * 12000 * (0.35 if weather == "cloudy" else 1.0)
        lamp = 1500.0 if toggles["grow_lamp"] and 7 <= hour < 20 else 0.0
        light = max(0.0, sun + lamp + (rng.gauss(0, 120) if sun + lamp > 0 else 0.0))

        if not toggles["auto_window"]:
            stuffiness = min(7.0, stuffiness + 0.6 * dt)
        temperature = 19.0 + 4.0 * daylight + stuffiness + rng.gauss(0, 0.15)
        if hour < anomaly_until:
            temperature -= 4.0
        humidity = _clamp(56.0 - 2.2 * (temperature - 19.0) + rng.gauss(0, 0.6))

        soil = max(0.0, soil - (2.0 + 0.25 * max(0.0, temperature - 21.0)) * dt)
        toxicity = max(0.0, toxicity - 2.5 * dt)
        boost = max(0.0, boost - 4.0 * dt)

        checks = [
            _inside("soil_moisture", soil),
            _inside("air_temperature", temperature),
            _inside("air_humidity", humidity),
        ]
        if 7 <= hour < 20:
            checks.append(_inside("light", light))
        target = 100.0 * sum(checks) / len(checks) + boost
        target -= 18.0 if pests else 0.0
        target -= max(0.0, toxicity - 50.0)
        target -= 25.0 if soil < 25 else 0.0
        mood = _clamp(mood + (_clamp(target) - mood) * 0.25)
        health = _clamp(health + (mood - 55.0) / 55.0 * 11.0 * dt)

        points.append(
            {
                "time": now.isoformat(),
                "soil_moisture": round(soil, 2),
                "light": round(light, 1),
                "air_temperature": round(temperature, 2),
                "air_humidity": round(humidity, 2),
                "mood": round(mood, 2),
                "health": round(health, 2),
                "toxicity": round(_clamp(toxicity), 2),
            }
        )

    last = points[-1]
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND,
        "status": "completed",
        "source_mode": "demo",
        "started_at": STARTED_AT,
        "published_at": PUBLISHED_AT,
        "time_scale": DEFAULT_TIME_SCALE,
        "sim_time": last["time"],
        "units": dict(UNITS),
        "points": points,
        "state": {
            "mood": last["mood"],
            "health": last["health"],
            "toxicity": last["toxicity"],
            "alive": last["health"] > 0,
            "window_open": False,
            "weather": weather,
            "pests": pests,
        },
        "toggles": toggles,
        "events": events,
        "last_command_id": None,
    }


def main() -> None:
    DEMO_PATH.write_text(json.dumps(build_demo(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {DEMO_PATH}")


if __name__ == "__main__":
    main()
