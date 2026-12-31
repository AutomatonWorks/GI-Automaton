import pytest

from gi_automaton.ui_navigation import Stygian as module
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Stygian import Stygian


@pytest.fixture
def game(monkeypatch):
    """Stygian with every screen reached unless it is in `missing`; returns what was done."""
    state = {"done": [], "missing": [], "perilous": False}
    done = state["done"]

    def Reached(screen, *_args, **_kwargs):
        return screen not in state["missing"]

    def IsInScreen(screen, *_args):
        return (not state["perilous"]) if (screen is Stygian.NORMAL_BAR) else Reached(screen)

    def ClickUntil(target, screen, *_args, **_kwargs):
        done.append(target.name)
        return Reached(screen)

    monkeypatch.setattr(module, "Key", type("Key", (), {"Interact": "f", "MoveForward": "w"}))
    monkeypatch.setattr(module, "Send", done.append)
    monkeypatch.setattr(module, "Sleep", lambda _ms: None)
    monkeypatch.setattr(module, "WaitSettled", Reached)
    monkeypatch.setattr(module, "IsInScreen", IsInScreen)
    monkeypatch.setattr(module, "ClickUntil", ClickUntil)
    monkeypatch.setattr(module, "ClickWhile", lambda target, *_args, **_kwargs: done.append(target.name) or True)
    monkeypatch.setattr(module, "SendKeyUntil", lambda key, screen, *_args: done.append(key) or Reached(screen))
    monkeypatch.setattr(module.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(Game, "OpenFrom", lambda _world, key: done.append(key) or True)
    return state


@pytest.mark.parametrize(("perilous", "switch"), [(False, []), (True, ["Stygian.MODE_SWITCH"])])
def test_ItPicksHardInNormalChallengeAndOpensTheTeams(game, perilous, switch):
    game["perilous"] = perilous
    assert Stygian.OpenBattlePreparation()
    assert game["done"] == ["f", *switch, "Stygian.DIFFICULTY_ARROW", "Stygian.HARD", "f", "{w down}", "{w up}", "f"]


def test_ItNeverStartsWithoutTheDifficulty(game):
    game["missing"] = [Stygian.DIFFICULTY_LIST]
    assert not Stygian.OpenBattlePreparation()
    assert game["done"] == ["f", "Stygian.DIFFICULTY_ARROW"]


def test_ItStopsWalkingWhenNoPromptShows(game):
    game["missing"] = [Game.UI.INTERACT_PROMPT]
    assert not Stygian.OpenBattlePreparation()
    assert game["done"][-2:] == ["{w down}", "{w up}"]


@pytest.mark.parametrize(("missing", "expected"), [([], ["esc", "Stygian.EXIT"]), ([Stygian.EXIT], ["esc"])])
def test_LeavingTheArenaConfirmsTheBoxEscOpens(game, missing, expected):
    game["missing"] = missing
    assert Stygian.LeaveArena() == (not missing)
    assert game["done"] == expected


def test_AnExitBoxThatStaysOpenIsNoError(game, monkeypatch):
    def Stuck(*_args, **_kwargs):
        raise RuntimeError("still present")

    monkeypatch.setattr(module, "ClickWhile", Stuck)
    assert Stygian.LeaveArena() is False


@pytest.mark.parametrize(("place", "expected"), [
    ("teams", ["back", "leave"]), ("arena", ["back", "leave"]), ("challenge", ["back"]), ("elsewhere", [])])
def test_ATripLeavesTheTeamScreenAndTheArena(monkeypatch, place, expected):
    state = {"place": place}
    done = []

    def IsInScreen(screen, _delay):
        if screen is Stygian.IN_ARENA:
            return state["place"] == "arena"
        return state["place"] in ("teams", "arena", "challenge")

    def Back(*_args):
        done.append("back")
        state["place"] = "world" if (place == "challenge") else "arena"

    monkeypatch.setattr(module, "IsInScreen", IsInScreen)
    monkeypatch.setattr(module, "BackToScreen", Back)
    monkeypatch.setattr(Stygian, "LeaveArena", lambda: done.append("leave"))
    Stygian.LeaveForTrip()
    assert done == expected
