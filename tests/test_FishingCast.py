import threading
import time

from gi_automaton.fishing.Cast import (
    AIM_START_S,
    CAST_RETRY_S,
    CAST_SETTLE_S,
    FIRST_CAST_SETTLE_S,
    MAX_FAILED_CASTS,
    AutoCaster,
    CastTuning,
)
from gi_automaton.fishing.Detector import Hud


class FakeMouse:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def Down(self, button: str = "left") -> bool:
        self.calls.append(("down",))
        return True

    def Up(self, button: str = "left") -> None:
        self.calls.append(("up",))

    def Move(self, dx: int, dy: int) -> bool:
        self.calls.append(("move", dx, dy))
        return True


def _Caster(tuning: CastTuning = CastTuning(holdS=0.4, down=100)) -> tuple[AutoCaster, FakeMouse]:
    mouse = FakeMouse()
    return AutoCaster(mouse, threading.Event(), lambda _level, _text: None, tuning), mouse


def test_FirstCastOnlyWaitsForTheHudToSettle():
    caster, _mouse = _Caster()
    assert not caster.Due(Hud.READY, 0.0)
    assert not caster.Due(Hud.READY, FIRST_CAST_SETTLE_S - 0.1)
    assert caster.Due(Hud.READY, FIRST_CAST_SETTLE_S)


def test_AfterAReelTheCastWaitsForTheRodToComeBack():
    caster, _mouse = _Caster()
    caster.Due(Hud.REEL, 0.0)
    assert not caster.Due(Hud.READY, 10.0)
    assert not caster.Due(Hud.READY, 10.0 + FIRST_CAST_SETTLE_S)
    assert caster.Due(Hud.READY, 10.0 + CAST_SETTLE_S)


def test_ACastIsOneEvenPullDownWithinTheHold():
    caster, mouse = _Caster()
    started = time.perf_counter()
    caster.Perform(0.0)
    assert (time.perf_counter() - started) < 1.0
    moves = [call[2] for call in mouse.calls if call[0] == "move"]
    assert sum(moves) == 100
    assert all(move > 0 for move in moves)
    assert all(call[1] == 0 for call in mouse.calls if call[0] == "move")
    assert (mouse.calls[0], mouse.calls[-1]) == (("down",), ("up",))
    assert AIM_START_S < 0.4


def test_AnAimedCastReplacesTheFixedPull():
    casts = []
    aimed = type("Aimed", (), {"Cast": lambda _self, down: casts.append(down)})()
    mouse = FakeMouse()
    caster = AutoCaster(mouse, threading.Event(), lambda _level, _text: None, CastTuning(down=400, aim=True), aimed)
    caster.Perform(0.0)
    assert casts == [400]
    assert mouse.calls == []


def test_LeavingReadyStartsTheBiteWaitAndABiteEndsIt():
    caster, _mouse = _Caster()
    caster.Due(Hud.READY, 0.0)
    caster.Due(Hud.UNKNOWN, 5.0)
    assert caster.baitOutSince == 5.0
    caster.Due(Hud.REEL, 9.0)
    assert caster.baitOutSince is None


def test_GivesUpAfterCastsThatDoNotTake():
    caster, _mouse = _Caster(CastTuning(holdS=0.05, down=0))
    now = 0.0
    caster.Due(Hud.READY, now)
    now += CAST_SETTLE_S
    for _ in range(MAX_FAILED_CASTS):
        assert caster.Due(Hud.READY, now)
        caster.Perform(now)
        now += CAST_RETRY_S
    assert not caster.Due(Hud.READY, now)
    assert caster.gaveUp


def test_LeavingReadyAfterACastClearsFailedCasts():
    caster, _mouse = _Caster(CastTuning(holdS=0.05, down=0))
    caster.Due(Hud.READY, 0.0)
    assert caster.Due(Hud.READY, CAST_SETTLE_S)
    caster.Perform(CAST_SETTLE_S)
    caster.Due(Hud.UNKNOWN, 4.0)
    caster.Due(Hud.READY, 10.0)
    assert caster.Due(Hud.READY, 10.0 + CAST_SETTLE_S)
    assert not caster.gaveUp
