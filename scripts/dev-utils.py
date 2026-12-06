"""Console commands for the room sensor project."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test() -> None:
    """Run the project and dashboard test suites."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for directory, pattern in (("checks", "*.py"), ("browser_checks", "test_*.py")):
        suite.addTests(loader.discover(str(ROOT / directory), pattern=pattern))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())


def dashboard() -> None:
    """Run the local Streamlit dashboard, forwarding any extra CLI options."""
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(ROOT / "dashboard.py"),
        "--server.address=127.0.0.1",
        "--server.headless=true",
        *sys.argv[1:],
    ]
    raise SystemExit(subprocess.call(command, cwd=ROOT))


def live() -> None:
    """Run the live simulated room sensor session."""
    config = sys.argv[1] if len(sys.argv) > 1 else "config/dashboard_live.json"
    raise SystemExit(subprocess.call([sys.executable, "run.py", config], cwd=ROOT))


def finite() -> None:
    """Run the finite-file or configured workflow."""
    raise SystemExit(subprocess.call([sys.executable, "run.py", *sys.argv[1:]], cwd=ROOT))


def checks() -> None:
    """Run the project unit checks."""
    raise SystemExit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "checks",
                "-p",
                "*.py",
                "-v",
            ],
            cwd=ROOT,
        )
    )


def browser_checks() -> None:
    """Run the Streamlit AppTest browser checks."""
    raise SystemExit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "browser_checks",
                "-p",
                "test_*.py",
                "-v",
            ],
            cwd=ROOT,
        )
    )
