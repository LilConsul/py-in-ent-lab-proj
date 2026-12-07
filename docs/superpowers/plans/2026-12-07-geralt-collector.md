# Geralt collector and interfaces Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `uv run app` runs Geralt live: a collector process simulates him with a
stand-in model, writes session files, and applies the dashboard's commands.

**Architecture:** Core owns the collector loop (`geralt/sim/collector.py`, started by
`python -m geralt.sim`). It drives `PlantModel` (`geralt/sim/model.py`) through the
§5.3 interface. Core ships a simple stand-in `PlantModel` so the page works before
issue 1; Valerii later replaces the file's internals, keeping the interface. The
model calls `roll_events` (issue 1 stub) and `health.assess` (issue 2 stub) and falls
back to built-in behaviour while those raise `NotImplementedError`.

**Tech Stack:** Python 3.15 stdlib, pytest, Streamlit (dashboard only).

**Spec:** `docs/superpowers/specs/2026-12-06-geralt-design.md` (§4, §5.1–5.3, §6, §9 revised 2026-12-07)

## Global Constraints

- Two commands only: `uv run test`, `uv run app`.
- Session files in `output/sessions/<UTC stamp>_<8 hex>/`: `raw.jsonl`, `latest.json`, `commands.jsonl`, `session.json`.
- `latest.json` passes `validate_geralt_snapshot`; at most 720 points and 200 events; `source_mode: "simulation"`.
- Default `time_scale` 120; one tick per real second (2 simulated minutes).
- Controls are live only while `status: "running"` and `published_at` is < 10 s old.
- Comfort ranges come from `contract.COMFORT`; no copies.

## Review Focus

1. The collector is stopped with Ctrl+C: `session.json` and `latest.json` end with `status: "interrupted"`.
2. The model produces an invalid snapshot (NaN, mood 120): the collector stops with `status: "failed"` and a non-zero exit, instead of writing a file the page rejects.
3. A malformed or unknown line in `commands.jsonl` is skipped; the next valid command still applies.
4. `latest.json` is replaced atomically: no `.tmp` file is left behind, and a reader never sees half a file.
5. Commands other than revive do nothing while Geralt is dead, yet `last_command_id` still advances so the page stops showing "pending".

---

### Task 1: Interface stubs

**Files:**
- Move: `src/geralt/analysis/events.py` → `src/geralt/sim/events.py` (docstring: issue 1, owner Valerii)
- Create: `src/geralt/analysis/health.py`
- Modify: `src/tests/core/test_demo.py` (import path, stub test)

**Interfaces:**
- Produces: `geralt.sim.events.roll_events(rng, state, sim_dt_seconds) -> list[dict]` (raises `NotImplementedError`); `geralt.analysis.health.assess(conditions: dict) -> dict` (raises `NotImplementedError`), docstrings copied from spec §5.3.

- [ ] Test: `test_stubs_raise_not_implemented` imports from the new paths and expects `NotImplementedError` from `roll_events`, `assess({})` and `analyze({})`.
- [ ] Run `uv run test src/tests/core/test_demo.py`: FAIL (import error).
- [ ] Move the file, create `health.py`.
- [ ] Run again: PASS. Commit.

### Task 2: Stand-in plant model

**Files:**
- Create: `src/geralt/sim/model.py`
- Test: `src/tests/sim/test_model.py`

**Interfaces:**
- Consumes: `roll_events`, `assess` (Task 1); `COMFORT`, `TOGGLES` from contract.
- Produces: `PlantModel(seed: int, sim_start: datetime)` with `sim_time`, `toggles`, `apply(command) -> list[dict]`, `tick(sim_dt_seconds: float) -> list[dict]`, `point() -> dict`, `state() -> dict`; `fallback_assess(conditions) -> dict` (same shape as `assess`).

- [ ] Tests (each a function in `test_model.py`):
  - `test_point_and_state_match_the_contract`: a snapshot built from `point()`/`state()`/`toggles` passes `validate_geralt_snapshot`.
  - `test_day_is_brighter_than_night`: light at 13:00 > 5000, at 02:00 == 0 (grow lamp off).
  - `test_care_off_kills_geralt_within_a_day`: all toggles off, 12 h of 120 s ticks → `state()["alive"] is False`, one `death` event.
  - `test_care_on_keeps_him_alive`: all toggles on, 24 h → alive, health > 50, at least one `water` event with source `automation`.
  - `test_commands`: `water_now` raises soil and returns a `water`/`user` event; `set_toggle` changes `toggles`; `fertilize` adds toxicity; `banish_pests` clears pests; `revive` brings back a dead plant with health ≥ 40; commands other than revive do nothing when dead (Review Focus 5).
  - `test_mood_reacts_within_twenty_real_seconds`: from comfort to dry soil, 10 ticks of 120 s move mood by at least 15 points.
  - `test_same_seed_same_run`: two models with seed 3 give equal points after 100 ticks.
  - `test_uses_teammate_functions_when_present(monkeypatch)`: patched `assess` returning `mood_target 100` drives mood up; patched `roll_events` returning a `pests_appeared` event with effect sets pests.
