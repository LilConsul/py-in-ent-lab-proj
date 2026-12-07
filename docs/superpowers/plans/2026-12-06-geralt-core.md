# Geralt Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the core of "Geralt the Ficus": the data contract, the command
channel, the demo snapshot, Geralt's persona (images, lines, mood → visuals),
and the dashboard page with care controls and debug overrides, plus stubs for
the three teammate issues.

**Architecture:** One package `src/geralt/` with a subpackage per area
(spec §4a). The Streamlit page `geralt/app/dashboard.py` reads a v2 snapshot
(`latest.json`), validated by `geralt/core/contract.py`, and appends commands
to `commands.jsonl` next to it via `geralt/core/commands.py`. Persona logic is
pure functions in `geralt/persona/`. Teammate modules exist
as stubs that raise `NotImplementedError`, and the page degrades gracefully
when it meets one.

**Tech Stack:** Python 3.15, Streamlit ≥1.37, pytest + pytest-xdist (parallel), uv.

**Spec:** `docs/superpowers/specs/2026-12-06-geralt-design.md`

## Global Constraints

- Layout: code in `src/geralt/<area>/`, its tests next to it in
  `src/geralt/<area>/tests/test_*.py` (plain pytest functions and fixtures, no
  `unittest` classes). Project-level tests live in `tests/`. Do not add project commands: there are exactly two, `uv run test`
  and `uv run app` (already in `pyproject.toml` and `scripts/`).
- A new subpackage must also be listed in `[tool.setuptools] packages` in `pyproject.toml`.
- Imports are absolute: `from geralt.core.contract import COMFORT`.
- Ruff line length is 100; `uv run ruff check .` and `uv run ruff format --check .` pass.
- Snapshot: `schema_version: 2`, `kind: "geralt"`, at most 720 points and 200 events.
- Mood, health and toxicity are always 0..100.
- Comfort ranges: soil 40–70 %, air temperature 18–24 °C, air humidity
  40–60 %, daytime light ≥ 5 000 lux.
- Mood states: `happy` ≥85, `fine` 60–85, `grumpy` 35–60, `sad`
  15–35, `dying` <15 while alive, `dead` when not alive.
- Health visuals: scale = 0.55 + 0.45·h/100; grayscale = 1 − h/100; rotate −6°
  when h < 30; dead → grayscale 1, opacity 0.5, scale 0.55.
- Lines: English, original wording, no quotes from Witcher games or books.
  About 100 in total.
- No runtime AI and no new runtime dependencies in this plan. Plotly belongs to issue 3.
- Daytime for the `dark` situation is simulated hours 07:00–19:59 *(plan
  decision; the spec says "daytime" without hours)*.

## Review Focus

1. **A half-written last line in `commands.jsonl`** (the dashboard is
   mid-write) is not consumed, and the offset stays before it. → Task 2 test
   `test_partial_line_waits`.
2. **A snapshot with NaN, out-of-range mood, or unsorted points** is rejected
   with `ValueError`, and the page keeps the last good view. → Task 1 tests
   `test_rejects_nan_value`, `test_rejects_mood_out_of_range`,
   `test_rejects_unsorted_points`.
3. **`lines.json` missing or malformed** still produces a line for every
   state. → Task 4 test `test_fallback_lines_when_file_missing`.
4. **A state image missing on disk** falls back to another image, then to no
   image (the card shows an emoji). → Task 4 test `test_image_fallback_chain`.
5. **Clicking a control while viewing the demo or a stale session** must not
   write commands. → Task 2 test `test_controls_disabled_for_demo_and_stale`,
   Task 6 test `test_demo_controls_disabled`.

---

### Task 1: Snapshot contract (`geralt/core/contract.py`)

**Files:**
- Create: `src/geralt/core/contract.py`
- Test: `src/geralt/core/tests/test_contract.py`

