"""Implementation of `uv run test` (pytest) and `uv run app`."""

import importlib.util
import os
import signal
import subprocess
import sys
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[2]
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
    """Run pytest over every test in the project, in parallel; extra CLI options pass through."""
    raise SystemExit(subprocess.call([sys.executable, "-m", "pytest", *sys.argv[1:]], cwd=ROOT))


STOP_TIMEOUT_S = 10


def collector_options() -> dict:
    """Popen options that let us stop the collector gently on Windows (CTRL_BREAK)."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {}


def stop_collector(process) -> None:
    """Ask the collector to finish its session files; kill it only if it hangs.

    On Windows terminate() is a hard kill, so the collector gets CTRL_BREAK instead.
    """
    if os.name == "nt":
        process.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        process.terminate()
    try:
        process.wait(timeout=STOP_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        process.kill()


def app() -> None:
    """Run the collector in the background and the dashboard in the foreground.

    It first checks that every dependency from pyproject.toml is installed.
    The collector (`python -m geralt.sim`) starts a new session in
    output/sessions/ and the dashboard opens it. Ctrl+C stops both. Extra CLI
    options go to Streamlit.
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
        collector = subprocess.Popen(
            [sys.executable, "-m", "geralt.sim"], cwd=ROOT, **collector_options()
        )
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
            stop_collector(collector)
    raise SystemExit(code)
