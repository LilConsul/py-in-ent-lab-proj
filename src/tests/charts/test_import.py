"""Smoke check: the geralt.charts subpackage imports and documents its owner."""

import geralt.charts


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.charts.__doc__