**Interfaces:**
- Produces constants:
  - `SCHEMA_VERSION = 2`
  - `KIND = "geralt"`
  - `MAX_POINTS = 720`, `MAX_EVENTS = 200`
  - `DEFAULT_TIME_SCALE = 120`, `FRESH_SECONDS = 10`
  - `METRICS = ("soil_moisture", "light", "air_temperature", "air_humidity", "mood", "health", "toxicity")`
  - `UNITS = {"soil_moisture": "%", "light": "lux", "air_temperature": "C", "air_humidity": "%", "mood": "pt", "health": "pt", "toxicity": "pt"}`
  - `COMFORT = {"soil_moisture": (40.0, 70.0), "air_temperature": (18.0, 24.0), "air_humidity": (40.0, 60.0), "light": (5000.0, None)}`
  - `TOGGLES = ("auto_water", "auto_window", "grow_lamp")`
  - `ACTIONS = ("set_toggle", "water_now", "fertilize", "banish_pests", "revive")`
  - `EVENT_KINDS = ("water", "fertilize", "window_open", "window_close", "toggle", "weather_change", "pests_appeared", "pests_banished", "anomaly", "death", "revive")`
  - `EVENT_SOURCES = ("user", "automation", "random")`
  - `WEATHER = ("sunny", "cloudy", "heatwave")`
  - `PESTS = ("spider_mite", "aphids")`
  - `PROJECT_ROOT = Path(__file__).resolve().parents[3]`, `SESSIONS_DIR = PROJECT_ROOT / "output" / "sessions"`
- Produces functions:
  - `validate_geralt_snapshot(document: dict) -> dict` returns the document, or raises `ValueError`.
  - `read_geralt_snapshot(path: Path) -> dict`
  - `find_geralt_snapshots(sessions_dir: Path) -> list[Path]` returns `latest.json` paths whose top-level `kind == "geralt"`, newest folder first; unreadable files are skipped.

- [ ] **Step 1: Write failing tests.** A helper `make_snapshot(**overrides)`
  builds a minimal valid snapshot: 3 points at 2-minute sim steps, the state,
  all toggles `True`, one `water` event, `last_command_id: None`. Tests:
  - `test_valid_snapshot_passes`: returns the same dict.
  - `test_rejects_wrong_kind_or_version`: `kind="room"` and `schema_version=1` raise `ValueError`.
  - `test_rejects_nan_value`: a point with `soil_moisture=float("nan")` raises.
  - `test_rejects_mood_out_of_range`: a point with mood 101 raises, and `state.mood=-1` raises.
  - `test_rejects_unsorted_points`: swapping the times of two points raises.
  - `test_rejects_too_many_points`: 721 points raise.
  - `test_rejects_unknown_event_kind_and_toggle`: event kind `"party"` raises, and toggle key `"disco"` raises.
  - `test_extra_keys_allowed`: an extra top-level key `"foo"` passes.
  - `test_read_rejects_oversized_file`: a file over 8 MiB raises `ValueError`.
  - `test_find_geralt_snapshots_filters_kind`: in a temp dir, `a/latest.json` (geralt),
    `b/latest.json` (`kind: "room"`), and `c/latest.json` (invalid JSON) give `[a/latest.json]`.
- [ ] **Step 2:** Run `uv run test src/geralt/core/tests/test_contract.py`. Expected: fails with ImportError.
- [ ] **Step 3: Implement.**
  - Validate exactly the fields in spec §5.1: enums, finite numbers, 0..100
    for mood/health/toxicity (in both points and state), ISO times with a
    timezone, points and events sorted by time, list caps, and `toggles`
    having exactly the `TOGGLES` keys with bool values.
  - Wrap `KeyError`/`TypeError` in `ValueError`.
  - Private helpers in the same module: `_instant(text: str) -> datetime` (ISO
    with a timezone, else `ValueError`) and `_finite(value) -> bool` (a real
    int/float, not bool, finite). Task 4 imports `_instant` too, as `parse_time`
    (export it under that public name).
  - Max file size for `read_geralt_snapshot` is 8 MiB.
- [ ] **Step 4:** Run the same command. Expected: all pass. Also run `uv run test`.
- [ ] **Step 5: Commit:** `feat: add Geralt v2 snapshot contract`.

### Task 2: Command channel and control gating

**Files:**
- Create: `src/geralt/core/commands.py`
- Test: `src/geralt/core/tests/test_commands.py`

