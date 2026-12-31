import pytest

from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton import Constants
from gi_automaton.Constants import Nation
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.dailies.Katherine import Katherine
from gi_automaton.gui import NavigationMenu as module
from gi_automaton.gui.MacroMenu import SectionsJson
from gi_automaton.gui.NavigationMenu import DevMode, NavigationMenu
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.movement.dailies.CraftingBenchMovement import CraftingBenchMovement
from gi_automaton.movement.dailies.KathMovement import KathMovement
from gi_automaton.teleport.Teleportation import LOBBY_MILIASTRA, LOBBY_TEAPOT
from gi_automaton.ui_navigation.Game import Game


@pytest.fixture(autouse=True)
def giStrings(tmp_path, monkeypatch):
    """The GI strings, with the language read from an empty data folder in tmp_path."""
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "App", Constants.App)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))
    monkeypatch.setattr(DevMode, "IsEnabled", lambda: False)


def _Lobbies(currentLobby):
    return SectionsJson(NavigationMenu.Sections(currentLobby))[0]


def test_CurrentLobbyIsNamedAndItsButtonDisabled():
    lobbies = _Lobbies(LOBBY_TEAPOT)
    assert lobbies["note"] == "Currently in: Teapot"
    assert [(item["label"], item["enabled"]) for item in lobbies["items"]] == [
        ("Teyvat", True), ("Train", True), ("Teapot", False), ("Miliastra", True)]


def test_InAMenuDisablesNothing():
    lobbies = _Lobbies(None)
    assert lobbies["note"] == "Currently in a menu"
    assert all(item["enabled"] for item in lobbies["items"])


def test_OnlyTheLobbiesCarryANote():
    sections = SectionsJson(NavigationMenu.Sections(LOBBY_MILIASTRA))
    assert [section["note"] for section in sections[1:]] == ["", ""]
    assert all(item["enabled"] for section in sections[1:] for item in section["items"])


def test_TheDevButtonsAreOnlyThereInDevMode(monkeypatch):
    def Labels():
        return [item["label"] for section in SectionsJson(NavigationMenu.Sections()) for item in section["items"]]

    dev = ["TrainKath", "TrainForge", "End screen", "Stage select"]
    assert ("Train" in Labels()) and not (set(dev) & set(Labels()))
    monkeypatch.setattr(DevMode, "IsEnabled", lambda: True)
    assert Labels()[-4:] == dev


@pytest.mark.parametrize(("reached", "expected"), [(True, ["go"]), (False, ["go", "said"])])
@pytest.mark.parametrize(("button", "walk", "opening"), [
    (module._TrainKath, (KathMovement, "ToNationKath"), (Katherine, "OpenKath")),
    (module._TrainForge, (CraftingBenchMovement, "ToNationCraftingBench"), (CraftingBench, "OpenCraftingBench")),
])
def test_TheTrainButtonsOnlyWalkThere(monkeypatch, button, walk, opening, reached, expected):
    done = []
    monkeypatch.setattr(*walk, staticmethod(lambda nation: done.append("go") or (reached and (nation == Nation.TRAIN))))
    monkeypatch.setattr(*opening, staticmethod(lambda: done.append("open") or True))
    monkeypatch.setattr(module.StatusOverlay, "Step", lambda _text: done.append("said"))
    monkeypatch.setattr(module, "Sleep", lambda _ms: None)
    button()
    assert done == expected


@pytest.mark.parametrize(("reply", "ended"), [
    ({"ok": 1, "values": {"end_location": 2, "end_screen": 0}}, [(2, 0)]), ({"ok": 0, "values": {}}, []), ("", [])])
def test_TheEndScreenButtonAsksFirstAndEndsThere(monkeypatch, reply, ended):
    asked, done = [], []
    monkeypatch.setattr(module.GuiBridge, "RequestWhileShown", lambda _type, data: asked.append(data["values"]) or reply)
    monkeypatch.setattr(module, "ActivateGame", lambda: None)
    monkeypatch.setattr(module, "_LeaveStygian", lambda: None)
    monkeypatch.setattr(module.StatusOverlay, "RunMacro", lambda _label, action: action())
    monkeypatch.setattr(Game, "EndLocationChoice", lambda: 1)
    monkeypatch.setattr(Game, "EndScreenChoice", lambda: 2)
    monkeypatch.setattr(Game, "EndLikeARun", lambda location, screen: done.append((location, screen)))
    module._AskEndScreen()
    assert (asked, done) == ([{"end_location": 1, "end_screen": 2}], ended)


def test_EveryTripLeavesStygianFirst(monkeypatch):
    done = []
    monkeypatch.setattr(module, "_LeaveStygian", lambda: done.append("leave"))
    monkeypatch.setattr(module.StatusOverlay, "RunMacro", lambda _label, action: action())
    module._Run("Train", lambda: done.append("go"))()
    assert done == ["leave", "go"]
