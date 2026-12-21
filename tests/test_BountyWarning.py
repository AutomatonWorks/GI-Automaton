"""The drop-bonus notice shown before the launch menu while a calendar bounty is live."""

import json
import time

import pytest

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.utils.diagnostics.Logger import Logger
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton import Constants
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.utils.calendar.BountyWarning import BountyWarning

HOUR = 3600
DAY = 86400


def Event(eventID, startOffset, endOffset, multiplier=2):
    now = int(time.time())
    return {"id": eventID, "title": "Ignored title", "post_id": "1", "multiplier": multiplier,
            "start": {"utc": now + startOffset}, "end": {"utc": now + endOffset}}


def WriteCalendar(bounties):
    now = int(time.time())
    root = {"schema": 2, "game": "gi", "version": "7.2", "revision": 1,
            "patch": {"start": now - (10 * DAY), "end": now + (30 * DAY)}, "upcoming": None,
            "events": [], "banners": [], "store": [], "bounties": bounties, "battlepass": []}
    with open(FileHelper.GetCalendarFileLocation(), "w", encoding="utf-8") as file:
        json.dump(root, file)


@pytest.fixture
def alerts(tmp_path, monkeypatch):
    """The data folder in tmp_path, the GI strings, and every alert recorded instead of shown."""
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "App", Constants.App)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))
    monkeypatch.setattr(Logger, "Log", classmethod(lambda cls, message, level=None: None))
    monkeypatch.setattr(BountyWarning, "shown", False)
    shown = []
    monkeypatch.setattr(GuiBridge, "Alert", classmethod(lambda cls, message, title="": shown.append(message)))
    return shown


def test_NoCalendarShowsNothing(alerts):
    BountyWarning.ShowOnce()
    assert alerts == []


def test_LiveBountyIsShownOnceWithItsMultiplier(alerts):
    WriteCalendar([Event("OverflowingFavor", -HOUR, HOUR), Event("LeyLineOverflow", -(2 * HOUR), -HOUR)])
    BountyWarning.ShowOnce()
    BountyWarning.ShowOnce()
    assert len(alerts) == 1
    assert "x2 Overflowing Favor" in alerts[0]
    assert "Ley Line Overflow" not in alerts[0]
    assert "Ignored title" not in alerts[0]


def test_UnknownBountyShowsNothing(alerts):
    WriteCalendar([Event("PlanarFissure", -HOUR, HOUR)])
    BountyWarning.ShowOnce()
    assert alerts == []
