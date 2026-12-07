import json
from datetime import datetime, timezone

import pytest
from streamlit.testing.v1 import AppTest

import geralt.app

DASHBOARD = str(geralt.app.__path__[0]) + "/dashboard.py"


@pytest.fixture
def app():
    return AppTest.from_file(DASHBOARD, default_timeout=30)


def _markdown(app) -> str:
    return "\n".join(element.value for element in app.markdown)


def _info(app) -> str:
    return "\n".join(element.value for element in app.info)


def test_demo_renders_without_exception(app):
    app.run()
    assert not app.exception
    text = _markdown(app)
    assert "sad" in text or "dying" in text


def test_demo_controls_disabled(app):
    app.run()
    assert app.button(key="cmd_water_now").disabled is True
    assert app.button(key="cmd_auto_water").disabled is True


def test_debug_override_changes_state(app):
    app.run()
    app.checkbox(key="debug_override").check()
    app.run()  # the sliders become enabled only after the checkbox rerun
    app.slider(key="debug_mood").set_value(95)
    app.slider(key="debug_health").set_value(100)
    app.run()
    assert not app.exception
    text = _markdown(app)
    assert "happy" in text and "scale(1" in text
    app.slider(key="debug_health").set_value(0)
    app.run()
    assert "grayscale(1" in _markdown(app)


def test_live_session_water_writes_command(app, tmp_path, make_snapshot):
    snapshot = make_snapshot(published_at=datetime.now(timezone.utc).isoformat())
    latest = tmp_path / "latest.json"
    latest.write_text(json.dumps(snapshot), encoding="utf-8")
    app.run()
    app.selectbox(key="geralt_source").set_value("Custom path")
    app.run()
    app.text_input(key="geralt_path").set_value(str(latest))
    app.run()
    assert app.button(key="cmd_water_now").disabled is False
    app.button(key="cmd_water_now").click()
    app.run()
    assert not app.exception
    lines = (tmp_path / "commands.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["action"] for line in lines] == ["water_now"]


def test_stub_areas_degrade(app):
    app.run()
    assert not app.exception
    text = _info(app)
    assert "Analysis: coming in issue 2" in text
    assert "Charts: coming in issue 3" in text


@pytest.mark.parametrize(
    ("health", "state", "image"),
    [(100, "happy", "image/jpeg"), (70, "fine", "image/svg"), (10, "dying", "image/svg")],
)
def test_demo_health_slider_switches_picture(app, health, state, image):
    app.run()
    app.slider(key="demo_health").set_value(health)
    app.run()
    assert not app.exception
    text = _markdown(app)
    assert f"Geralt, {state}" in text and f"data:{image}" in text


def test_demo_health_slider_zero_is_dead(app):
    app.run()
    app.slider(key="demo_health").set_value(0)
    app.run()
    assert "Geralt, dead" in _markdown(app)


def test_live_session_has_no_demo_slider(app, tmp_path, make_snapshot):
    latest = tmp_path / "latest.json"
    latest.write_text(json.dumps(make_snapshot()), encoding="utf-8")
    app.run()
    app.selectbox(key="geralt_source").set_value("Custom path")
    app.run()
    app.text_input(key="geralt_path").set_value(str(latest))
    app.run()
    assert not [s for s in app.slider if s.key == "demo_health"]
