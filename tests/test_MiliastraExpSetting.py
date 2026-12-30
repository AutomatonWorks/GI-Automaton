"""An account with Farm EXP off never farms Miliastra EXP, whatever its locks say, and keeps its other rewards."""

import pytest

from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards
from gi_automaton.suites import MacroSuites as SuitesModule
from gi_automaton.utils.locks.Lock import Lock

MacroSuites = SuitesModule.MacroSuites


@pytest.fixture
def world(monkeypatch):
    state = {"settings": {}, "locked": set(), "calls": [], "report": [], "alerts": [], "inLobby": False}

    def record(name, result=None):
        return classmethod(lambda cls, *args: state["calls"].append(name) or result)

    monkeypatch.setattr(AccountSettings, "Read", staticmethod(
        lambda key, default="", account="": state["settings"].get(key, default)))
    monkeypatch.setattr(Lock, "IsLocked", classmethod(lambda cls, id_: id_ in state["locked"]))
    monkeypatch.setattr(Lock, "IsUnlocked", classmethod(lambda cls, id_: id_ not in state["locked"]))
    monkeypatch.setattr(SuitesModule.Logger, "Log", lambda *args, **kwargs: None)
    monkeypatch.setattr(SuitesModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(SuitesModule.Locale, "Get", Lang_en.STRINGS.__getitem__)
    monkeypatch.setattr(SuitesModule.GuiBridge, "Alert", lambda text, *args: state["alerts"].append(text))
    monkeypatch.setattr(SuitesModule, "IsInScreen", lambda *args: state["inLobby"])
    monkeypatch.setattr(SuitesModule.GlobalReport, "Clear", lambda: None)
    monkeypatch.setattr(SuitesModule.GlobalReport, "EndReport", lambda: None)
    monkeypatch.setattr(SuitesModule.GlobalReport, "message", state["report"])
    monkeypatch.setattr(MiliastraFarm, "FarmRaimentCollection", record("raiment"))
    monkeypatch.setattr(MiliastraFarm, "CheckExpBeforeStages", record("check"))
    monkeypatch.setattr(MiliastraFarm, "FarmExperience", record("exp", 3))
    monkeypatch.setattr(MiliastraRewards, "ClaimPendingRewards", record("pending"))
    monkeypatch.setattr(MiliastraRewards, "ClaimBattlePass", record("pass"))
    monkeypatch.setattr(Miliastra, "LeaveMiliastra", record("leave"))
    return state


def test_ExpIsFarmedByDefault(world):
    MacroSuites.MiliastraCombo(False)
    assert world["calls"] == ["check", "raiment", "exp", "pass"]
    assert {"status": "done", "name": "Miliastra EXP", "detail": "3 rounds"} in world["report"]


def test_TheComboKeepsTheDailiesAndRewardsWithExpOff(world):
    world["settings"]["FarmMiliastraExp"] = "0"
    MacroSuites.MiliastraCombo(False)
    assert world["calls"] == ["raiment", "pass"]
    assert not any(line["name"] == "Miliastra EXP" for line in world["report"])


def test_TheComboStaysOutWithExpOffAndTheDailiesDone(world):
    world["settings"]["FarmMiliastraExp"] = "0"
    world["locked"] = {Lock.MILIASTRA_DAILY}
    MacroSuites.MiliastraCombo(False)
    assert world["calls"] == []
    assert world["report"] == [{"status": "locked", "name": "Miliastra", "detail": "dailies already done"}]


def test_InTheLobbyWithEverythingLockedItStillClaims(world, monkeypatch):
    world["inLobby"] = True
    world["locked"] = {Lock.MILIASTRA_DAILY, Lock.MILIASTRA_EXTRA, Lock.MILIASTRA_WEEKLY_EXP}
    monkeypatch.setattr(MiliastraFarm, "FarmExperience", classmethod(lambda cls: 0))
    monkeypatch.setattr(Miliastra, "levelCapped", True)
    MacroSuites.MiliastraCombo()
    assert world["calls"] == ["pending", "pass", "leave"]
    assert world["report"] == [
        {"status": "locked", "name": "Miliastra Dailies", "detail": "already claimed"},
        {"status": "nothing", "name": "Miliastra EXP", "detail": "nothing to farm"},
        {"status": "info", "name": "Macro", "detail": "Miliastra Combo"},
    ]


def test_InTheLobbyWithExpOffAndTheDailiesDoneItStillClaims(world):
    world["inLobby"] = True
    world["settings"]["FarmMiliastraExp"] = "0"
    world["locked"] = {Lock.MILIASTRA_DAILY}
    MacroSuites.MiliastraCombo()
    assert world["calls"] == ["pending", "pass", "leave"]


@pytest.mark.parametrize("byHand", [True, False])
def test_OutsideMiliastraWithEverythingLockedItStaysOut(world, byHand):
    world["locked"] = {Lock.MILIASTRA_DAILY, Lock.MILIASTRA_EXTRA, Lock.MILIASTRA_WEEKLY_EXP}
    MacroSuites.MiliastraCombo(byHand)
    assert world["calls"] == []


def test_TheComboStillFarmsWithTheDailiesDone(world):
    world["locked"] = {Lock.MILIASTRA_DAILY}
    MacroSuites.MiliastraCombo(False)
    assert world["calls"] == ["pending", "exp", "pass"]


def test_TheExpMacroSaysWhyItDoesNothing(world):
    world["settings"]["FarmMiliastraExp"] = "0"
    MacroSuites.OnlyMiliastraEXP()
    assert world["calls"] == []
    assert world["alerts"] == [Lang_en.STRINGS["alert.miliastra_exp_off"]]


def test_TheExpMacroFarmsByDefault(world):
    MacroSuites.OnlyMiliastraEXP()
    assert world["calls"] == ["exp", "pass", "leave"]


def _CappedFarm(monkeypatch, rounds):
    def farm(cls):
        Miliastra.levelCapped = True
        return rounds

    monkeypatch.setattr(Miliastra, "levelCapped", False)
    monkeypatch.setattr(MiliastraFarm, "FarmExperience", classmethod(farm))


def test_TheReportSaysTheLevelCapWasReached(world, monkeypatch):
    _CappedFarm(monkeypatch, 0)
    MacroSuites.MiliastraCombo(False)
    expLines = [line for line in world["report"] if line["name"] == "Miliastra EXP"]
    assert expLines == [{"status": "info", "name": "Miliastra EXP", "detail": "level cap reached"}]


def test_TheExpMacroSaysTheLevelCapWasReached(world, monkeypatch):
    _CappedFarm(monkeypatch, 0)
    MacroSuites.OnlyMiliastraEXP()
    assert world["alerts"] == [Lang_en.STRINGS["alert.miliastra_level_cap"]]
