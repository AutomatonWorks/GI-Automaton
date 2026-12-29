from datetime import datetime

import pytest

from automaton_commons import LibCommon
from automaton_commons.LibCommon import ServerTime
from automaton_commons.utils.config import IniValidator as IniValidatorModule
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.utils.calendar.ResetRules import ResetRules


def _Local(utc):
    return datetime.fromisoformat(utc).astimezone().strftime("%Y%m%d%H%M%S")


@pytest.mark.parametrize(("region", "daily", "weekly"), [
    ("america", "2026-12-30T09:00Z", "2027-01-04T09:00Z"),
    ("europe", "2026-12-30T03:00Z", "2027-01-04T03:00Z"),
    ("asia", "2026-12-29T20:00Z", "2027-01-03T20:00Z"),
])
def test_ResetsAtFourServerTimeAndWeeklyOnMonday(monkeypatch, region, daily, weekly):
    monkeypatch.setattr(LibCommon, "ResetRules", ResetRules)
    monkeypatch.setattr(IniValidatorModule, "ResetRules", ResetRules)
    monkeypatch.setattr(AccountSettings, "Read", staticmethod(lambda key, default, account: region))
    now = _Local("2026-12-29T12:00Z")
    assert ServerTime.NextReset(now) == _Local(daily)
    assert ServerTime.NextWeeklyReset(now) == _Local(weekly)
