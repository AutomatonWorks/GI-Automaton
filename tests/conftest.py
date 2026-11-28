"""Pytest bootstrap for the GI tests: Qt headless, game registered."""

import os

# The fishing templates load through QtGui, which needs no display this way
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import gi_automaton  # noqa: F401
from automaton_gui.Testing import (  # noqa: F401
    destroyLeftoverWindows,
    fakeDpapiOffWindows,
    pytest_sessionfinish,
    qapp,
)
