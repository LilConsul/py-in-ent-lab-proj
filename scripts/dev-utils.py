"""Implementation of `uv run test` and `uv run app`."""

import importlib.util
import os
import subprocess
import sys
import unittest
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "src" / "geralt" / "app" / "dashboard.py"

_STYLES = {"error": "[1;97;41m", "warning": "[1;30;43m", "ok": "[1;30;42m"}
_RESET = "[0m"


def banner(kind: str, text: str) -> str:
    """Return text as a bold coloured badge line (red error, yellow warning, green ok).

    Colour is skipped when NO_COLOR is set or stdout is not a terminal.
    """
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return f"[{kind.upper()}] {text}"
    if os.name == "nt":
        os.system("")  # switches the Windows console into ANSI colour mode
    return f"{_STYLES[kind]} {kind.upper()} {_RESET} {_STYLES[kind]}{text}{_RESET}"


def missing_dependencies(requirements: list[str] | None = None) -> list[str]:
    """Return one message per declared dependency that is absent or does not match.

    By default the requirements come from the installed `geralt` project metadata,
    i.e. `[project] dependencies` in pyproject.toml. Optional extras are ignored.
    """
    if requirements is None:
        requirements = metadata.requires("geralt") or []
    problems = []
    for text in requirements:
        requirement = Requirement(text)
        if requirement.marker is not None and not requirement.marker.evaluate({"extra": ""}):
            continue
        try:
            installed = metadata.version(requirement.name)
        except metadata.PackageNotFoundError:
            problems.append(f"{requirement.name} is not installed (needs {requirement})")
            continue
        if not requirement.specifier.contains(installed, prereleases=True):
            problems.append(
                f"{requirement.name} {installed} is installed, but {requirement} is required"
            )
    return problems


def test() -> None:
    """Discover and run all tests under tests/."""
    suite = unittest.TestLoader().discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())


def app() -> None:
    """Run the collector in the background and the dashboard in the foreground.

    It first checks that every dependency from pyproject.toml is installed.
    Ctrl+C stops both. Until issue 1 adds geralt/sim/__main__.py, only the
    dashboard starts and shows the demo snapshot. Extra CLI options go to Streamlit.
    """
    problems = missing_dependencies()
    if problems:
        print(banner("error", "The environment is not in sync with pyproject.toml"))
        for problem in problems:
            print(f"  - {problem}")
        print(banner("error", "Run `uv sync` and try again."))
        raise SystemExit(1)
    collector = None
    if importlib.util.find_spec("geralt.sim.__main__") is not None:
        collector = subprocess.Popen([sys.executable, "-m", "geralt.sim"], cwd=ROOT)
    else:
        print(
            banner("warning", "Collector not implemented yet (issue 1): dashboard only."),
            flush=True,
        )
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(DASHBOARD),
        "--server.address=127.0.0.1",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
        *sys.argv[1:],
    ]
    try:
        code = subprocess.call(command, cwd=ROOT)
    except KeyboardInterrupt:
        code = 0
    finally:
        if collector is not None:
            collector.terminate()
            collector.wait(timeout=10)
    raise SystemExit(code)
