from types import SimpleNamespace

import pytest

from automaton_commons.utils.diagnostics.Logger import Logger
from gi_automaton.miliastra import Miliastra as MiliastraModule
from gi_automaton.miliastra import MiliastraFarm as FarmModule
from gi_automaton.miliastra import MiliastraRewards as RewardsModule
from gi_automaton.miliastra import PopularGenshinSimulator as SimulatorModule

Miliastra = MiliastraModule.Miliastra
Farm = FarmModule.MiliastraFarm
Rewards = RewardsModule.MiliastraRewards
Simulator = SimulatorModule.PopularGenshinSimulator


@pytest.fixture(autouse=True)
def _SilentLogger(monkeypatch):
    monkeypatch.setattr(Logger, "Log", lambda *args, **kwargs: None)


def _Recorder(calls, name, result=True):
    def record(*args, **kwargs):
        calls.append((name, args, kwargs))
        return result
    return record


def _Quiet(monkeypatch, module):
    monkeypatch.setattr(module.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(module.Locale, "Get", lambda key: key)


class _Always:
    def __init__(self, result):
        self.result = result

    def Wait(self, *args):
        return self.result


def test_ClickWhileShownLogsInsteadOfRaisingWhenTheButtonNeverClears(monkeypatch):
    def stuck(*args, **kwargs):
        raise RuntimeError("still present")

    monkeypatch.setattr(MiliastraModule, "ClickWhile", stuck)

    assert Miliastra.ClickWhileShown(Miliastra.InGame.RETURN_LOBBY, 200) is False


def test_ClickWhileShownClicksTheButtonWhileItShows(monkeypatch):
    calls = []
    monkeypatch.setattr(MiliastraModule, "ClickWhile", _Recorder(calls, "while"))
    button = Miliastra.InGame.RETURN_LOBBY

    assert Miliastra.ClickWhileShown(button, 200) is True

    assert calls[0][1][:2] == (button, button)
    assert calls[0][1][5] == 200


def test_QuitRoomSkipsTheConfirmClickWhenTheDialogNeverShows(monkeypatch):
    calls = []
    _Quiet(monkeypatch, MiliastraModule)
    monkeypatch.setattr(MiliastraModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(MiliastraModule, "ClickUntil", _Recorder(calls, "until", False))
    monkeypatch.setattr(MiliastraModule, "Click", _Recorder(calls, "click"))
    monkeypatch.setattr(MiliastraModule, "IsInScreen", _Recorder(calls, "screen"))

    Miliastra.QuitRoom()

    assert [call[0] for call in calls] == ["until", "screen"]


def test_StartMWStageReportsWhetherTheDoorWasThere(monkeypatch):
    keys = []
    _Quiet(monkeypatch, MiliastraModule)
    monkeypatch.setattr(MiliastraModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(MiliastraModule, "SendKey", keys.append)
    monkeypatch.setattr(MiliastraModule, "Key", SimpleNamespace(MWInteract="f"))
    monkeypatch.setattr(Miliastra, "LOBBY_DOOR", _Always(True))
    assert Miliastra.StartMWStage() is True
    assert len(keys) == 1

    monkeypatch.setattr(Miliastra, "LOBBY_DOOR", _Always(False))
    assert Miliastra.StartMWStage() is False
    assert len(keys) == 1


def test_FarmPopularStageWaitsForTheLobbyAfterEachRunAndCountsThem(monkeypatch):
    calls = []
    _Quiet(monkeypatch, FarmModule)
    stage = SimpleNamespace(ID=1, DoActions=lambda: calls.append(("actions", (), {})))
    monkeypatch.setattr(Farm, "QuickStartGame", classmethod(lambda cls, guid: calls.append(("start", (), {})) or True))
    monkeypatch.setattr(Farm, "ReturnToLobby", classmethod(lambda cls: calls.append(("return", (), {}))))
    monkeypatch.setattr(Farm, "WaitDismissingLevelUp", classmethod(lambda cls, pixel, delay: calls.append(("lobby", (), {}))))
    monkeypatch.setattr(FarmModule, "BackToScreen", _Recorder(calls, "back"))
    monkeypatch.setattr(FarmModule, "WaitSettled", _Recorder(calls, "settled"))

    runs = Farm.FarmPopularStage(stage, 2)

    assert runs == 2
    assert [call[0] for call in calls] == ["start", "actions", "return", "lobby"] * 2 + ["back", "settled"]


def test_FarmPopularStageCountsOnlyTheRunsThatStarted(monkeypatch):
    results = iter([True, False])
    _Quiet(monkeypatch, FarmModule)
    stage = SimpleNamespace(ID=1, DoActions=lambda: None)
    monkeypatch.setattr(Farm, "QuickStartGame", classmethod(lambda cls, guid: next(results)))
    monkeypatch.setattr(Farm, "ReturnToLobby", classmethod(lambda cls: None))
    monkeypatch.setattr(Farm, "WaitDismissingLevelUp", classmethod(lambda cls, pixel, delay: True))
    monkeypatch.setattr(FarmModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule, "WaitSettled", lambda *args: True)

    assert Farm.FarmPopularStage(stage, 2) == 1


def test_FarmExperienceGivesUpWhenTheStageNeverStarts(monkeypatch):
    starts = []
    _Quiet(monkeypatch, FarmModule)
    monkeypatch.setattr(FarmModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule, "Checkpoint", lambda: None)
    monkeypatch.setattr(FarmModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule.Lock, "IsLocked", lambda lock: False)
    monkeypatch.setattr(Farm, "IsExpFarmOver", classmethod(lambda cls: False))
    monkeypatch.setattr(Farm, "OpenRoom", classmethod(lambda cls, *args: False))
    monkeypatch.setattr(Farm, "CreateRoom", classmethod(lambda cls, guid: None))
    monkeypatch.setattr(Farm, "StartMWStage", classmethod(lambda cls: starts.append(1) or False))

    assert Farm.FarmExperience() == 0
    assert len(starts) == 1 + FarmModule.MAX_FAILED_STARTS


def test_FarmExperiencePlaysAStageThatStartsAtTheLastTry(monkeypatch):
    starts = iter([False] * FarmModule.MAX_FAILED_STARTS + [True] + [False] * (1 + FarmModule.MAX_FAILED_STARTS))
    played = []
    _Quiet(monkeypatch, FarmModule)
    monkeypatch.setattr(FarmModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule, "Checkpoint", lambda: None)
    monkeypatch.setattr(FarmModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule.Lock, "IsLocked", lambda lock: False)
    monkeypatch.setattr(FarmModule.XPFarmAuto, "DoActions", lambda: played.append(1))
    for name in ("IsExpFarmOver", "OpenRoom", "CreateRoom", "ReturnToLobby", "ResetLastAchievements"):
        monkeypatch.setattr(Farm, name, classmethod(lambda cls, *args: False))
    monkeypatch.setattr(Farm, "StartMWStage", classmethod(lambda cls: next(starts)))

    assert Farm.FarmExperience() == 1
    assert len(played) == 1


@pytest.mark.parametrize("cleared", [True, False])
def test_QuickStartOnlyCountsWhenTheStartButtonWentAway(monkeypatch, cleared):
    _Quiet(monkeypatch, MiliastraModule)
    monkeypatch.setattr(Miliastra, "OpenPopularStageByGuid", classmethod(lambda cls, *args: True))
    monkeypatch.setattr(Miliastra, "ClickWhileShown", classmethod(lambda cls, *args: cleared))
    assert Miliastra.QuickStartGame(1) is cleared


def test_ALevelUpScreenThatNeverClosesEndsTheWait(monkeypatch):
    clock = [0]
    clicks = []

    def Click(*args):
        clicks.append(1)
        clock[0] += 600

    monkeypatch.setattr(MiliastraModule, "TickCount", lambda: clock[0])
    monkeypatch.setattr(MiliastraModule, "Click", Click)
    monkeypatch.setattr(Miliastra, "IsLevelUpScreen", classmethod(lambda cls: True))
    assert Miliastra.WaitDismissingLevelUp(_Always(None), 3000) is False
    assert len(clicks) > MiliastraModule.MAX_LEVEL_UPS


def test_ClaimMissionsStopAtTheCapWhenTheDotNeverClears(monkeypatch):
    clicks = []
    _Quiet(monkeypatch, RewardsModule)
    monkeypatch.setattr(RewardsModule, "Back", SimpleNamespace(MILIASTRA=_Always(True)))
    monkeypatch.setattr(RewardsModule, "SendKey", lambda key: None)
    monkeypatch.setattr(RewardsModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(RewardsModule, "Click", lambda *args: clicks.append(args))
    monkeypatch.setattr(RewardsModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(Rewards, "DismissRewardScreen", classmethod(lambda cls: None))
    monkeypatch.setattr(Rewards, "BP", SimpleNamespace(CLAIM="claim", MISSION=_Always(True), REWARDS=_Always(False)))

    Rewards.ClaimBattlePassScreen()

    assert len(clicks) == RewardsModule.MAX_MISSION_CLAIMS


def test_DismissRewardScreenPressesEscOnlyWhenTheScreenWasCovered(monkeypatch):
    keys = []
    monkeypatch.setattr(RewardsModule, "SendKey", keys.append)
    monkeypatch.setattr(RewardsModule, "WaitSettled", lambda *args: True)

    monkeypatch.setattr(RewardsModule, "WaitGone", lambda *args: True)
    Rewards.DismissRewardScreen()
    assert keys == ["esc"]

    monkeypatch.setattr(RewardsModule, "WaitGone", lambda *args: False)
    Rewards.DismissRewardScreen()
    assert keys == ["esc"]


def test_DailyPointStopsClickingOnceTheCheckMarkShows(monkeypatch):
    calls = []
    claimed = _Always(False)
    monkeypatch.setattr(Rewards.PopularMW, "DAILY_CLAIMED", claimed)
    monkeypatch.setattr(RewardsModule, "ClickUntil", _Recorder(calls, "until"))

    assert Rewards.ClaimDailyPoint() is True
    assert len(calls) == 1
    assert calls[0][1][:2] == (Rewards.PopularMW.CLAIM_DAILY, claimed)


def test_SimulatorGivesUpWhenTheWheelNeverShows(monkeypatch):
    walked = []
    monkeypatch.setattr(Simulator, "GREEN_WHEEL", _Always(False))
    monkeypatch.setattr(SimulatorModule, "Key", SimpleNamespace(MWInteract="f"))
    monkeypatch.setattr(SimulatorModule, "SendKeyUntil", lambda *args: False)
    monkeypatch.setattr(SimulatorModule.WorldMovement, "WalkUntilDialogue", lambda *args: walked.append(args))

    Simulator.DoActions()

    assert walked == []
