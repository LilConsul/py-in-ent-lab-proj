"""Shared fixtures for all Geralt tests."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

SIM_START = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
REAL_NOW = datetime(2026, 12, 6, 16, 0, tzinfo=timezone.utc)


def _point(minutes: int, **values) -> dict:
    point = {
        "time": (SIM_START + timedelta(minutes=minutes)).isoformat(),
        "soil_moisture": 55.0,
        "light": 8000.0,
        "air_temperature": 21.0,
        "air_humidity": 48.0,
        "mood": 80.0,
        "health": 95.0,
        "toxicity": 5.0,
    }
    point.update(values)
    return point


def build_snapshot(**overrides) -> dict:
    """A minimal valid v2 snapshot: 3 points 2 sim-minutes apart, one water event."""
    points = [_point(0), _point(2), _point(4)]
    document = {
        "schema_version": 2,
        "kind": "geralt",
        "status": "running",
        "source_mode": "simulation",
        "started_at": (REAL_NOW - timedelta(minutes=5)).isoformat(),
        "published_at": REAL_NOW.isoformat(),
        "time_scale": 120,
        "sim_time": points[-1]["time"],
        "units": {
            "soil_moisture": "%",
            "light": "lux",
            "air_temperature": "C",
            "air_humidity": "%",
            "mood": "pt",
            "health": "pt",
            "toxicity": "pt",
        },
        "points": points,
        "state": {
            "mood": 80.0,
            "health": 95.0,
            "toxicity": 5.0,
            "alive": True,
            "window_open": False,
            "weather": "sunny",
            "pests": None,
        },
        "toggles": {"auto_water": True, "auto_window": True, "grow_lamp": True},
        "events": [
            {
                "time": points[1]["time"],
                "kind": "water",
                "source": "automation",
                "detail": "Soil 24% < 25%: watered",
            }
        ],
        "last_command_id": None,
    }
    document.update(deepcopy(overrides))
    return document


@pytest.fixture
def make_snapshot():
    """Factory fixture: make_snapshot(**top_level_overrides) -> a fresh valid snapshot."""
    return build_snapshot


@pytest.fixture
def make_point():
    """Factory fixture: make_point(minutes_after_sim_start, **metric_values) -> one point."""
    return _point
