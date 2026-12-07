"""The witcher's medallion: a rune-ringed wolf that hums and trembles when something is wrong.

`medallion_reading` decides how worried it is; `medallion_html` draws it with CSS only
(no images, no scripts). Motion stops for people who ask the system for reduced motion.
"""

import html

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
    color = COLORS[level]
    runes = "".join(
        f'<span class="gm-rune" style="transform: rotate({i * 30}deg) translateY(-50px) '
        f'rotate({-i * 30}deg); animation-delay: {i * 0.12:.2f}s;">{rune}</span>'
        for i, rune in enumerate(RUNES)
    )
    caption = CAPTIONS[level]
    if reasons:
        caption += ": " + ", ".join(REASON_TEXT.get(r, r) for r in reasons) + "."
    return f"""
<style>
.gm-box {{ display: flex; align-items: center; gap: 18px; margin: 4px 0 12px; }}
.gm-medallion {{ position: relative; width: 120px; height: 120px; flex: none;
  border-radius: 50%; border: 3px solid {color};
  background: radial-gradient(circle, #3a3f44 0%, #1d2023 70%);
  box-shadow: 0 0 10px {color}; }}
.gm-wolf {{ position: absolute; inset: 0; display: flex; align-items: center;
  justify-content: center; font-size: 46px; }}
.gm-rune {{ position: absolute; left: 50%; top: 50%; width: 16px; height: 16px;
  margin: -8px 0 0 -8px; text-align: center; font-size: 14px; line-height: 16px;
  color: {color}; text-shadow: 0 0 4px {color}; }}
.gm-caption {{ font-size: 15px; }}
.gm-box[data-level="calm"] .gm-medallion {{ animation: gm-glow 4s ease-in-out infinite; }}
.gm-box[data-level="humming"] .gm-medallion {{ animation: gm-hum 0.5s ease-in-out infinite; }}
.gm-box[data-level="humming"] .gm-rune {{ animation: gm-flicker 1.4s ease-in-out infinite; }}
.gm-box[data-level="trembling"] .gm-medallion {{ animation: gm-shake 0.12s linear infinite; }}
.gm-box[data-level="trembling"] .gm-rune {{ animation: gm-flicker 0.5s steps(2) infinite; }}
@keyframes gm-glow {{ 50% {{ box-shadow: 0 0 18px {color}; }} }}
@keyframes gm-hum {{ 50% {{ transform: rotate(1.5deg) scale(1.02); }} }}
@keyframes gm-shake {{
  25% {{ transform: translate(-2px, 1px) rotate(-3deg); }}
  75% {{ transform: translate(2px, -1px) rotate(3deg); }} }}
@keyframes gm-flicker {{ 50% {{ opacity: 0.3; }} }}
@media (prefers-reduced-motion: reduce) {{
  .gm-medallion, .gm-rune {{ animation: none !important; }} }}
</style>
<div class="gm-box" data-level="{level}">
  <div class="gm-medallion" role="img" aria-label="{html.escape(caption)}">
    <div class="gm-wolf">🐺</div>{runes}
  </div>
  <div class="gm-caption">{html.escape(caption)}</div>
</div>
"""
