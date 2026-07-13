"""Smoke test: the full DIPLO package imports when the GUI stack is present.

Skipped automatically in headless environments without PySide6 so the rest of
the suite still runs in CI.
"""

import pytest


def test_package_imports():
    pytest.importorskip("PySide6", reason="GUI stack not installed")
    import diplo_lib  # noqa: F401
