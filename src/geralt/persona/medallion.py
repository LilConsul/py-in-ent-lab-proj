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
    lit = "" if level == "calm" else f"color: {glow};"
    ripple = "" if level == "calm" else '<div class="gm-ripple"></div>'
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
.gm-ripple {{ position: absolute; inset: 0; border-radius: 50%; pointer-events: none;
  border: 2px solid {glow}; opacity: 0; }}
/* humming: a slow pulse; trembling: short bursts of vibration with a pause between */
.gm-box[data-level="humming"] .gm-medallion {{ animation: gm-hum 3.2s ease-in-out infinite; }}
.gm-box[data-level="humming"] .gm-rune {{ animation: gm-glow 3.2s ease-in-out infinite; }}
.gm-box[data-level="humming"] .gm-ripple {{ animation: gm-ripple 3.2s ease-out infinite; }}
.gm-box[data-level="trembling"] .gm-medallion {{ animation: gm-burst 1.8s ease-in-out infinite; }}
.gm-box[data-level="trembling"] .gm-rune {{ animation: gm-glow 1.8s ease-in-out infinite; }}
.gm-box[data-level="trembling"] .gm-ripple {{ animation: gm-ripple 1.8s ease-out infinite; }}
@keyframes gm-hum {{ 0%, 100% {{ transform: rotate(0); }} 50% {{ transform: rotate(0.8deg); }} }}
@keyframes gm-burst {{
  0% {{ transform: translate(0, 0) rotate(0); }}
  4% {{ transform: translate(-1.5px, 0) rotate(-1.2deg); }}
  8% {{ transform: translate(1.5px, 0.5px) rotate(1.2deg); }}
  12% {{ transform: translate(-1px, -0.5px) rotate(-0.8deg); }}
  16% {{ transform: translate(1px, 0) rotate(0.8deg); }}
  20% {{ transform: translate(-0.5px, 0) rotate(-0.3deg); }}
  24%, 100% {{ transform: translate(0, 0) rotate(0); }} }}
@keyframes gm-glow {{
  0%, 100% {{ opacity: 0.55; text-shadow: 0 0 2px {glow}; }}
  20% {{ opacity: 1; text-shadow: 0 0 9px {glow}; }} }}
@keyframes gm-ripple {{
  0% {{ transform: scale(1); opacity: 0.7; }}
  60%, 100% {{ transform: scale(1.4); opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{
  .gm-medallion, .gm-rune {{ animation: none !important; }}
  .gm-ripple {{ display: none; }} }}
</style>
<div class="gm-box" data-level="{level}">
  <div class="gm-medallion" role="img" aria-label="{html.escape(caption)}">
    {ripple}<div class="gm-runes">{ring}</div>
    <div class="gm-face">{wolf}</div>
  </div>
  <div class="gm-caption">{html.escape(caption)}</div>
</div>
"""
