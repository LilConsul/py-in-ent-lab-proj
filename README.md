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

## Layout

```text
src/geralt/
  core/       data contract and commands between the processes   Denys
  persona/    Geralt's moods, lines, images                      Denys
  app/        Streamlit dashboard                                Denys
  sim/        plant model and collector                          Valerii
  analysis/   random events and statistics                       Michał
  charts/     Plotly figures                                     Viktoria
src/tests/<area>/  tests, same layout as src/geralt/
src/scripts/       the two commands (test, app)
```

Design: [docs/superpowers/specs/2026-12-06-geralt-design.md](docs/superpowers/specs/2026-12-06-geralt-design.md) ·
Project summary: [docs/PROJECT_SUMMARY.md](docs/PROJECT_SUMMARY.md)
