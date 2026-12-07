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


class _FakeProcess:
    def __init__(self, exits=True):
        self.exits, self.calls = exits, []

    def send_signal(self, sig):
        self.calls.append(("signal", sig))

    def terminate(self):
        self.calls.append(("terminate",))

    def wait(self, timeout=None):
        import subprocess

        self.calls.append(("wait", timeout))
        if not self.exits:
            raise subprocess.TimeoutExpired("collector", timeout)
        return 0

    def kill(self):
        self.calls.append(("kill",))


def test_stop_collector_asks_politely_then_waits(dev_utils):
    process = _FakeProcess()
    dev_utils["stop_collector"](process)
    assert process.calls[0][0] in {"signal", "terminate"}
    assert process.calls[1][0] == "wait"
    assert ("kill",) not in process.calls


def test_stop_collector_kills_only_after_a_timeout(dev_utils):
    process = _FakeProcess(exits=False)
    dev_utils["stop_collector"](process)
    assert process.calls[-1] == ("kill",)


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows only")
def test_on_windows_the_collector_gets_ctrl_break(dev_utils):
    import signal
    import subprocess

    assert dev_utils["collector_options"]() == {
        "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP
    }
    process = _FakeProcess()
    dev_utils["stop_collector"](process)
    assert process.calls[0] == ("signal", signal.CTRL_BREAK_EVENT)