- [ ] Run: FAIL (no module).
- [ ] Implement. Pacing values: soil dries `6 + 0.5·max(0, T−21)` %/h; auto-water at soil < 25 adds 40; mood moves towards `mood_target` with a 20-simulated-minute time constant; `fallback_assess` gives `mood_target = 100·share_in_comfort − 20 (pests) − (toxicity−60 if > 60) − 25 (soil < 25)` and `health_per_hour = (mood_target − 50) / 50 · 15`; toxicity decays 2.5/h; auto-window opens above 24 °C and closes below 21 °C. Catch only `NotImplementedError` from teammate functions.
- [ ] Run: PASS. Commit.

### Task 3: Collector loop

**Files:**
- Create: `src/geralt/sim/collector.py`, `src/geralt/sim/__main__.py`
- Test: `src/tests/sim/test_collector.py`

**Interfaces:**
- Consumes: `PlantModel` (Task 2); `read_new_commands`, `validate_geralt_snapshot`, `SESSIONS_DIR`, limits from core.
- Produces: `create_session(parent: Path) -> Path`; `write_snapshot(path: Path, document: dict) -> None` (atomic via `<name>.tmp`); `Collector(session: Path, model, time_scale: int = 120)` with `step() -> dict` (one tick: commands → model → raw line → latest.json) and `finish(status: str) -> None`; `main(argv: list[str] | None = None) -> int` with `--seed`, `--time-scale`, `--interval` (real seconds, default 1.0), `--ticks` (stop after N, for tests), `--output` (default `SESSIONS_DIR`).

- [ ] Tests:
  - `test_session_folders_are_unique`: two `create_session` calls give two new folders under `tmp_path`.
  - `test_write_snapshot_is_atomic`: result reads back equal; no `.tmp` left (Review Focus 4).
  - `test_step_writes_valid_latest_and_raw`: three steps → `read_geralt_snapshot(latest)` succeeds, `status == "running"`, three points, `raw.jsonl` has three lines.
  - `test_commands_apply_and_set_last_command_id`: append `water_now` with `append_command`, step → `last_command_id` equals its id, a `water`/`user` event exists.
  - `test_bad_command_lines_are_skipped` (Review Focus 3).
  - `test_windows_are_bounded`: 730 steps → 720 points.
  - `test_main_runs_ticks_and_completes`: `main(["--ticks", "3", "--interval", "0", "--output", str(tmp_path)])` returns 0; `session.json` and `latest.json` say `completed`.
  - `test_interrupt_marks_interrupted(monkeypatch)`: model `tick` raising `KeyboardInterrupt` → exit code 130, status `interrupted` (Review Focus 1).
  - `test_invalid_snapshot_fails(monkeypatch)`: `point()` returning `mood` NaN → `main` returns 1, status `failed`, the last good `latest.json` stays (Review Focus 2).
- [ ] Run: FAIL.
- [ ] Implement. `session.json`: `session_id`, `started_at`, `finished_at`, `status`, `seed`, `time_scale`, `ticks`. The loop paces with `time.monotonic()` so a slow tick does not drift.
- [ ] Run: PASS. Commit.

### Task 4: `uv run app` goes live

**Files:**
- Modify: `src/geralt/app/dashboard.py` (default source), `src/scripts/dev-utils.py` (docstring), `README.md`
- Test: `src/tests/app/test_dashboard.py`

- [ ] Test `test_running_session_is_the_default_source`: with `SESSIONS_DIR` patched to a folder holding a running session, the first run selects it (not Demo).
- [ ] Run: FAIL. Implement: the sidebar's default is the newest session whose `latest.json` has `status: "running"`, else Demo.
- [ ] Run the full suite; start `uv run app` and check in the browser that the session is selected, values change every second, and a click on Water now shows up in the journal. Commit.
