# Geralt of Rivia, the Ficus

A simulated houseplant with a Streamlit dashboard. A collector process simulates
Geralt's environment (soil moisture, light, air temperature and humidity) and his
mood, health and toxicity. The dashboard shows how he feels, why, and lets you
switch his care on and off.

## Setup

Install [uv](https://docs.astral.sh/uv/), then from the project folder:

```bash
uv sync
```

## The two commands

```bash
uv run app    # collector + dashboard on http://127.0.0.1:8501 (Ctrl+C stops both)
uv run test   # all pytest tests, in parallel (extra args pass through)
```

## Demo sandbox

Until the collector exists, pick **Demo** in the sidebar. The care controls work
there: each click is written to `output/demo/commands.jsonl` (the same format the
collector will read) and its effect shows at once. **Reset the demo** forgets
the clicks. To see every mood picture, turn on **Debug → Override Geralt** in the
sidebar and move the Health slider. The wolf medallion trembles when something is wrong.

## Layout

```text
src/geralt/
  core/       data contract and commands between the processes   Denys
  persona/    Geralt's moods, lines, images, medallion           Denys
  sim/        collector loop (Denys); model and random events    Valerii
  analysis/   health rules, notices and statistics               Michał
  charts/     Plotly figures                                     Viktoria
  app/        Streamlit dashboard (first version by Denys)       Viktoria
src/tests/<area>/  tests, same layout as src/geralt/
src/scripts/       the two commands (test, app)
```

Design: [docs/superpowers/specs/2026-12-06-geralt-design.md](docs/superpowers/specs/2026-12-06-geralt-design.md) ·
Project summary: [docs/PROJECT_SUMMARY.md](docs/PROJECT_SUMMARY.md)