**Interfaces:**
- Produces:
  - `append_command(path: Path, action: str, **fields) -> dict` writes one JSON line
    (`id` = uuid4 hex, `issued_at` = real UTC ISO, `action`, fields), opened in
    append mode with `newline="\n"`, and returns the written dict. It raises
    `ValueError` for an unknown action, a `set_toggle` without a valid
    `toggle`, or a non-bool `enabled`.
  - `read_new_commands(path: Path, offset: int) -> tuple[list[dict], int, list[str]]`
    returns (valid commands, the new byte offset, problem messages). A missing
    file gives `([], offset, [])`.
  - `controls_enabled(snapshot: dict, now: datetime) -> tuple[bool, str]`
    returns `(enabled, reason)`.

- [ ] **Step 1: Write failing tests:**
  - `test_append_then_read_roundtrip`: append `set_toggle(auto_water, False)`
    and `water_now`. Reading from 0 returns both in order, and the offset
    equals the file size.
  - `test_read_from_offset_returns_only_new`: a second read at the returned offset gives `[]`; after one more append, it gives exactly that one.
  - `test_partial_line_waits`: write a valid line plus `'{"id": "x", "act'`
    with no newline. Read gives 1 command, and the offset equals the length of
    the first line. After the rest of the line and `\n` are appended, the next
    read returns the second command.
  - `test_malformed_and_unknown_lines_are_skipped`: lines `not json`,
    `{"action": "dance"}` and a valid `fertilize` give 1 command and 2
    problems, and the offset passes all three lines.
  - `test_append_rejects_bad_commands`: `append_command(p, "dance")`,
    `append_command(p, "set_toggle", toggle="disco", enabled=True)` and
    `append_command(p, "set_toggle", toggle="auto_water", enabled="yes")` raise
    `ValueError`, and the file is not created.
  - `test_controls_disabled_for_demo_and_stale`:
    - `source_mode="demo"` gives `(False, …)`;
    - `status="completed"` gives `(False, …)`;
    - `published_at` 11 s before `now` gives `(False, …)`;
    - a running simulation snapshot published 2 s ago gives `(True, "")`.
- [ ] **Step 2:** Run `uv run test src/geralt/core/tests/test_commands.py`. Expected: fails with ImportError.
- [ ] **Step 3: Implement.** Read in binary from `offset`. Split on `b"\n"`
  and keep the trailing fragment unconsumed. Decode each line as UTF-8 JSON.
  A valid command needs a string `id` and an `action` in `ACTIONS`, plus a
  `toggle` and a bool `enabled` for `set_toggle`.
- [ ] **Step 4:** Run the same command. Expected: all pass.
- [ ] **Step 5: Commit:** `feat: add commands.jsonl channel and control gating`.

### Task 3: Teammate stubs and the demo snapshot

**Files:**
- Create: `src/geralt/analysis/events.py`, `src/geralt/analysis/stats.py`, `src/geralt/charts/figures.py` (stubs)
- Create: `src/geralt/core/make_demo.py`, `src/geralt/core/demo.json`
- Modify: `pyproject.toml` `[tool.setuptools.package-data]`: add `"geralt.core" = ["demo.json"]`
- Test: `src/geralt/core/tests/test_demo.py`

**Interfaces:**
- Produces the stubs, with signatures and docstrings copied verbatim from spec
  §5.3. Each body is `raise NotImplementedError("Issue N: …")`:
  - `geralt.analysis.events.roll_events(rng: random.Random, state: dict, sim_dt_seconds: float) -> list[dict]`
  - `geralt.analysis.stats.analyze(snapshot: dict) -> dict`
  - `geralt.charts.figures.CHARTS: list[str] = []`. The names of `fig_*` functions
    that are implemented; the dashboard renders only these. The docstring
    lists the planned figures from spec §9, issue 3.
- Produces `geralt/core/make_demo.py`:
  - `DEMO_PATH = Path(__file__).with_name("demo.json")`;
  - `build_demo(seed: int = 7) -> dict`;
  - `main()` writes `DEMO_PATH` with `indent=2`;
  - it runs with `uv run python -m geralt.core.make_demo`.

