"""The `uv run app` pre-flight check reports missing or outdated dependencies."""

import runpy
import unittest
from pathlib import Path

DEV_UTILS = Path(__file__).resolve().parents[1] / "scripts" / "dev-utils.py"


class DependencyCheckTests(unittest.TestCase):
    def setUp(self):
        self.missing = runpy.run_path(str(DEV_UTILS))["missing_dependencies"]

    def test_synced_environment_has_nothing_missing(self):
        self.assertEqual(self.missing(), [])

    def test_reports_absent_and_too_old_packages(self):
        problems = self.missing(["surely-not-installed-pkg>=1", "streamlit>=999", "streamlit>=1"])
        self.assertEqual(len(problems), 2)
        self.assertIn("surely-not-installed-pkg", problems[0])
        self.assertIn("streamlit", problems[1])

    def test_ignores_optional_extras(self):
        self.assertEqual(self.missing(['surely-not-installed-pkg; extra == "docs"']), [])
