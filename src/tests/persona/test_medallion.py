import pytest

from geralt.persona.medallion import medallion_html, medallion_reading


def test_calm_when_nothing_is_wrong():
    assert medallion_reading("happy", []) == ("calm", [])


def test_hums_for_one_problem():
    assert medallion_reading("fine", ["just_watered", "thirsty"]) == ("humming", ["thirsty"])


@pytest.mark.parametrize(
    ("state", "situations"),
    [
        ("fine", ["medallion"]),
        ("fine", ["pests", "toxic"]),
        ("dying", []),
        ("dead", []),
    ],
)
def test_trembles_for_anomaly_many_problems_or_near_death(state, situations):
    level, reasons = medallion_reading(state, situations)
    assert level == "trembling"
    assert reasons


def test_good_situations_are_not_reasons():
    assert medallion_reading("happy", ["revived", "just_fertilized"]) == ("calm", [])


@pytest.mark.parametrize("level", ["calm", "humming", "trembling"])
def test_html_marks_level_and_has_runes(level):
    html = medallion_html(level, ["thirsty"] if level != "calm" else [])
    assert f'data-level="{level}"' in html
    assert "ᚹ" in html  # the rune ring
    assert "prefers-reduced-motion" in html


def test_html_names_the_reasons_in_words():
    html = medallion_html("trembling", ["toxic", "near_death"])
    assert "toxicity" in html.lower() and "death" in html.lower()