- [ ] **Step 1: Write failing tests:**
  - `test_demo_file_is_valid`: `read_geralt_snapshot(DEMO_PATH)` passes, and `source_mode == "demo"`.
  - `test_demo_is_reproducible`: `build_demo(7) == build_demo(7)`, and it equals the committed file's content after a JSON round-trip.
  - `test_demo_tells_the_story`: 720 points spanning 24 simulated hours at
    2-minute steps. The event kinds include `water` (source automation),
    `weather_change` (to cloudy), `toggle` (source user, auto_water off),
    `pests_appeared`, `fertilize` (≥3), and `anomaly`. Maximum toxicity
    > 60. Final health is between 10 and 30, and the final mood is < 35.
    Light is near 0 at sim 02:00 and > 5000 at sim 13:00 on a sunny day.
  - `test_stubs_raise_not_implemented`: `roll_events(random.Random(1), {}, 120)` and `analyze({})` raise `NotImplementedError`, and `CHARTS == []`.
- [ ] **Step 2:** Run `uv run test src/geralt/core/tests/test_demo.py`. Expected: fails.
- [ ] **Step 3: Implement.** `build_demo` is a small deterministic synthetic
  model with `random.Random(seed)`, not the issue 1 simulator: a sinusoidal
  day, soil drying about 2 %/h with refills on `water`, mood from the
  comfort share, and health integrating mood.
  - Event script: auto-water at sim 05:00; cloudy at 10:00; user turns off
    `auto_water` and `auto_window` at 12:00; pests at 14:00; three
    `fertilize` events at 15:00–15:20; an `anomaly` (air temperature −4) at 17:00.
  - `sim_time` = the last point's time; `time_scale` = 120; `status` =
    `"completed"`; `started_at` and `published_at` are fixed constants.
  - Then generate and commit `src/geralt/core/demo.json`.
- [ ] **Step 4:** Run the same command. Expected: all pass.
- [ ] **Step 5: Commit:** `feat: add teammate stubs and Geralt demo snapshot`.

### Task 4: Persona logic (`geralt/persona/`)

**Files:**
- Create: `src/geralt/persona/mood.py` (states, styles, situations, lines)
- Create: `src/geralt/persona/card.py` (`ASSETS_DIR`, `image_for_state`, `card_html`)
- Test: `src/geralt/persona/tests/test_mood.py`, `src/geralt/persona/tests/test_card.py`

**Interfaces:**
- Consumes: `COMFORT` and `parse_time` from `geralt.core.contract`.
- Produces:
  - `STATES = ("happy", "fine", "grumpy", "sad", "dying", "dead")`
  - `SITUATION_PRIORITY = ("revived", "just_watered", "just_fertilized", "medallion", "pests", "toxic", "thirsty", "cold", "hot", "dark")`
  - `mood_state(mood: float, alive: bool) -> str`
  - `visual_style(health: float, alive: bool) -> dict` with keys `scale`, `grayscale`, `rotate_deg`, `opacity`.
  - `detect_situations(snapshot: dict) -> list[str]`, in `SITUATION_PRIORITY` order.
  - `load_lines(path: Path) -> dict` returns `{"by_state": {...}, "by_situation": {...}}`. On a missing or invalid file it returns `FALLBACK_LINES` (one line per state, no situations).
  - `pick_line(lines: dict, state: str, situations: list[str], previous: str | None, rng: random.Random) -> str`
  - in `card.py`: `ASSETS_DIR = Path(__file__).with_name("assets")`
  - `image_for_state(state: str, directory: Path = ASSETS_DIR) -> Path | None`
  - `card_html(image: Path | None, style: dict, state: str, line: str) -> str`

