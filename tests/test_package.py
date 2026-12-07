"""Smoke check: every subpackage imports, so the src layout is installed correctly."""

import importlib
import unittest

SUBPACKAGES = ("core", "persona", "app", "sim", "analysis", "charts")


class PackageLayoutTests(unittest.TestCase):
    def test_subpackages_import(self):
        for name in SUBPACKAGES:
            with self.subTest(name=name):
                module = importlib.import_module(f"geralt.{name}")
                self.assertTrue(module.__doc__)
