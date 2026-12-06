"""Development commands for the room sensor project."""

import runpy
from pathlib import Path

_COMMANDS = Path(__file__).with_name("dev-utils.py")


def test() -> None:
    """Run the project and dashboard test suites."""
    runpy.run_path(str(_COMMANDS))["test"]()


def dashboard() -> None:
    """Run the local Streamlit dashboard."""
    runpy.run_path(str(_COMMANDS))["dashboard"]()


def live() -> None:
    """Run the live simulated room sensor session."""
    runpy.run_path(str(_COMMANDS))["live"]()


def finite() -> None:
    """Run the finite-file or configured workflow."""
    runpy.run_path(str(_COMMANDS))["finite"]()


def checks() -> None:
    """Run the project unit checks."""
    runpy.run_path(str(_COMMANDS))["checks"]()


def browser_checks() -> None:
    """Run the Streamlit AppTest browser checks."""
    runpy.run_path(str(_COMMANDS))["browser_checks"]()