- [ ] **Step 1: Write failing tests:**
  - `test_mood_state_thresholds`:
    - 85 → happy, 84.9 → fine, 60 → fine, 59.9 → grumpy;
    - 35 → grumpy, 34.9 → sad, 15 → sad, 14.9 → dying;
    - `(90, alive=False)` → dead.
  - `test_visual_style`:
    - health 100 → scale 1.0, grayscale 0.0, rotate 0, opacity 1;
    - health 20 → scale 0.64, grayscale 0.8, rotate −6;
    - dead → grayscale 1, opacity 0.5, scale 0.55.
  - `test_detect_situations_from_state_and_point`: with the last point at
    soil 20, temperature 16, toxicity 70, light 1000 at sim 13:00, and
    `pests="aphids"`, the result is `["pests", "toxic", "thirsty", "cold", "dark"]`.
  - `test_recent_events_win`: a `water` event 10 sim-min before `sim_time`
    makes `just_watered` first. One 31 sim-min before does not appear.
  - `test_dead_has_no_situations`: `alive=False` gives `[]`.
  - `test_pick_line_prefers_situation_and_avoids_repeat`: with
    `by_situation.thirsty = ["a", "b"]` and `previous="a"`, the result is
    always `"b"` (20 rng seeds). With no situations, it picks from `by_state[state]`.
  - `test_pick_line_falls_back_to_state_when_situation_empty`.
  - `test_fallback_lines_when_file_missing`: `load_lines(tmp/"none.json")`
    and a file containing `{"by_state": 3}` both return a non-empty line for
    each of the 6 states.
  - `test_image_fallback_chain`:
    - with only `fine.svg` in the dir, `image_for_state("dying", dir)` returns `fine.svg`;
    - with `dying.png` present, it returns `dying.png`;
    - with an empty dir, it returns `None`.
  - `test_card_html_applies_style`: the output contains `grayscale(0.8)`,
    `scale(0.64)`, the state and the HTML-escaped line (`<b>` becomes
    `&lt;b&gt;`). With `image=None`, it contains `🌿`.
- [ ] **Step 2:** Run `uv run test src/geralt/persona/tests/test_mood.py src/geralt/persona/tests/test_card.py`. Expected: fails.
- [ ] **Step 3: Implement.**
  - Situation thresholds come from spec §7: thirsty < 25, cold < 18, hot > 27,
    dark is daytime (07–19 sim hours) with light < 2000, toxic > 60.
    Recent events are within 30 sim-min of `sim_time` (revive → `revived`,
    water → `just_watered`, fertilize → `just_fertilized`, anomaly →
    `medallion`).
  - Image extensions are searched in the order png, jpg, webp, svg. The
    fallback is the first image in the `STATES` order.
  - `card_html` embeds the image as a base64 data URI (an svg uses
    `image/svg+xml`) with inline CSS
    `transform: scale(..) rotate(..deg); filter: grayscale(..); opacity: ..`.
- [ ] **Step 4:** Run the same command. Expected: all pass.
- [ ] **Step 5: Commit:** `feat: add Geralt persona logic`.

### Task 5: Persona assets (placeholder images + ~100 lines)

**Files:**
- Exists: `src/geralt/persona/assets/happy.jpg` (the real photo; it wins over `happy.svg`)
- Create: `src/geralt/persona/assets/{happy,fine,grumpy,sad,dying,dead}.svg`
- Create: `src/geralt/persona/assets/lines.json`
- Create: `src/geralt/persona/assets/README.md` (how to replace the placeholders with real photos: same file stem, any of png/jpg/webp; a png or jpg wins over an svg)
- Test: `src/geralt/persona/tests/test_assets.py`

**Interfaces:**
- Consumes: `STATES`, `SITUATION_PRIORITY`, `load_lines`, `image_for_state` from Task 4.

- [ ] **Step 1: Write failing tests:**
  - `test_every_state_has_an_image`: `image_for_state(s)` is not
    `None` and has a stem equal to `s` for all 6 states.
  - `test_lines_cover_all_keys`: `by_state` has exactly the 6 `STATES` keys,
    and `by_situation` has exactly the 10 `SITUATION_PRIORITY` keys. Every
    list has ≥3 entries.
  - `test_about_100_unique_lines`: the total count is between 95 and 130, with
    no duplicates and no empty strings, and every line is ≤ 120 characters.
- [ ] **Step 2:** Run `uv run test src/geralt/persona/tests/test_assets.py`. Expected: fails.
- [ ] **Step 3: Create the assets.**
  - SVGs: a simple potted ficus drawn per state, with state-coloured leaves
    (green → yellow → brown; dead is grey with a small tombstone). Each one
    has a white ponytail and a medallion as the joke.
  - Lines: original, dry, terse, monster-hunter tone, written in the
    first person as Geralt.
