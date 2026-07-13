"""A tiny Qt-free signal/slot primitive so the core engine can run headless.

DIPLO's nodes used PySide6 ``Signal`` to notify the GUI when parameters, inputs,
or results changed. That tied the whole compute engine to Qt, so a workflow could
not run without a screen (in tests, on a server, or inside a benchmark loop).

This class re-implements just the slice of the ``Signal`` API that DIPLO uses —
``connect`` / ``disconnect`` / ``emit`` — with direct, synchronous delivery on the
calling thread. DIPLO does all computation on one thread, so direct delivery
matches the previous Qt behaviour; the GUI can still connect its Qt slots to
these signals exactly as before.
"""

from __future__ import annotations

from typing import Callable


class Signal:
    """A minimal, dependency-free stand-in for ``PySide6.QtCore.Signal``.

    Argument types may be passed for API compatibility (e.g. ``Signal(object)``)
    but are not enforced — emission simply forwards positional arguments.
    """

    def __init__(self, *arg_types: object) -> None:
        self._arg_types = arg_types
        self._slots: list[Callable] = []

    def connect(self, slot: Callable) -> None:
        """Register ``slot`` to be called on ``emit`` (ignores duplicates)."""
        if slot not in self._slots:
            self._slots.append(slot)

    def disconnect(self, slot: Callable | None = None) -> None:
        """Remove ``slot``; with no argument, remove all. Missing slots are ignored."""
        if slot is None:
            self._slots.clear()
            return
        try:
            self._slots.remove(slot)
        except ValueError:
            pass  # lenient teardown, matching how the GUI disconnects on rebind

    def emit(self, *args: object) -> None:
        """Call every connected slot synchronously, in connection order."""
        for slot in list(self._slots):
            slot(*args)
