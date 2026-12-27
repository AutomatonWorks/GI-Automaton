"""Pytest bootstrap for the GI tests: Qt headless, game registered."""

import os
from pathlib import Path

# The fishing templates load through QtGui, which needs no display this way
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# offscreen Qt finds no fonts by itself, and its stand-in glyphs are three times too wide
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ["WINDIR"], "Fonts"))

import gi_automaton  # noqa: F401
from automaton_gui.preview.Testing import destroyLeftoverWindows, fakeDpapiOffWindows, pytest_sessionfinish, qapp

MAX_WORKERS = 8


def pytest_xdist_auto_num_workers(config):
    """Whole folders run on up to 8 processes; named files stay in one, where starting workers costs more than it saves."""
    runsFolder = any(Path(argument).is_dir() for argument in config.args)
    return min(os.cpu_count() or 1, MAX_WORKERS) if runsFolder else 0
