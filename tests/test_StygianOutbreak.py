"""The 10 days in which an account can end in Stygian whatever its end screen says."""

import json
from datetime import UTC, date, datetime

import pytest

from automaton_commons.utils.calendar import EventCalendar as CalendarModule
from automaton_commons.utils.diagnostics.Logger import Logger
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton.gui import GameConf
from gi_automaton.utils.calendar.StygianOutbreak import StygianOutbreak

# 7.3 went live on December 16 in China; its Outbreak ran from December 23 10:00 to January 2 03:59
PATCH = {"start": 1797372000, "end": 1801000800}
LISTED = {"id": "stygian-onslaught-disturbance-outbreak",
          "start": {"server": "2026-12-23T10:00"}, "end": {"server": "2027-01-02T03:59"}}
MOVED = {**LISTED, "start": {"server": "2026-12-26T10:00"}}


@pytest.fixture
def running(tmp_path, monkeypatch):
    """Whether the Outbreak runs at a server time, with the calendar listing `events`."""
    path = tmp_path / "Calendar.json"
    monkeypatch.setattr(FileHelper, "GetCalendarFileLocation", staticmethod(lambda: str(path)))
    monkeypatch.setattr(Logger, "Log", lambda *_args: None)

    def At(serverTime, events=(), offset=1, patch=PATCH):
        path.write_text(json.dumps({"schema": 2, "version": "7.3", "revision": 1, "patch": patch, "events": list(events),
                                    "banners": [], "store": [], "bounties": [], "battlepass": []}), encoding="utf-8")
        now = datetime.fromisoformat(serverTime).replace(tzinfo=UTC).timestamp() - (offset * 3600)
        monkeypatch.setattr(CalendarModule.time, "time", lambda: now)
        monkeypatch.setattr(CalendarModule.ServerTime, "ServerUtcOffset", staticmethod(lambda _account="": offset))
        return StygianOutbreak.IsRunning()

    return At


@pytest.mark.parametrize("offset", [-5, 1, 8])
@pytest.mark.parametrize("events", [(), (LISTED,)])
@pytest.mark.parametrize(("serverTime", "expected"), [
    ("2026-12-16T12:00", False),
    ("2026-12-23T09:59", False),
    ("2026-12-23T10:00", True),
    ("2027-01-02T03:58", True),
    ("2027-01-02T04:00", False),
    ("2027-01-25T12:00", False),
    ("2027-02-05T12:00", False),
])
def test_ItRunsFromTheSeventhToTheSeventeenthDayOfThePatch(running, events, offset, serverTime, expected):
    assert running(serverTime, events, offset) == expected


def test_TheCalendarsOwnEntryWins(running):
    assert not running("2026-12-24T12:00", (MOVED,))


@pytest.mark.parametrize("offset", [-5, 1, 8])
@pytest.mark.parametrize("events", [(), (LISTED,)])
@pytest.mark.parametrize(("serverTime", "nextStart", "status"), [
    ("2026-12-20T12:00", date(2026, 12, 23), "Next Outbreak: Dec 23"),
    ("2026-12-24T12:00", date(2027, 2, 3), "Outbreak ends Jan 2, 03:59"),
    ("2027-01-05T12:00", date(2027, 2, 3), "Next Outbreak: Feb 3"),
    ("2027-02-05T12:00", None, "No event dates"),
])
def test_TheFormSaysUntilWhenItRunsOrWhenTheNextOneStarts(running, events, offset, serverTime, nextStart, status):
    running(serverTime, events, offset)
    assert StygianOutbreak.NextStart() == nextStart
    assert GameConf._OutbreakStatus(lambda _key, default: default, "Account0") == status


def test_WithoutAnyDateItDoesNotRun(running, monkeypatch):
    assert not running("2026-12-24T12:00", patch={"end": PATCH["end"]})
    monkeypatch.setattr(FileHelper, "GetCalendarFileLocation", staticmethod(lambda: "missing.json"))
    assert not StygianOutbreak.IsRunning()
    assert GameConf._OutbreakStatus(lambda _key, default: default, "Account0") == "No event dates"
