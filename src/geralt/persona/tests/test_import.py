"""Smoke check: the geralt.persona subpackage imports and documents its owner."""

import geralt.persona


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.persona.__doc__
