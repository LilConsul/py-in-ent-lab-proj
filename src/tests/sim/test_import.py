"""Smoke check: the geralt.sim subpackage imports and documents its owner."""

import geralt.sim


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.sim.__doc__
