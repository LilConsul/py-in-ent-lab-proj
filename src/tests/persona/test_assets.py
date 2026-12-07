import json

import pytest

from geralt.persona.card import ASSETS_DIR, image_for_state
from geralt.persona.mood import SITUATION_PRIORITY, STATES, load_lines

LINES_PATH = ASSETS_DIR / "lines.json"


@pytest.mark.parametrize("state", STATES)
def test_every_state_has_an_image(state):
    image = image_for_state(state)
    assert image is not None
    assert image.stem == state


def test_lines_cover_all_keys():
    raw = json.loads(LINES_PATH.read_text(encoding="utf-8"))
    assert set(raw["by_state"]) == set(STATES)
    assert set(raw["by_situation"]) == set(SITUATION_PRIORITY)
    for group in (raw["by_state"], raw["by_situation"]):
        for name, lines in group.items():
            assert len(lines) >= 3, name


def test_about_100_unique_lines():
    lines = load_lines(LINES_PATH)
    every = [line for group in lines.values() for items in group.values() for line in items]
    assert 95 <= len(every) <= 130
    assert len(set(every)) == len(every)
    assert all(line.strip() and len(line) <= 120 for line in every)
