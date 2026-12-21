import pytest

from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton import Constants
from gi_automaton.gui.MacroMenu import SectionsJson
from gi_automaton.gui.NavigationMenu import NavigationMenu
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.teleport.Teleportation import LOBBY_MILIASTRA, LOBBY_TEAPOT


@pytest.fixture(autouse=True)
def giStrings(tmp_path, monkeypatch):
    """The GI strings, with the language read from an empty data folder in tmp_path."""
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "App", Constants.App)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))


def _Lobbies(currentLobby):
    return SectionsJson(NavigationMenu.Sections(currentLobby))[0]


def test_CurrentLobbyIsNamedAndItsButtonDisabled():
    lobbies = _Lobbies(LOBBY_TEAPOT)
    assert lobbies["note"] == "Currently in: Teapot"
    assert [(item["label"], item["enabled"]) for item in lobbies["items"]] == [
        ("Teyvat", True), ("Teapot", False), ("Miliastra", True)]


def test_InAMenuDisablesNothing():
    lobbies = _Lobbies(None)
    assert lobbies["note"] == "Currently in a menu"
    assert all(item["enabled"] for item in lobbies["items"])


def test_OnlyTheLobbiesCarryANote():
    sections = SectionsJson(NavigationMenu.Sections(LOBBY_MILIASTRA))
    assert [section["note"] for section in sections[1:]] == ["", ""]
    assert all(item["enabled"] for section in sections[1:] for item in section["items"])
