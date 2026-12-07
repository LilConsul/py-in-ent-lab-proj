"""Implementation of `uv run test` and `uv run app`."""

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "src" / "geralt" / "app" / "dashboard.py"


def test() -> None:
    """Discover and run all tests under tests/."""
    suite = unittest.TestLoader().discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())


def app() -> None:
    """Run the collector in the background and the dashboard in the foreground.

    Ctrl+C stops both. Until issue 1 adds geralt/sim/__main__.py, only the
    dashboard starts and shows the demo snapshot. Extra CLI options go to Streamlit.
    """
    collector = None
    if importlib.util.find_spec("geralt.sim.__main__") is not None:
        collector = subprocess.Popen([sys.executable, "-m", "geralt.sim"], cwd=ROOT)
    else:
        print("Collector not implemented yet (issue 1); starting the dashboard only.", flush=True)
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
