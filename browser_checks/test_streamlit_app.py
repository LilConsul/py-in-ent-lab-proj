"""Optional real Streamlit AppTest checks. These do not replace a browser test.

Run `uv sync` first, then from the project folder:
uv run python -m unittest discover -s browser_checks -p 'test_*.py' -v
"""

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


@unittest.skipUnless(
    HAS_STREAMLIT, "Streamlit is not installed; dashboard-runtime checks were not run."
)
class DashboardAppTests(unittest.TestCase):
    def setUp(self):
        from dashboard_support import chart_columns, read_snapshot

        try:
            chart_columns(read_snapshot(ROOT / "data/dashboard_demo.json"))
        except NotImplementedError as error:
            self.skipTest(str(error))
        from streamlit.testing.v1 import AppTest

        self.app = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=15)

    def test_demo_draws_metrics_without_an_exception(self):
        app = self.app.run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.metric), 4)
        self.assertEqual(app.metric[2].value, "60")

    def test_pause_keeps_loaded_view(self):
        app = self.app.run()
        values = [m.value for m in app.metric]
        app.checkbox(key="paused").check().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([m.value for m in app.metric], values)
        self.assertTrue(any("paused" in text.value.lower() for text in app.info))

    def test_display_options_do_not_change_statistical_values(self):
        app = self.app.run()
        values = [m.value for m in app.metric]
        app.checkbox(key="show_average").uncheck().run()
        app.checkbox(key="show_trend").uncheck().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([m.value for m in app.metric], values)

    def test_trend_reaching_upper_limit_shows_its_time(self):
        app = self.app.run()
        app.slider(key="limits").set_value((20.0, 22.0)).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(
            any("upper limit" in w.value and "12:07:59" in w.value for w in app.warning)
        )

    def test_default_limits_report_no_crossing(self):
        app = self.app.run()
        self.assertTrue(any("No limit reached" in text.value for text in app.info))

    def open_snapshot(self, directory, change):
        """Run the page on a changed copy of the demo, selected as a custom path."""
        from analysis import extended_summary
        from dashboard_support import read_snapshot
        from recording import write_snapshot
        from trend_analysis import add_trends

        document = read_snapshot(ROOT / "data/dashboard_demo.json")
        change(document)
        document["summary"] = extended_summary([p["value"] for p in document["points"]])
        document = add_trends(document, document["analysis"]["moving_average_samples"])
        path = Path(directory) / "latest.json"
        write_snapshot(path, document)
        app = self.app.run()
        app.selectbox(key="snapshot_choice").select("Custom path").run()
        return app.text_input(key="snapshot_path").input(str(path)).run()

    def test_already_beyond_limit_is_reported(self):
        app = self.app.run()
        app.slider(key="limits").set_value((20.0, 21.5)).run()
        self.assertTrue(any("already beyond the upper limit" in w.value for w in app.warning))

    def test_limit_beyond_chart_end_is_not_reported(self):
        app = self.app.run()
        app.slider(key="limits").set_value((20.0, 22.5)).run()
        self.assertTrue(any("No limit reached" in text.value for text in app.info))

    def test_falling_trend_reaches_lower_limit(self):
        def mirror(document):
            mean = document["summary"]["mean"]
            for point in document["points"]:
                point["value"] = 2 * mean - point["value"]

        with tempfile.TemporaryDirectory() as directory:
            app = self.open_snapshot(directory, mirror)
            app.slider(key="limits").set_value((21.0, 40.0)).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(
            any("lower limit" in w.value and "12:05:20" in w.value for w in app.warning)
        )

    def test_single_point_has_no_trend(self):
        def first_only(document):
            document["points"] = document["points"][:1]

        with tempfile.TemporaryDirectory() as directory:
            app = self.open_snapshot(directory, first_only)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("two distinct timestamps" in text.value for text in app.info))

    def test_missing_file_is_a_warning_not_a_crash(self):
        app = self.app.run()
        app.selectbox(key="snapshot_choice").select("Custom path").run()
        with tempfile.TemporaryDirectory() as directory:
            app.text_input(key="snapshot_path").input(str(Path(directory) / "absent.json")).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(len(app.warning))


if __name__ == "__main__":
    unittest.main()
