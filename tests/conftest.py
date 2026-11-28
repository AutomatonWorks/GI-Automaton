"""Pytest bootstrap for the GI tests: Qt headless, game registered."""

import os
import sys

# The fishing templates load through QtGui, which needs no display this way
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

import gi_automaton  # noqa: F401
from automaton_gui.Testing import destroyLeftoverWindows, pytest_sessionfinish, qapp  # noqa: F401

_FAKE_DPAPI = b"fake-dpapi:"


@pytest.fixture(autouse=True)
def fakeDpapiOffWindows(monkeypatch):
    """DPAPI only exists on Windows: elsewhere (the Linux CI) a reversible stand-in that also refuses foreign blobs."""
    if sys.platform == "win32":
        return
    from automaton_gui import Secrets

    def Decrypt(data: bytes):
        if not data.startswith(_FAKE_DPAPI):
            return None
        return data[len(_FAKE_DPAPI):]

    monkeypatch.setattr(Secrets, "_Encrypt", lambda data: _FAKE_DPAPI + data)
    monkeypatch.setattr(Secrets, "_Decrypt", Decrypt)
