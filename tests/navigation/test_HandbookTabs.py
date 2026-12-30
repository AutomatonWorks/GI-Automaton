"""Handbook tabs: each function clicks its own tab, and an open tab is left alone."""

import pytest

import gi_automaton.ui_navigation.Handbook as HandbookModule
from gi_automaton.ui_navigation.Handbook import Handbook

TABS = ["Experience", "Commissions", "Domains", "Enemies", "Guide", "Embattle"]


def _TabDef(tab):
    return getattr(Handbook, tab.upper() + "_TAB")


@pytest.fixture
def screen(monkeypatch):
    state = {"open": None, "clicks": []}

    # The click has to go to plain coordinates: a closed tab does not show the colour of its def
    def ClickUntil(clickCoords, waitPixel, *args, **kwargs):
        assert clickCoords == ("coords", waitPixel.name)
        state["clicks"].append(waitPixel)
        state["open"] = waitPixel
        return True

    monkeypatch.setattr(HandbookModule.PixelDef, "GetCoords", lambda self: ("coords", self.name))
    monkeypatch.setattr(HandbookModule, "IsInScreen", lambda pixels, *args: pixels is state["open"])
    monkeypatch.setattr(HandbookModule, "ClickUntil", ClickUntil)
    return state


@pytest.mark.parametrize("tab", TABS)
def test_EachFunctionClicksItsOwnTab(screen, tab):
    getattr(Handbook, f"ClickOn{tab}Tab")()
    assert screen["clicks"] == [_TabDef(tab)]


@pytest.mark.parametrize("tab", TABS)
def test_AnOpenTabIsNotClickedAgain(screen, tab):
    screen["open"] = _TabDef(tab)
    getattr(Handbook, f"ClickOn{tab}Tab")()
    assert screen["clicks"] == []
