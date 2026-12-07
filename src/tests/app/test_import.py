"""Smoke check: the geralt.app subpackage imports and documents its owner."""

import geralt.app


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.app.__doc__
