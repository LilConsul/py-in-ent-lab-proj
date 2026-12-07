import shutil

from geralt.persona import runes
from geralt.persona.medallion import medallion_html


def test_icon_svg_is_inline_and_takes_the_text_colour():
    svg = runes.icon_svg("wolf-head", size=64)
    assert svg.startswith("<svg") and 'width="64"' in svg
    assert 'fill="currentColor"' in svg and 'fill="#000"' not in svg


def test_missing_icon_gives_empty_text(tmp_path):
    assert runes.icon_svg("no-such-icon", directory=tmp_path) == ""


def test_font_css_embeds_the_rune_font_for_runes_only():
    css = runes.font_css()
    assert "@font-face" in css and "base64," in css
    assert "U+16A0-16FF" in css


def test_font_css_without_font_is_empty(tmp_path):
    assert runes.font_css(directory=tmp_path) == ""


def test_medallion_uses_the_wolf_icon():
    html = medallion_html("calm", [])
    assert "<svg" in html and "🐺" not in html


def test_medallion_falls_back_to_emoji_without_icon(tmp_path, monkeypatch):
    shutil.copy(runes.RUNES_DIR / "NotoSansRunic-Regular.ttf", tmp_path)
    monkeypatch.setattr(runes, "RUNES_DIR", tmp_path)
    assert "🐺" in medallion_html("calm", [])


def test_banner_shows_the_rune_stone():
    html = runes.banner_html("A witcher in a pot.")
    assert "<svg" in html and "A witcher in a pot." in html
