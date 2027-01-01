from types import SimpleNamespace

import numpy as np
import pytest

from gi_automaton.teleport import Teleportation as TeleportationModule
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.ui_navigation.TrainIcon import ScreenSnapshot, TrainIcon

Teleportation = TeleportationModule.Teleportation
STAR = (0xBA, 0x9B, 0x1E)
BODY = (0x2C, 0x2E, 0x2F)
MAP = (0x30, 0x50, 0x50)
CREAM = (0xDA, 0xE5, 0xED)


@pytest.fixture
def strip(monkeypatch):
    """The icon column at 3440x1440; its rows are drawn into the returned pixels."""
    pixels = np.zeros((721, 17, 4), dtype=np.uint8)
    pixels[:, :, :3] = MAP
    area = SimpleNamespace(GetTopLeftCoords=lambda: [150, 40], GetBottomRightCoords=lambda: [166, 760])
    monkeypatch.setattr(TrainIcon, "STRIP", SimpleNamespace(Require=lambda: area))
    monkeypatch.setattr(ScreenSnapshot, "LiveArea", classmethod(lambda cls, *_area: SimpleNamespace(pixels=pixels)))
    return pixels


@pytest.mark.parametrize("rowsAbove", [0, 1, 7, 8])
def test_TheTrainIsFoundHoweverManyRowsAreAboveIt(strip, rowsAbove):
    y = 64 + (76 * rowsAbove)
    strip[y - 40 - 1:y - 40 + 2, 6:12, :3] = STAR
    strip[y - 40 - 14:y - 40 - 7, 7:11, :3] = CREAM
    strip[y - 40 + 8:y - 40 + 34, :, :3] = BODY
    assert TrainIcon.Find() == [157, y - 1]


def test_WaterInTheStarsColourIsNotTheTrain(strip):
    strip[300:420, :, :3] = STAR
    strip[420:460, :, :3] = BODY
    assert TrainIcon.Find() is None


@pytest.mark.parametrize(("listed", "nation", "expected"), [
    ([True], True, (True, ["map", "arrive"])),
    ([False, True], True, (True, ["map", "nation", "map", "arrive"])),
    ([False, False], True, (False, ["map", "nation", "map"])),
    ([False], False, (False, ["map", "nation"])),
])
def test_SnezhnayaComesFirstOnlyWhenTheMapDoesNotListTheTrain(monkeypatch, listed, nation, expected):
    done = []
    trainPanel = MapNavigation.Teleport.TRAIN_PANEL
    monkeypatch.setattr(TeleportationModule, "Key", SimpleNamespace(Map="m"))
    monkeypatch.setattr(TeleportationModule, "OpenByKey", lambda *_args: done.append("map"))
    monkeypatch.setattr(Teleportation, "_OpenMapOnArrival", staticmethod(lambda: None))
    monkeypatch.setattr(TeleportationModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(TrainIcon, "Wait", lambda _timeout: [156, 140] if listed.pop(0) else None)
    monkeypatch.setattr(Teleportation, "_ClickUntilPanel", staticmethod(lambda spot, panel: (spot == [156, 140]) and (panel is trainPanel)))
    monkeypatch.setattr(Teleportation, "ToNation", staticmethod(lambda _nation: done.append("nation") or nation))
    monkeypatch.setattr(Teleportation, "_ArriveFromPanel", staticmethod(lambda panel: done.append("arrive") or (panel is trainPanel)))
    assert (Teleportation._TeleportToTrain(), done) == expected


@pytest.mark.parametrize(("reached", "expected"), [(True, [322.75]), (False, [])])
def test_TheCharacterIsTurnedOnlyInTheTrain(monkeypatch, reached, expected):
    done = []
    monkeypatch.setattr(Teleportation, "_TeleportToTrain", staticmethod(lambda: reached))
    monkeypatch.setattr(TeleportationModule, "Sleep", done.append)
    monkeypatch.setattr(TeleportationModule.WorldMovement, "Face", done.append)
    assert (Teleportation.ToTrain(), done) == (reached, expected)


def test_ATurningMinimapOnlyFailsATripThatNeedsTheDirection(monkeypatch):
    def Face(_degrees):
        raise RuntimeError("minimap_rotates")

    monkeypatch.setattr(Teleportation, "_TeleportToTrain", staticmethod(lambda: True))
    monkeypatch.setattr(TeleportationModule.WorldMovement, "Face", Face)
    monkeypatch.setattr(TeleportationModule.Logger, "Log", lambda *_args: None)
    assert Teleportation.ToTrain(mustFace=False)
    with pytest.raises(RuntimeError, match="minimap_rotates"):
        Teleportation.ToTrain()


def test_TheMapKeyIsPressedAgainOnlyWhileTheWorldIsUp(monkeypatch):
    done = []
    # dropped, dropped, then the world is gone but the map is not drawn yet, then it is
    worlds, maps = iter([True, True, True, False]), iter([False, False, False, True])

    def isInScreen(screen, delay):
        if screen is MapNavigation.MAP_ICON:
            return next(maps)
        return True if (delay > 1) else next(worlds)

    monkeypatch.setattr(TeleportationModule, "Key", SimpleNamespace(Map="m"))
    monkeypatch.setattr(TeleportationModule, "Sleep", done.append)
    monkeypatch.setattr(TeleportationModule, "SendKey", done.append)
    monkeypatch.setattr(TeleportationModule, "IsInScreen", isInScreen)
    monkeypatch.setattr(TeleportationModule.Logger, "Log", lambda *_args: None)
    Teleportation._OpenMapOnArrival()
    assert done == [1500, "m", "m", "m"]
