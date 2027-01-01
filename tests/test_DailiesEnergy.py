"""Do dailies and resin, its preset run and Do everything: the order of the steps and what the report says."""

import pytest

import gi_automaton.suites.MacroSuites as MacroSuitesModule
from automaton_commons.gui import ConfigPayloadCore
from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.i18n.Locale import Locale
from automaton_commons.types import StageDatabaseCore
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.suites.LauncherSuites import LauncherSuites
from gi_automaton.suites.MacroSuites import MacroSuites
from gi_automaton.suites.PresetNotice import PresetNotice
from gi_automaton.types.LaunchOption import LaunchOption
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.calendar.DomainDays import DomainDays
from gi_automaton.utils.reporting.Report import GlobalReport

MONDAY = 0
STOPPED = ("nothing", "Combat", "stopped at the domain, fighting is not finished yet")


@pytest.fixture
def run(monkeypatch):
    """What was done, with 53 resin and 2 Condensed Resin read; `saved` is the account's preset stage."""
    state = {"done": [], "report": [], "resin": 53, "condensed": 2, "saved": [StageType.ARTIFACTS, 2], "picks": True,
             "recovers": True}
    done = state["done"]

    def ReadResin():
        done.append("resin")
        gameState = State.GetInstance()
        gameState.SetOcrResin(state["resin"])
        gameState.SetCondensedResin(state["condensed"])
        gameState.SetResin(state["resin"] or 0)

    def PickStage():
        done.append("picker")
        State.GetInstance().SetStageTypeID(StageType.ARTIFACTS)
        State.GetInstance().SetStageID(2)
        return state["picks"]

    def EndReport():
        state["report"] = [(entry["status"], entry["name"], entry["detail"]) for entry in GlobalReport.message]
        done.append("report")

    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageDatabaseCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(ConfigPayloadCore, "StageIcon", lambda image: image)
    monkeypatch.setattr(Locale, "Get", staticmethod(lambda key: Lang_en.STRINGS.get(key, key)))
    monkeypatch.setattr(AccountSettings, "Read", staticmethod(lambda key, default="", account="": default))
    monkeypatch.setattr(DomainDays, "Today", staticmethod(lambda: MONDAY))
    monkeypatch.setattr(StageSelectCore, "PresetStageIDs", lambda: state["saved"])
    monkeypatch.setattr(MacroSuitesModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(MacroSuitesModule.Logger, "Log", lambda *args: None)
    monkeypatch.setattr(MacroSuitesModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(LauncherSuites, "ReturnToWorld", lambda: done.append("world"))
    monkeypatch.setattr(LauncherSuites, "BackToGame", lambda: done.append("recover") or state["recovers"])
    monkeypatch.setattr(MacroSuites, "ReadResin", ReadResin)
    monkeypatch.setattr(MacroSuites, "_PickStage", PickStage)
    monkeypatch.setattr(MacroSuites, "RunPickedStage", lambda: done.append("domain"))
    monkeypatch.setattr(MacroSuites, "_ClaimDailies", lambda: done.append("kath and claims"))
    monkeypatch.setattr(MacroSuites, "_ClaimPassAndMail", lambda: done.append("claims"))
    monkeypatch.setattr(MacroSuites, "MiliastraCombo", lambda msgBoxInfo: done.append("miliastra"))
    monkeypatch.setattr(Game, "EndScreen", lambda status="completed": done.append("end " + status))
    monkeypatch.setattr(GlobalReport, "EndReport", EndReport)
    monkeypatch.setattr(GlobalReport, "AlertOrError", done.append)
    GlobalReport.Clear()
    yield state
    GlobalReport.Clear()


def test_ThePickedStageComesBeforeTheClaims(run):
    assert MacroSuites.DoDailiesEnergy() is True
    assert run["done"] == ["world", "picker", "domain", "kath and claims", "end completed", "report"]
    assert run["report"] == [STOPPED, ("info", "Macro", "Do dailies and resin")]


@pytest.mark.parametrize("macro", [MacroSuites.DoDailiesEnergy, MacroSuites.DoEverything])
def test_AClosedPickerEndsTheRun(run, macro):
    run["picks"] = False
    macro()
    assert run["done"] == ["world", "picker"]


def _Fail(*_args):
    raise RuntimeError("Couldn't reach it")


@pytest.mark.parametrize(("usePreset", "first"), [(False, "picker"), (True, "resin")])
def test_AFailedStageStillClaims(run, monkeypatch, usePreset, first):
    monkeypatch.setattr(MacroSuites, "RunPickedStage", _Fail)
    MacroSuites.DoEverything(usePreset)
    assert run["done"] == ["world", first, "recover", "kath and claims", "miliastra", "end completed", "report"]
    assert run["report"][0][:2] == ("error", "Couldn't reach it")
    assert GlobalReport.EndStatus("completed") == "error"


def test_NothingIsClaimedWhenTheGameIsStuck(run, monkeypatch):
    run["recovers"] = False
    monkeypatch.setattr(MacroSuites, "RunPickedStage", _Fail)
    MacroSuites.DoDailiesEnergyPreset()
    assert run["done"] == ["world", "resin", "recover", "end completed", "report"]


def test_AnErrorBeforeThePickEndsTheRun(run, monkeypatch):
    monkeypatch.setattr(MacroSuites, "_PickStage", _Fail)
    MacroSuites.DoEverything()
    assert run["done"] == ["world", "recover", "end error", "report"]


def test_ThePresetRunPlansAllTheResin(run):
    assert MacroSuites.DoDailiesEnergyPreset() is True
    assert run["done"] == ["world", "resin", "domain", "kath and claims", "end completed", "report"]
    gameState = State.GetInstance()
    assert (gameState.GetResin(), gameState.GetRuns(), gameState.GetCondensedRuns()) == (40, [40], 2)
    assert run["report"][-1] == ("info", "Macro", "Do preset stage")


@pytest.mark.parametrize(("resin", "condensed", "item"), [
    (19, 0, ("nothing", "Combat", "no resin left")),
    (None, None, ("failed", "Combat", "the resin could not be read")),
])
def test_WithoutResinThePresetRunOnlyClaims(run, resin, condensed, item):
    run.update(resin=resin, condensed=condensed)
    MacroSuites.DoDailiesEnergyPreset()
    assert run["done"] == ["world", "resin", "world", "kath and claims", "end completed", "report"]
    assert run["report"][0] == item


def test_ACondensedResinIsEnoughToGo(run):
    run.update(resin=0, condensed=1)
    MacroSuites.DoDailiesEnergyPreset()
    assert "domain" in run["done"]


def test_AClosedSeriesIsSkippedWithoutReadingTheResin(run):
    run["saved"] = [StageType.TALENT_MATERIALS, 2]
    MacroSuites.DoDailiesEnergyPreset()
    assert run["done"] == ["world", "kath and claims", "end completed", "report"]
    assert run["report"][0] == ("nothing", "Combat", "Only open on Tue, Fri, Sun")


def test_NoSavedStageStopsDoEverything(run):
    run["saved"] = [0, 0]
    MacroSuites.DoEverything(usePreset=True)
    assert run["done"] == ["preset.not_configured"]


@pytest.mark.parametrize(("usePreset", "first"), [(False, "picker"), (True, "resin")])
def test_DoEverythingAddsMiliastraAndReportsOnce(run, usePreset, first):
    MacroSuites.DoEverything(usePreset)
    assert run["done"] == ["world", first, "domain", "kath and claims", "miliastra", "end completed", "report"]
    assert run["report"] == [STOPPED, ("info", "Macro", "Do everything")]


@pytest.mark.parametrize(("play", "steps", "name"), [
    (LauncherSuites.PlayGameDailiesEnergyPreset, [], "Do dailies and resin (+ EnterGame)"),
    (LauncherSuites.PlayGameEverything, ["miliastra"], "Do everything (+ EnterGame)"),
])
def test_ALaunchLeavesKatheryneOut(run, monkeypatch, play, steps, name):
    monkeypatch.setattr("gi_automaton.suites.LauncherSuites.PresetStageIDs", lambda: run["saved"])
    monkeypatch.setattr(PresetNotice, "Show", lambda typeID, stageID, everything: run["done"].append(("card", everything)))
    monkeypatch.setattr(LauncherSuites, "EnterGameOrEnd", lambda: run["done"].append("enter") or True)
    play()
    assert run["done"] == [("card", bool(steps)), "enter", "world", "resin", "domain", "claims", *steps, "end completed",
                           "report"]
    assert run["report"][-1] == ("info", "Macro", name)


@pytest.mark.parametrize(("stygian", "location", "screen", "shown"), [
    (True, 0, 1, "battle_preparation"), (False, 3, 0, "popular"), (False, 0, 3, "events"), (False, 1, 3, "battle_preparation"),
    (False, 2, 2, "map"),
])
def test_TheCardNamesTheRealEndScreen(monkeypatch, stygian, location, screen, shown):
    monkeypatch.setattr(Game, "EndsInStygian", lambda: stygian)
    monkeypatch.setattr(Game, "EndLocationChoice", lambda: location)
    monkeypatch.setattr(Game, "EndScreenChoice", lambda: screen)
    assert PresetNotice._EndScreen() == shown
    assert f"gui.account_settings.end_screen.option_{shown}" in Lang_en.STRINGS


def test_TheUnfinishedLaunchModesAreMarked():
    marked = [key for key, button in LaunchOption.BUTTONS.items() if button.get("notWorking")]
    assert marked == [LaunchOption.DAILIES_ENERGY, LaunchOption.EVERYTHING]
    assert all(LaunchOption.NeedsStage(key) for key in marked)


def test_APresetStageIsNeverABoss():
    types = StageTypeDatabase.GetInstance()
    assert [entry.id for entry in types.GetAll() if not types.PresetAllowed(entry.id)] == [StageType.TROUNCE_DOMAINS]
    assert StageDatabase.GetInstance() is not None
