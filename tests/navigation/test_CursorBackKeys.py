import importlib

import pytest

from automaton_commons.screen.navigation import ButtonKeys as ButtonKeysModule
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from gi_automaton import Constants
from gi_automaton.ui_navigation.keyhints import CursorBackKeys as CursorBackModule

WAIT = CursorBackModule.CursorBackKeys.CURSOR_BACK_MS


class _Button:
    def GetCoords(self) -> list[int]:
        return [100, 200]


# KeyCaps reads the conf on import, so the screens load only once the fixture has set it up.
def _Screen(path):
    module = importlib.import_module(f"gi_automaton.ui_navigation.keyhints.{path}")
    return getattr(module, path.split(".")[-1])


@pytest.fixture
def mouse(monkeypatch, tmp_path):
    log = []

    def Click(button, x, y, count, speed) -> None:
        log.append(("click", x, y))

    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelperModule.FileHelper, "dataDir", str(tmp_path))
    monkeypatch.setattr(QoLKey, "Get", classmethod(lambda cls, iniKey, default: default))
    monkeypatch.setattr(ButtonKeysModule, "MouseClick", Click)
    monkeypatch.setattr(CursorBackModule, "MouseClick", Click)
    monkeypatch.setattr(CursorBackModule, "MouseGetPos", lambda: (5, 7))
    monkeypatch.setattr(CursorBackModule, "Sleep", lambda ms: log.append(("sleep", ms)))
    monkeypatch.setattr(CursorBackModule, "MouseMove", lambda x, y, speed: log.append(("move", x, y)))
    return log


@pytest.mark.parametrize("key", ["r", "t"])
def test_SecondAndThirdActionPutTheCursorBackAfterTheWait(mouse, key):
    keys = CursorBackModule.CursorBackKeys("Keys", None, {key: _Button()}, {})
    keys.Keys()[key]()
    assert mouse == [("click", 100, 200), ("sleep", WAIT), ("move", 5, 7)]


def test_MainActionLeavesTheCursorOnTheButton(mouse):
    keys = CursorBackModule.CursorBackKeys("Keys", None, {"f": _Button(), "r": _Button()}, {})
    keys.Keys()["f"]()
    assert mouse == [("click", 100, 200)]


def test_EventsScreenPutsTheCursorBackOnlyForTheSecondAction(mouse, monkeypatch):
    EventsScreen = _Screen("activities.EventsScreen")
    monkeypatch.setattr(EventsScreen, "LEFT_BUTTON", _Button())
    monkeypatch.setattr(EventsScreen, "RIGHT_BUTTON", _Button())
    screen = EventsScreen()
    screen.left = "details"
    screen.right = "go"
    screen.Keys()["r"]()
    assert mouse == [("click", 100, 200), ("sleep", WAIT), ("move", 5, 7)]
    mouse.clear()
    screen.Keys()["f"]()
    assert mouse == [("click", 100, 200)]


def test_LockThatSlidesPutsTheCursorBack(mouse, monkeypatch):
    slidingKeys = [keys for keys in _Screen("equipment.EquipButtons").All() if hasattr(keys, "column")]
    assert len(slidingKeys) == 2
    for keys in slidingKeys:
        monkeypatch.setattr(keys, "button", _Button())
        keys._y = 300
        keys.Keys()["t"]()
        assert mouse == [("click", 100, 300), ("sleep", WAIT), ("move", 5, 7)]
        mouse.clear()


@pytest.mark.parametrize("screen", [
    "inventory.BagButtons", "activities.MailboxScreen", "activities.TeapotScreen", "crafting.ForgeScreen",
    "equipment.SalvageScreen",
])
def test_EveryScreenWithTheseKeysUsesTheCursorBackSet(mouse, screen):
    found = 0
    for keys in _Screen(screen).All():
        if any(key in ("r", "t") for key in getattr(keys, "buttons", {})):
            assert isinstance(keys, CursorBackModule.CursorBackKeys)
            found += 1
    assert found > 0
