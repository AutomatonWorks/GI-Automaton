import itertools
from types import SimpleNamespace

import numpy as np
import pytest

from gi_automaton.movement import WorldMovement as WorldMovementModule
from gi_automaton.ui_navigation.MinimapArrow import AngleBetween, MinimapArrow

WorldMovement = WorldMovementModule.WorldMovement
MAP = np.array([0xD7, 0xC3, 0xA0], dtype=np.float32)
ARROW = np.array([0xFF, 0xDC, 0x00], dtype=np.float32)


def _Picture(angle: float, half: int) -> np.ndarray:
    size = (2 * half) + 1
    cover = MinimapArrow._Shape(angle, half / MinimapArrow.HALF_SIZE_QHD, size)[:, :, None]
    return ((MAP * (1 - cover)) + (ARROW * cover)).astype(np.uint8)


@pytest.mark.parametrize("half", [18, 24, 36])
@pytest.mark.parametrize("angle", [0, 45, 141.25, 200, 322.75, 359])
def test_TheArrowIsReadAtEveryHeight(half, angle):
    assert abs(AngleBetween(MinimapArrow.Measure(_Picture(angle, half)), angle)) <= 1


def test_AnIconOverTheArrowDoesNotMatter():
    picture = _Picture(322.75, 24)
    picture[29:, 27:] = 0x30
    assert abs(AngleBetween(MinimapArrow.Measure(picture), 322.75)) <= 1


@pytest.mark.parametrize("color", [0, 0x80, 0xFF])
def test_NoArrowIsNoAngle(color):
    assert MinimapArrow.Measure(np.full((49, 49, 4), color, dtype=np.uint8)) is None


@pytest.fixture
def world(monkeypatch):
    """A character that takes the camera's direction on a tap; speeds is how far each camera move turns of what was asked."""
    state = {"facing": 0.0, "camera": 0.0, "speeds": itertools.repeat(1), "dropped": 0, "taps": 0}

    def moveCamera(counts):
        state["camera"] += (counts / WorldMovement.COUNTS_PER_DEGREE) * next(state["speeds"])

    def tap(*_args):
        state["taps"] += 1
        if state["taps"] > state["dropped"]:
            state["facing"] = state["camera"]

    monkeypatch.setattr(WorldMovementModule, "Key", type("Key", (), {"MoveForward": "w"}))
    monkeypatch.setattr(WorldMovementModule, "MoveCamera", moveCamera)
    monkeypatch.setattr(WorldMovementModule, "SendKey", tap)
    monkeypatch.setattr(WorldMovementModule, "Sleep", lambda _ms: None)
    monkeypatch.setattr(WorldMovementModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(WorldMovement, "ResetCamera", staticmethod(lambda: state.update(camera=state["facing"])))
    monkeypatch.setattr(MinimapArrow, "Read", lambda: state["facing"] % 360)
    return state


# the game drops part of some camera moves; other settings make every one shorter or longer
@pytest.mark.parametrize("speeds", [[1], [0.6], [1.7], [2.5], [0.65, 0.1, 0.97, 0.5], [1.1, 1.7, 0.4]])
@pytest.mark.parametrize("start", [0, 90, 142.75, 143, 250, 322.75])
def test_EveryDirectionEndsInTheSameOne(world, start, speeds):
    world.update(facing=start, speeds=itertools.cycle(speeds))
    assert WorldMovement.Face(322.75)
    assert abs(AngleBetween(world["facing"], 322.75)) <= WorldMovement.FACE_TOLERANCE
    assert world["camera"] % 360 == world["facing"] % 360


def test_ADroppedTapIsRepeated(world):
    world.update(facing=100, dropped=1)
    assert WorldMovement.Face(322.75)


def test_AnArrowThatNeverTurnsIsAnError(world, monkeypatch):
    monkeypatch.setattr(WorldMovementModule, "Locale", SimpleNamespace(Get=str))
    monkeypatch.setattr(MinimapArrow, "Read", lambda: 0.0)
    with pytest.raises(RuntimeError, match="minimap_rotates"):
        WorldMovement.Face(322.75)
    assert world["taps"] == WorldMovement.STUCK_TRIES


def test_NothingIsPressedWithoutAnArrow(world, monkeypatch):
    monkeypatch.setattr(MinimapArrow, "Read", lambda: None)
    assert not WorldMovement.Face(322.75)
    assert world["taps"] == 0
