"""DIPLO package.

The GUI entry point (``CVImageSequencerWidget``) is imported lazily so the
headless engine and evaluation layer (``diplo_lib.core``, ``diplo_lib.eval``) can
be imported and run without pulling in PySide6 or requiring a display.
"""


def __getattr__(name):
    # PEP 562: resolve the GUI widget on first access, keeping
    # `from diplo_lib import CVImageSequencerWidget` working while the rest of
    # the package stays import-able without Qt.
    if name == "CVImageSequencerWidget":
        from .ui.main_window import CVImageSequencerWidget

        return CVImageSequencerWidget
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
