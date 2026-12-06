"""Development commands for the room sensor project."""

from pathlib import Path
import runpy


_COMMANDS = Path(__file__).with_name("dev-utils.py")


def test() -> None:
    """Run the project and dashboard test suites."""
    runpy.run_path(str(_COMMANDS))["test"]()


def dashboard() -> None:
    """Run the local Streamlit dashboard."""
    runpy.run_path(str(_COMMANDS))["dashboard"]()
