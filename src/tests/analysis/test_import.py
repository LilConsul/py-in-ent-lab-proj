"""Smoke check: the geralt.analysis subpackage imports and documents its owner."""

import geralt.analysis


def test_subpackage_imports_and_has_docstring():
    assert "Owner:" in geralt.analysis.__doc__
