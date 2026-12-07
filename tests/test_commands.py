"""Project-level checks for the two commands in scripts/dev-utils.py."""

import runpy
from pathlib import Path

import pytest

DEV_UTILS = Path(__file__).resolve().parents[1] / "scripts" / "dev-utils.py"


@pytest.fixture(scope="module")
def dev_utils():
    return runpy.run_path(str(DEV_UTILS))


def test_synced_environment_has_nothing_missing(dev_utils):
    assert dev_utils["missing_dependencies"]() == []


def test_reports_absent_and_too_old_packages(dev_utils):
    problems = dev_utils["missing_dependencies"](
        ["surely-not-installed-pkg>=1", "streamlit>=999", "streamlit>=1"]
    )
    assert len(problems) == 2
    assert "surely-not-installed-pkg" in problems[0]
    assert "streamlit" in problems[1]


def test_ignores_optional_extras(dev_utils):
    assert dev_utils["missing_dependencies"](['surely-not-installed-pkg; extra == "docs"']) == []


def test_banner_is_plain_text_when_no_color_is_set(dev_utils, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    assert dev_utils["banner"]("error", "boom") == "[ERROR] boom"
