import pytest

from automaton_commons.utils.launch import GameCore as CoreModule
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.teleport.Teleportation import Teleportation
from gi_automaton.ui_navigation import Game as module
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Stygian import Stygian

KEYS = {"Bag": "bag", "Map": "map", "Events": "events", "MWPopular": "popular"}


@pytest.fixture
def run(monkeypatch):
    """Ends a run as the account's settings say; returns what was done and what the report calls failed."""
    state = {"done": [], "failed": [], "statuses": [], "slept": [], "blinks": 0, "gone": True, "stygian": True, "enters": True,
             "prepares": True}
    done = state["done"]

    def isInScreen(screen, _delay):
        if screen is Miliastra.PopularMW.STAR:
            return True
        if done and (done[-1] in KEYS.values()):  # the end screen covers the HUD, unless its key was dropped
            return state["blinks"] > 0 and bool(state.update(blinks=state["blinks"] - 1) or True)
        entered = state["enters"] and ("enter" in done)
        return ((state["inMiliastra"] and ("leave" not in done)) or entered) == (screen is Miliastra.PAIMON_ICON)

    def toStygian():
        done.append("stygian")
        if isinstance(state["stygian"], Exception):
            raise state["stygian"]
        return state["stygian"]

    def prepare():
        done.append("prepare")
        if isinstance(state["prepares"], Exception):
            raise state["prepares"]
        return state["prepares"]

    monkeypatch.setattr(Stygian, "OpenBattlePreparation", prepare)
    monkeypatch.setattr(CraftingBench, "CondenseBeforeEnd", lambda: done.append("condense"))
    monkeypatch.setattr(module, "Key", type("Key", (), KEYS))
    monkeypatch.setattr(module, "SendKey", done.append)
    monkeypatch.setattr(module, "WaitGone", lambda *_args: state["gone"])
    monkeypatch.setattr(module, "BackToScreen", lambda *_args: done.append("back"))
    monkeypatch.setattr(module, "Sleep", state["slept"].append)
    monkeypatch.setattr(module, "IsInScreen", isInScreen)
    monkeypatch.setattr(module.Locale, "Get", lambda key: "{place}" if (key == "navigation.couldnt_reach") else key)
    monkeypatch.setattr(module.GlobalReport, "AddItem", lambda _status, name: state["failed"].append(name))
    monkeypatch.setattr(Miliastra, "LeaveMiliastra", lambda: done.append("leave"))
    monkeypatch.setattr(Miliastra, "EnterMiliastra", lambda: done.append("enter"))
    monkeypatch.setattr(Teleportation, "ToStygianOnslaught", staticmethod(toStygian))
    monkeypatch.setattr(Teleportation, "ToTrain", staticmethod(lambda mustFace: done.append("train") or (not mustFace)))
    monkeypatch.setattr(CoreModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(CoreModule.FileHelper, "WriteEndStatus", state["statuses"].append)

    def end(location=0, screen=1, inMiliastra=False, isFollowed=False, inStygian=0, outbreak=False, condense=0):
        state["inMiliastra"] = inMiliastra
        settings = {"end_location": location, "end_screen": screen, "end_in_stygian": inStygian,
                    "condense_before_stygian": condense}
        monkeypatch.setattr(module.StygianOutbreak, "IsRunning", lambda: outbreak)
        monkeypatch.setattr(module.AccountSettings, "Read", lambda key, _default: settings[key])
        monkeypatch.setattr(CoreModule.RemoteRuns, "IsFollowed", lambda: isFollowed)
        Game.EndScreen("error")
        assert state["statuses"] == ["error"]
        return done

    end.state = state
    return end


@pytest.mark.parametrize(("location", "screen", "inMiliastra", "expected"), [
    (0, 0, False, ["bag"]),
    (0, 1, True, ["leave", "events"]),
    (0, 2, False, ["map"]),
    (1, 0, False, ["stygian", "bag"]),
    (1, 2, True, ["stygian", "map"]),
    (2, 1, True, ["train", "events"]),
    (1, 3, False, ["stygian", "prepare"]),
    (0, 3, True, ["leave", "events"]),
    (2, 3, False, ["train", "events"]),
    (3, 3, True, ["popular"]),
    (3, 1, False, ["enter", "popular"]),
    (3, 1, True, ["popular"]),
])
def test_ARunEndsAtItsLocationAndThenOnItsScreen(run, location, screen, inMiliastra, expected):
    assert run(location, screen, inMiliastra) == expected
    assert run.state["failed"] == []


@pytest.mark.parametrize(("location", "inMiliastra", "expected"), [(1, False, []), (1, True, ["leave"]), (3, True, ["leave"])])
def test_AQueueThatGoesOnInTheGameSkipsBoth(run, location, inMiliastra, expected):
    assert run(location, 1, inMiliastra, isFollowed=True) == expected


@pytest.mark.parametrize("result", [False, module.ScreenNavError("no map")])
def test_AnUnreachedLocationIsReportedAndTheScreenStillOpens(run, result):
    run.state["stygian"] = result
    assert run(1, 0) == ["stygian", "back", "bag"]
    assert run.state["failed"] == ["navigation.label.stygian"]


@pytest.mark.parametrize("result", [False, RuntimeError("the list stays open")])
def test_ABattlePreparationThatDoesNotOpenIsReported(run, result):
    run.state["prepares"] = result
    assert run(1, 3) == ["stygian", "prepare"]
    assert run.state["failed"] == ["navigation.label.battle_preparation"]


@pytest.mark.parametrize(("location", "screen", "inMiliastra"), [(0, 0, False), (1, 1, False), (2, 1, False), (3, 1, True)])
def test_DuringTheOutbreakTheCheckboxEndsInStygian(run, location, screen, inMiliastra):
    assert run(location, screen, inMiliastra, inStygian=1, outbreak=True) == ["stygian", "prepare"]


@pytest.mark.parametrize("location", [0, 1])
def test_TheResinIsCondensedBeforeStygian(run, location):
    assert run(location, inStygian=1, outbreak=True, condense=1) == ["condense", "stygian", "prepare"]


@pytest.mark.parametrize(("inStygian", "outbreak"), [(0, True), (1, False)])
def test_OutsideTheOutbreakOrWithoutTheCheckboxTheAccountsChoiceStays(run, inStygian, outbreak):
    assert run(2, 0, inStygian=inStygian, outbreak=outbreak, condense=1) == ["train", "bag"]


def test_AnUnreachedStygianFallsBackToTheAccountsChoice(run):
    run.state["stygian"] = False
    assert run(2, 0, inStygian=1, outbreak=True) == ["stygian", "back", "train", "bag"]
    assert run.state["failed"] == ["navigation.label.stygian"]


def test_WithoutStygianThereIsNoBattlePreparation(run):
    run.state["stygian"] = False
    assert run(1, 3) == ["stygian", "back", "events"]
    assert run.state["failed"] == ["navigation.label.stygian"]


def test_MiliastraThatDoesNotOpenIsReported(run):
    run.state["enters"] = False
    assert run(3) == ["enter"]
    assert run.state["failed"] == ["navigation.label.miliastra"]


def test_TheScreenKeyIsPressedAgainWhileTheWorldStaysUp(run):
    run.state["gone"] = False
    assert run(0, 2) == ["map"] * Game.ARRIVAL_TRIES


@pytest.mark.parametrize(("location", "waits"), [(0, []), (1, [Game.ARRIVAL_MS]), (3, [Game.ARRIVAL_MS])])
def test_OnlyATripIsGivenTimeBeforeTheFirstPress(run, location, waits):
    run(location)
    assert run.state["slept"] == waits


def test_AnUnreachedLocationFromMiliastraLeavesItForTheScreen(run):
    run.state["stygian"] = False
    assert run(1, 0, inMiliastra=True) == ["stygian", "back", "leave", "bag"]


def test_AWorldThatOnlyBlinkedIsPressedAgain(run):
    run.state["blinks"] = 1
    assert run(0, 1) == ["events", "events"]
