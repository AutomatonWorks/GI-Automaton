import pytest

from automaton_commons.utils.launch import GameCore as CoreModule
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.ui_navigation import Game as module
from gi_automaton.ui_navigation.Game import Game


@pytest.mark.parametrize(("isFollowed", "setting", "inMiliastra", "expected"), [
    (False, 0, False, []),
    (False, 1, False, ["map"]),
    (False, 2, True, ["leave", "events"]),
    (False, 100, False, ["enter"]),
    (False, 100, True, []),
    (True, 1, False, []),
    (True, 1, True, ["leave"]),
    (True, 100, True, ["leave"]),
])
def test_TheEndScreenOpensOnlyWhenTheQueueLeavesTheGame(monkeypatch, isFollowed, setting, inMiliastra, expected):
    done, statuses = [], []
    monkeypatch.setattr(module, "Key", type("Key", (), {"Map": "map", "Events": "events"}))
    monkeypatch.setattr(module, "SendKey", done.append)
    monkeypatch.setattr(module, "Sleep", lambda _ms: None)
    monkeypatch.setattr(module, "IsInScreen", lambda screen, _delay: inMiliastra == (screen is Miliastra.PAIMON_ICON))
    monkeypatch.setattr(module.SettingsCache, "Read", lambda *_args: setting)
    monkeypatch.setattr(module.FileHelper, "GetConfFileLocation", lambda: "")
    monkeypatch.setattr(Miliastra, "LeaveMiliastra", lambda: done.append("leave"))
    monkeypatch.setattr(Miliastra, "EnterMiliastra", lambda: done.append("enter"))
    monkeypatch.setattr(CoreModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(CoreModule.RemoteRuns, "IsFollowed", lambda: isFollowed)
    monkeypatch.setattr(CoreModule.FileHelper, "WriteEndStatus", statuses.append)
    Game.EndScreen("error")
    assert done == expected
    assert statuses == ["error"]
