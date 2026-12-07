"""Geralt's moods: state names, visual degradation, situations and lines (spec §6–7)."""

import json
import random
from datetime import timedelta
from pathlib import Path

from geralt.core.contract import parse_time

STATES = ("happy", "fine", "grumpy", "sad", "dying", "dead")
SITUATION_PRIORITY = (
    "revived",
    "just_watered",
    "just_fertilized",
    "medallion",
    "pests",
    "toxic",
    "thirsty",
    "cold",
    "hot",
    "dark",
)
RECENT = timedelta(minutes=30)
RECENT_EVENT_SITUATIONS = {
    "revive": "revived",
    "water": "just_watered",
    "fertilize": "just_fertilized",
    "anomaly": "medallion",
}
DAYTIME_HOURS = range(7, 20)
FALLBACK_LINES = {
    "by_state": {
        "happy": ["Not bad. Not bad at all."],
        "fine": ["Hmm."],
        "grumpy": ["Something in this room annoys me. Probably everything."],
        "sad": ["I've had better contracts."],
        "dying": ["So this is how it ends. Potted."],
        "dead": ["Here lies Geralt. He was thirsty."],
    },
    "by_situation": {},
}


def mood_state(mood: float, alive: bool) -> str:
    """Map mood 0..100 to a state name; a dead plant is "dead" whatever the mood."""
    if not alive:
        return "dead"
    if mood >= 85:
        return "happy"
    if mood >= 60:
        return "fine"
    if mood >= 35:
        return "grumpy"
    if mood >= 15:
        return "sad"
    return "dying"


def visual_style(health: float, alive: bool) -> dict:
    """CSS parameters for the photo: a little smaller, greyer and drooping as health falls.

    The mood photos already show the decay, so these effects stay gentle.
    """
    if not alive:
        return {"scale": 0.85, "grayscale": 0.5, "rotate_deg": -2, "opacity": 0.9}
    share = max(0.0, min(100.0, health)) / 100
    return {
        "scale": round(0.85 + 0.15 * share, 3),
        "grayscale": round(0.5 * (1 - share), 3),
        "rotate_deg": -2 if health < 30 else 0,
        "opacity": 1.0,
    }


def detect_situations(snapshot: dict) -> list[str]:
    """Active situations, most important first (SITUATION_PRIORITY order)."""
    state = snapshot["state"]
    if not state["alive"] or not snapshot["points"]:
        return []
    point = snapshot["points"][-1]
    now = parse_time(snapshot["sim_time"])
    active = set()
    for event in snapshot["events"]:
        name = RECENT_EVENT_SITUATIONS.get(event["kind"])
        if name and timedelta(0) <= now - parse_time(event["time"]) <= RECENT:
            active.add(name)
    if state["pests"]:
        active.add("pests")
    if point["toxicity"] > 60:
        active.add("toxic")
    if point["soil_moisture"] < 25:
        active.add("thirsty")
    if point["air_temperature"] < 18:
        active.add("cold")
    if point["air_temperature"] > 27:
        active.add("hot")
    if parse_time(point["time"]).hour in DAYTIME_HOURS and point["light"] < 2000:
        active.add("dark")
    return [name for name in SITUATION_PRIORITY if name in active]


def _is_line_list(choices, allow_empty: bool = False) -> bool:
    """True for a list of non-empty strings (non-empty itself unless allow_empty)."""
    return (
        isinstance(choices, list)
        and (allow_empty or bool(choices))
        and all(isinstance(line, str) and line for line in choices)
    )


def load_lines(path: Path) -> dict:
    """Read lines.json; on a missing or malformed file use one built-in line per state."""
    try:
        lines = json.loads(Path(path).read_text(encoding="utf-8"))
        by_state, by_situation = lines["by_state"], lines.get("by_situation", {})
        if not all(_is_line_list(by_state.get(s)) for s in STATES):
            raise ValueError("every state needs a non-empty list of text lines")
        if not isinstance(by_situation, dict) or not all(
            _is_line_list(choices, allow_empty=True) for choices in by_situation.values()
        ):
            raise ValueError("by_situation must map names to lists of text lines")
    except OSError, ValueError, KeyError, TypeError, AttributeError:
        return FALLBACK_LINES
    return {"by_state": by_state, "by_situation": by_situation}


def pick_line(
    lines: dict, state: str, situations: list[str], previous: str | None, rng: random.Random
) -> str:
    """Pick a line for the first situation that has lines, else for the state.

    The same line is not repeated twice in a row unless it is the only choice.
    """
    choices = []
    if state != "dead":
        for situation in situations:
            choices = lines["by_situation"].get(situation) or []
            if choices:
                break
    if not choices:
        choices = lines["by_state"].get(state) or FALLBACK_LINES["by_state"][state]
    fresh = [line for line in choices if line != previous] or choices
    return rng.choice(fresh)
