"""Real rune assets for the page: the Noto Sans Runic font and two engraved icons.

Files live in `assets/runes/` (see CREDITS.md there). Every helper returns an
empty string when its file is missing, so the page falls back to plain text.
"""

import base64
import html
import re
from pathlib import Path

RUNES_DIR = Path(__file__).with_name("assets") / "runes"
FONT_FILE = "NotoSansRunic-Regular.ttf"
FONT_FAMILY = "GeraltRunes"
RUNE_RANGE = "U+16A0-16FF"


def _directory(directory: Path | None) -> Path:
    return Path(directory) if directory is not None else RUNES_DIR


def icon_svg(name: str, size: int = 48, directory: Path | None = None) -> str:
    """Inline SVG of `name`.svg, sized and painted with the surrounding text colour."""
    path = _directory(directory) / f"{name}.svg"
    if not path.is_file():
        return ""
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r'fill="#[0-9a-fA-F]{3,6}"', 'fill="currentColor"', svg)
    return svg.replace("<svg ", f'<svg width="{size}" height="{size}" aria-hidden="true" ', 1)


def font_css(directory: Path | None = None) -> str:
    """A <style> that draws rune characters (and only them) with the rune font."""
    path = _directory(directory) / FONT_FILE
    if not path.is_file():
        return ""
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"""<style>
@font-face {{ font-family: "{FONT_FAMILY}"; unicode-range: {RUNE_RANGE}; size-adjust: 135%;
  src: url(data:font/ttf;base64,{data}) format("truetype"); }}
h1, h2, h3, .stCaption, .stButton p, .gm-runes, .gm-banner {{
  font-family: "{FONT_FAMILY}", "Source Sans Pro", "Source Sans 3", sans-serif; }}
</style>"""


def banner_html(text: str) -> str:
    """A rune stone beside a short line, under the page title."""
    return (
        '<div class="gm-banner" style="display: flex; align-items: center; gap: 10px; '
        'color: #9aa5ad; margin: -8px 0 12px;">'
        f"{icon_svg('rune-stone', size=34)}"
        f'<span style="letter-spacing: 0.04em;">ᚠᚢᚦᚨᚱᚲ · {html.escape(text)} · ᚷᚹᚺᚾᛁᛃ</span>'
        "</div>"
    )
