from types import SimpleNamespace

import pytest

from automaton_commons.utils.diagnostics.Logger import Logger
from gi_automaton.ui_navigation import WorldClock as module
from gi_automaton.ui_navigation.WorldClock import WorldClock

STEP_MS = 50


@pytest.mark.parametrize(("hidden", "expected"), [
    # when the close button is hidden, in ms after Confirm
    ((200, 3000), True),
    (None, False),
    ((200, None), False),
])
def test_TheSkipEndsWhenTheCloseButtonHidAndCameBack(monkeypatch, hidden, expected):
    clock = [0]

    def IsShown():
        if hidden is None:
            return True
        start, end = hidden
        return (clock[0] < start) or ((end is not None) and (clock[0] >= end))

    def Wait(timeout, variation=0, log=False):
        deadline = clock[0] + timeout
        while not IsShown():
            if clock[0] >= deadline:
                return None
            clock[0] += STEP_MS
        clock[0] += STEP_MS
        return [1, 1]

    monkeypatch.setattr(Logger, "Log", lambda *args, **kwargs: None)
    monkeypatch.setattr(module.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(module.Locale, "Get", lambda key: key)
    monkeypatch.setattr(module, "TickCount", lambda: clock[0])
    monkeypatch.setattr(module, "Back", SimpleNamespace(NORMAL=SimpleNamespace(Wait=Wait)))
    assert bool(WorldClock._WaitSkip()) == expected
