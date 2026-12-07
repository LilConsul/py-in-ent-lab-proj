"""The project's two commands: `uv run test` and `uv run app`."""

import runpy
from pathlib import Path

_COMMANDS = Path(__file__).with_name("dev-utils.py")


def test() -> None:
    """Run every pytest test in the project, in parallel."""
    runpy.run_path(str(_COMMANDS))["test"]()


def app() -> None:
    """Start the collector (when it exists) and the Streamlit dashboard together."""
    runpy.run_path(str(_COMMANDS))["app"]()
