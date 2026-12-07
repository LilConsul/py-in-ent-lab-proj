"""The witcher's medallion: a rune-ringed wolf that hums and trembles when something is wrong.

`medallion_reading` decides how worried it is; `medallion_html` draws it with CSS only
(no images, no scripts). Motion stops for people who ask the system for reduced motion.
"""

import html

from geralt.persona import runes

RUNES = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃ"
ALARMS = ("medallion", "pests", "toxic", "thirsty", "cold", "hot", "dark")
REASON_TEXT = {
    "medallion": "an anomaly in the air",
    "pests": "pests on the leaves",
    "toxic": "toxicity is high",
    "thirsty": "the soil is dry",
    "cold": "too cold",
    "hot": "too hot",
    "dark": "too dark",
    "near_death": "Geralt is near death",
    "dead": "Geralt is dead",
}
CAPTIONS = {
    "calm": "The medallion is still.",
    "humming": "The medallion hums",
    "trembling": "The medallion trembles",
}
COLORS = {"calm": "#b8c4cc", "humming": "#e0a84a", "trembling": "#e0443e"}


def medallion_reading(state: str, situations: list[str]) -> tuple[str, list[str]]:
    """Return (level, reasons): level is "calm", "humming" or "trembling"."""
    reasons = [name for name in situations if name in ALARMS]
    if state == "dying":
        reasons.append("near_death")
    elif state == "dead":
        reasons.append("dead")
    if not reasons:
        return "calm", []
    serious = "medallion" in reasons or "near_death" in reasons or "dead" in reasons
    return ("trembling" if serious or len(reasons) >= 2 else "humming"), reasons


def medallion_html(level: str, reasons: list[str]) -> str:
    """HTML and CSS for the medallion at `level`, with the reasons in words."""
    glow = COLORS[level]
    wolf = runes.icon_svg("wolf-head", size=62) or '<span style="font-size: 44px;">🐺</span>'
    ring = "".join(
        f'<span class="gm-rune" style="transform: rotate({i * 30}deg) translateY(-53px);'
        f' animation-delay: {i * 0.12:.2f}s;">{rune}</span>'
        for i, rune in enumerate(RUNES)
    )
    caption = CAPTIONS[level]
    if reasons:
        caption += ": " + ", ".join(REASON_TEXT.get(r, r) for r in reasons) + "."
    lit = "" if level == "calm" else f"color: {glow}; text-shadow: 0 0 6px {glow};"
    return f"""{runes.font_css()}
<style>
.gm-box {{ display: flex; align-items: center; gap: 18px; margin: 4px 0 12px; }}
.gm-medallion {{ position: relative; width: 128px; height: 128px; flex: none; border-radius: 50%;
  background: radial-gradient(circle at 34% 28%, #e4e7ea 0%, #a7afb5 38%, #6b737a 70%, #3d4348 100%);
  box-shadow: inset 0 2px 3px rgba(255,255,255,.5), inset 0 -4px 8px rgba(0,0,0,.55),
    0 3px 8px rgba(0,0,0,.6); }}
.gm-face {{ position: absolute; inset: 22px; border-radius: 50%; display: flex;
  align-items: center; justify-content: center; color: #c9ced2;
  background: radial-gradient(circle at 40% 35%, #5d656b 0%, #34393d 60%, #23272a 100%);
  box-shadow: inset 0 3px 6px rgba(0,0,0,.7), 0 1px 0 rgba(255,255,255,.35); }}
.gm-face svg {{ filter: drop-shadow(0 1px 0 rgba(0,0,0,.8)); }}
.gm-rune {{ position: absolute; left: 50%; top: 50%; width: 14px; height: 14px;
  margin: -7px 0 0 -7px; text-align: center; font-size: 12px; line-height: 14px;
  color: #3a4045; text-shadow: 0 1px 0 rgba(255,255,255,.45); {lit} }}
.gm-caption {{ font-size: 15px; }}
.gm-box[data-level="humming"] .gm-medallion {{ animation: gm-hum 0.6s ease-in-out infinite; }}
.gm-box[data-level="humming"] .gm-rune {{ animation: gm-flicker 1.4s ease-in-out infinite; }}
.gm-box[data-level="trembling"] .gm-medallion {{ animation: gm-shake 0.12s linear infinite; }}
.gm-box[data-level="trembling"] .gm-rune {{ animation: gm-flicker 0.5s steps(2) infinite; }}
@keyframes gm-hum {{ 50% {{ transform: rotate(1.2deg); }} }}
@keyframes gm-shake {{
  25% {{ transform: translate(-2px, 1px) rotate(-3deg); }}
  75% {{ transform: translate(2px, -1px) rotate(3deg); }} }}
@keyframes gm-flicker {{ 50% {{ opacity: 0.35; }} }}
@media (prefers-reduced-motion: reduce) {{
  .gm-medallion, .gm-rune {{ animation: none !important; }} }}
</style>
<div class="gm-box" data-level="{level}">
  <div class="gm-medallion" role="img" aria-label="{html.escape(caption)}">
    <div class="gm-runes">{ring}</div>
    <div class="gm-face">{wolf}</div>
  </div>
  <div class="gm-caption">{html.escape(caption)}</div>
</div>
"""
