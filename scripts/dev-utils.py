"""Console commands for the room sensor project."""

from pathlib import Path
import subprocess
import sys
import unittest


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