- [ ] **Step 4:** Run `uv run test`. Expected: all pass.
- [ ] **Step 5: Commit:** `feat: add Geralt placeholder images and lines`.

### Task 6: Dashboard page

**Files:**
- Replace: `src/geralt/app/dashboard.py` (today a placeholder that `uv run app` already starts)
- Test: `src/geralt/app/tests/test_dashboard.py` (Streamlit `AppTest.from_file(<path of dashboard.py>, default_timeout=15)`)

**Interfaces:**
- Consumes: everything from Tasks 1–5, plus `geralt.analysis.stats.analyze` and
  `geralt.charts.figures.CHARTS` (stubs).
- Widget keys (fixed, because the tests use them):
  - `geralt_source` (selectbox: `"Demo"`, then each `find_geralt_snapshots(SESSIONS_DIR)` path, then `"Custom path"`);
  - `geralt_path` (text input);
  - `geralt_paused`, `geralt_refresh`;
  - toggle buttons `cmd_auto_water`, `cmd_auto_window`, `cmd_grow_lamp`;
  - action buttons `cmd_water_now`, `cmd_fertilize`, `cmd_banish_pests`, `cmd_revive`;
  - debug: `debug_override` (checkbox), `debug_mood`, `debug_health` (sliders 0–100).

- [ ] **Step 1: Write failing AppTests:**
  - `test_demo_renders_without_exception`: default run → `len(app.exception) == 0`, and the markdown contains `"sad"` or `"dying"` (the demo's final state).
  - `test_demo_controls_disabled`: `app.button(key="cmd_water_now").disabled is True`, and the same for `cmd_auto_water`.
  - `test_debug_override_changes_state`: check `debug_override` and set
    `debug_mood` to 95 and `debug_health` to 100, then run. The markdown
    contains `"happy"` and `scale(1` . With health 0 it contains `grayscale(1`.
  - `test_live_session_water_writes_command`:
    - in a temp dir, write a valid running simulation snapshot (published now) as `latest.json`;
    - select `"Custom path"`, set `geralt_path` to it, run, click `cmd_water_now`, run;
    - then `commands.jsonl` in that dir has exactly one line with `action == "water_now"`.
  - `test_stub_areas_degrade`: for the demo run, the page shows the info text
    `"Analysis: coming in issue 2"` and `"Charts: coming in issue 3"`, with no exception.
- [ ] **Step 2:** Run `uv run test src/geralt/app/tests/test_dashboard.py`. Expected: fails (the placeholder has no controls).
- [ ] **Step 3: Implement `geralt/app/dashboard.py`** following spec §8: `st.fragment(run_every=…)` refresh, a
  last-good snapshot in `session_state` that is reset when the source
  changes, and a warning on read failure.
  - The card is `st.html(card_html(...))`, plus health and toxicity
    `st.progress` bars and the mood number.
  - Lines rotate every 8 real seconds via `session_state` (`line`, `line_at`).
  - Toggle buttons show the snapshot's toggle state (for example "Auto-water: ON
    → turn off"). Clicking one calls `append_command(..., "set_toggle",
    toggle=…, enabled=not current)`. The last issued id is kept in
    `session_state`, and a "pending" caption shows while the snapshot's
    `last_command_id` differs.
  - All command buttons get `disabled=not controls_enabled(...)[0]`, with the reason as help text.
  - Debug overrides replace `state.mood` and `state.health` (and set
    `alive = health > 0`) on a copy used only for the display.
  - The analysis area calls `analyze`; on `NotImplementedError` it shows
    `st.info("Analysis: coming in issue 2")`, and on any other exception it
    shows `st.warning` with the message.
  - The charts area renders each name in `CHARTS`. When the list is empty, it shows `st.info("Charts: coming in issue 3")`.
  - The "Witcher's journal" is an `st.dataframe` of events, newest first.
- [ ] **Step 4:** Run `uv run test`. Expected: all pass.
- [ ] **Step 5: Manual check.** Run `uv run app`, open the
  printed URL, and confirm that the demo card renders. Move the debug
  sliders through all 6 states and watch the image swap, shrink and turn grey.
- [ ] **Step 6: Commit:** `feat: add Geralt dashboard page with controls and debug overrides`.
