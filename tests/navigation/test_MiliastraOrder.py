"""The level is looked at before any stage, and the rewards are claimed before the extra stage and again after it."""

import pytest

from automaton_commons.utils.diagnostics.Logger import Logger
from gi_automaton.miliastra import MiliastraFarm as FarmModule
from gi_automaton.miliastra import MiliastraRewards as RewardsModule
from gi_automaton.miliastra.Miliastra import Miliastra

Farm = FarmModule.MiliastraFarm
Rewards = RewardsModule.MiliastraRewards
Lock = FarmModule.Lock


@pytest.fixture
def world(monkeypatch):
    state = {"calls": [], "locked": set(), "claims": [True, True], "capped": False}

    def record(name, result=None):
        return classmethod(lambda cls, *args: state["calls"].append(name) or result)

    def claim(cls, takesLock=True):
        state["calls"].append("outfit" if takesLock else "outfit again")
        return state["claims"].pop(0)

    def look(cls):
        state["calls"].append("level")
        Miliastra.levelCapped = state["capped"]
        if state["capped"]:
            state["locked"].add(Lock.MILIASTRA_WEEKLY_EXP)
        return state["capped"]

    monkeypatch.setattr(Logger, "Log", lambda *args, **kwargs: None)
    monkeypatch.setattr(FarmModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(FarmModule.Locale, "Get", lambda key: key)
    monkeypatch.setattr(FarmModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(FarmModule, "WaitSettled", lambda *args: True)
    monkeypatch.setattr(FarmModule, "Key", type("Key", (), {"MWPopular": "p"}))
    monkeypatch.setattr(Lock, "IsLocked", classmethod(lambda cls, id_: id_ in state["locked"]))
    monkeypatch.setattr(Lock, "IsUnlocked", classmethod(lambda cls, id_: id_ not in state["locked"]))
    monkeypatch.setattr(Lock, "UpdateLock", classmethod(lambda cls, id_: state["locked"].add(id_)))
    monkeypatch.setattr(Farm, "OpenRoom", classmethod(lambda cls, *args: False))
    monkeypatch.setattr(Farm, "FarmPopularStage", record("stage", 1))
    monkeypatch.setattr(Farm, "QuickStartGame", record("extra", True))
    monkeypatch.setattr(Farm, "ReturnToLobby", classmethod(lambda cls: None))
    monkeypatch.setattr(Farm, "WaitDismissingLevelUp", classmethod(lambda cls, *args: True))
    monkeypatch.setattr(Farm, "ResetLastAchievements", record("reset"))
    monkeypatch.setattr(Farm, "IsExpFarmOver", classmethod(look))
    monkeypatch.setattr(Rewards, "ClaimOutfit", classmethod(claim))
    monkeypatch.setattr(Rewards, "ClaimBattlePass", record("pass"))
    monkeypatch.setattr(Miliastra, "levelCapped", False)
    return state


def test_RewardsAreClaimedBeforeTheExtraStageAndAgainAfterIt(world):
    Farm.FarmRaimentCollection()
    assert world["calls"] == ["stage", "stage", "outfit", "pass", "extra", "reset", "outfit again"]


def test_WithoutTheExtraStageOneClaimIsEnough(world):
    world["locked"] = {Lock.MILIASTRA_EXTRA}
    Farm.FarmRaimentCollection()
    assert world["calls"] == ["stage", "stage", "outfit", "pass", "reset"]


def test_APointThatWasNotClaimedIsTriedAgainAndStillTakesTheLock(world):
    world["locked"] = {Lock.MILIASTRA_EXTRA}
    world["claims"] = [False, True]
    Farm.FarmRaimentCollection()
    assert world["calls"] == ["stage", "stage", "outfit", "pass", "reset", "outfit"]


def test_ACappedAccountStillPlaysTheExtraStage(world):
    world["capped"] = True
    Farm.CheckExpBeforeStages()
    Farm.FarmRaimentCollection()
    assert world["calls"] == ["level", "stage", "stage", "outfit", "pass", "extra", "reset", "outfit again"]


def test_ACapSeenBeforeTheStagesStillCountsWhenTheFarmIsSkipped(world):
    world["capped"] = True
    Farm.CheckExpBeforeStages()
    assert Farm.FarmExperience() == 0
    assert world["calls"] == ["level"]
    assert Miliastra.levelCapped is True


def test_ALockedWeekIsNotLookedAtAndForgetsTheLastAccountsCap(world):
    world["locked"] = {Lock.MILIASTRA_WEEKLY_EXP}
    Miliastra.levelCapped = True
    Farm.CheckExpBeforeStages()
    assert world["calls"] == []
    assert Miliastra.levelCapped is False


@pytest.mark.parametrize("takesLock, expected", [(True, [Lock.MILIASTRA_DAILY]), (False, [])])
def test_OnlyTheFirstClaimOfARunCountsTheDay(monkeypatch, takesLock, expected):
    taken = []
    shown = type("Shown", (), {"Wait": lambda self, *args: True})()
    monkeypatch.setattr(Logger, "Log", lambda *args, **kwargs: None)
    monkeypatch.setattr(RewardsModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(RewardsModule.Locale, "Get", lambda key: key)
    monkeypatch.setattr(RewardsModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(RewardsModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(Rewards.PopularMW, "TAB_ALERT", shown)
    monkeypatch.setattr(Rewards.PopularMW, "OUTFIT_PAGE", shown)
    monkeypatch.setattr(Rewards, "ClaimDailyPoint", classmethod(lambda cls: True))
    monkeypatch.setattr(Rewards, "ClaimOutfitPieces", classmethod(lambda cls: None))
    monkeypatch.setattr(Rewards, "ClaimBattlePassFromPopular", classmethod(lambda cls: None))
    monkeypatch.setattr(Lock, "IsUnlocked", classmethod(lambda cls, id_: True))
    monkeypatch.setattr(Lock, "UpdateLock", classmethod(lambda cls, id_: taken.append(id_)))

    assert Rewards.ClaimOutfit(takesLock) is True
    assert taken == expected
