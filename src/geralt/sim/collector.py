"""The collector loop: runs the plant model and keeps the session files (owner: Denys).

Like the baseline lab, every run gets a new session folder:

    output/sessions/<UTC stamp>_<8 hex>/
        raw.jsonl       every tick, append-only (the archive)
        latest.json     the bounded v2 snapshot the dashboard reads (replaced atomically)
        commands.jsonl  written by the dashboard, read here with a byte offset
        session.json    run metadata and final status

One tick = one real second = `time_scale` simulated seconds. Started by
`python -m geralt.sim`, which `uv run app` does for you.
"""

import argparse
import json
import signal
import sys
import time
import traceback
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from geralt.core.commands import read_new_commands
from geralt.core.contract import (
    DEFAULT_TIME_SCALE,
    KIND,
    MAX_EVENTS,
    MAX_POINTS,
    SCHEMA_VERSION,
    SESSIONS_DIR,
    UNITS,
    validate_geralt_snapshot,
)
from geralt.sim.model import PlantModel

TICK_REAL_SECONDS = 1.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_session(parent: Path) -> Path:
    """Create a new, never reused session folder under `parent`."""
    parent = Path(parent)
    parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    session = parent / f"{stamp}_{uuid4().hex[:8]}"
    session.mkdir()
    return session


REPLACE_ATTEMPTS = 40
REPLACE_PAUSE_S = 0.025


def write_snapshot(path: Path, document: dict) -> None:
    """Replace a JSON file through a neighbouring temporary file, never in place.

    On Windows the replace fails while the dashboard happens to be reading the
    file, so it retries for up to about a second before giving up.
    """
    text = json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        for attempt in range(REPLACE_ATTEMPTS):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == REPLACE_ATTEMPTS - 1:
                    raise
                time.sleep(REPLACE_PAUSE_S)
    finally:
        temporary.unlink(missing_ok=True)


class Collector:
    """One session: feeds commands to the model, ticks it and writes the files."""

    def __init__(
        self,
        session: Path,
        model: PlantModel,
        time_scale: int = DEFAULT_TIME_SCALE,
        seed: int | None = None,
    ):
        self.session, self.model, self.time_scale = Path(session), model, time_scale
        self.started_at = _now()
        self.points: deque = deque(maxlen=MAX_POINTS)
        self.events: deque = deque(maxlen=MAX_EVENTS)
        self.offset, self.ticks = 0, 0
        self.last_command_id: str | None = None
        self.last_good: dict | None = None
        self.metadata = {
            "session_id": self.session.name,
            "kind": KIND,
            "started_at": self.started_at,
            "finished_at": None,
            "status": "running",
            "seed": seed,
            "time_scale": time_scale,
            "ticks": 0,
        }
        write_snapshot(self.session / "session.json", self.metadata)

    def step(self) -> dict:
        """One tick: apply new commands, advance the model, archive and publish."""
        commands, self.offset, problems = read_new_commands(
            self.session / "commands.jsonl", self.offset
        )
        for problem in problems:
            print(f"[collector] skipped command: {problem}", file=sys.stderr)
        new_events = []
        for command in commands:
            new_events += self.model.apply(command)
            self.last_command_id = command["id"]
        new_events += self.model.tick(TICK_REAL_SECONDS * self.time_scale)
        point = self.model.point()
        self.points.append(point)
        self.events.extend(new_events)
        document = self._document("running")
        validate_geralt_snapshot(document)  # a model bug stops here, not in the dashboard
        self._archive(point, new_events, [c["id"] for c in commands])
        try:
            write_snapshot(self.session / "latest.json", document)
        except PermissionError as error:  # still busy after the retries: publish next tick
            print(f"[collector] latest.json busy, skipped one publish: {error}", file=sys.stderr)
        self.last_good = document
        self.ticks += 1
        return document

    def finish(self, status: str) -> None:
        """Record the final status in session.json and in the last good latest.json.

        Each file is written on its own, so one that stays locked cannot stop the other.
        """
        self.metadata.update(status=status, finished_at=_now(), ticks=self.ticks)
        documents = [(self.session / "session.json", self.metadata)]
        if self.last_good is not None:
            final = {**self.last_good, "status": status, "published_at": _now()}
            documents.append((self.session / "latest.json", final))
        for path, document in documents:
            try:
                write_snapshot(path, document)
            except OSError as error:
                print(f"[collector] could not finalise {path.name}: {error}", file=sys.stderr)

    def _document(self, status: str) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": KIND,
            "status": status,
            "source_mode": "simulation",
            "started_at": self.started_at,
            "published_at": _now(),
            "time_scale": self.time_scale,
            "sim_time": self.model.sim_time.isoformat(),
            "units": dict(UNITS),
            "points": list(self.points),
            "state": self.model.state(),
            "toggles": dict(self.model.toggles),
            "events": list(self.events),
            "last_command_id": self.last_command_id,
        }

    def _archive(self, point: dict, events: list[dict], command_ids: list[str]) -> None:
        line = {
            "point": point,
            "state": self.model.state(),
            "toggles": dict(self.model.toggles),
            "events": events,
            "commands": command_ids,
        }
        with (self.session / "raw.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(line, ensure_ascii=False, allow_nan=False) + "\n")


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m geralt.sim", description=__doc__)
    parser.add_argument("--seed", type=int, default=None, help="random seed (default: random)")
    parser.add_argument("--time-scale", type=int, default=DEFAULT_TIME_SCALE)
    parser.add_argument(
        "--interval",
        type=float,
        default=TICK_REAL_SECONDS,
        help="real seconds between ticks (0 = as fast as possible)",
    )
    parser.add_argument("--ticks", type=int, default=None, help="stop after N ticks")
    parser.add_argument("--output", type=Path, default=SESSIONS_DIR)
    return parser.parse_args(argv)


def _stop_on_signal(signum, frame) -> None:
    raise KeyboardInterrupt


# SIGTERM elsewhere; on Windows `uv run app` sends CTRL_BREAK (SIGBREAK) instead,
# because terminate() there is a hard kill that would leave the session "running".
STOP_SIGNALS = [getattr(signal, name) for name in ("SIGTERM", "SIGBREAK") if hasattr(signal, name)]


def main(argv: list[str] | None = None) -> int:
    """Run one session; return 0 completed, 130 interrupted, 1 failed."""
    args = _parse(argv)
    seed = args.seed if args.seed is not None else int(time.time())
    session = create_session(args.output)
    sim_start = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    collector = Collector(session, PlantModel(seed, sim_start), args.time_scale, seed)
    print(f"[collector] session {session}", flush=True)
    previous = {number: signal.signal(number, _stop_on_signal) for number in STOP_SIGNALS}
    next_tick = time.monotonic()
    try:
        while args.ticks is None or collector.ticks < args.ticks:
            collector.step()
            next_tick += args.interval
            time.sleep(max(0.0, next_tick - time.monotonic()))
    except KeyboardInterrupt:
        collector.finish("interrupted")
        return 130
    except Exception:
        traceback.print_exc()
        collector.finish("failed")
        return 1
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
    collector.finish("completed")
    return 0
