"""Smoke check: the geralt.core subpackage imports and documents its owner."""

import geralt.core


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.core.__doc__
