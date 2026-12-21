from types import SimpleNamespace

import numpy as np

from gi_automaton.fishing.aim.AimSteer import Steerer
from gi_automaton.fishing.aim.AimTracks import LEAD_PX

LANDING_START = np.array([441.0, 100.0])


class HeldMouse:
    # Holds left click from the start, as the caller does before the first tick; counts every move.

    def __init__(self) -> None:
        self.held = True
        self.total = np.zeros(2)

    def Up(self, button: str = "left") -> None:
        self.held = False

    def IsHeld(self, button: str = "left") -> bool:
        return self.held

    def Move(self, dx: int, dy: int) -> bool:
        self.total += (dx, dy)
        return True


class Game:
    # Rates as measured in the game: mouse y tilts the camera and moves the ring almost alike (water -0.2, ring
    # -0.135 px per count), so the aim moves only ~0.065 px per count up and down.
    # The water shifts by water @ counts; the ring eases towards its new height like the game's cast distance does,
    # and every ninth frame reads 32 px off (a bubble merging with the arc).

    EASE = 0.35

    def __init__(self, mouse: HeldMouse, water, ring, fishOffset, offWater=None, fishSeen=True) -> None:
        self.mouse = mouse
        self.water = np.array(water)
        self.ring = np.array(ring)
        self.fishStart = LANDING_START + np.array(fishOffset)
        self.offWater = offWater
        self.fishSeen = fishSeen
        self.rng = np.random.default_rng(3)
        self.lastTotal = np.zeros(2)
        self.eased = np.zeros(2)
        self.track = SimpleNamespace(ident=7, x=0.0, y=0.0, confirmed=True, LeadPoint=lambda: None)
        self.tracker = SimpleNamespace(landing=None, tracks=[], cameraShift=(0.0, 0.0))
        self.landings: list = []

    def Frame(self, index: int):
        moved = self.mouse.total - self.lastTotal
        self.lastTotal = self.mouse.total.copy()
        flow = np.array([0.9, -0.2])
        self.tracker.cameraShift = tuple((self.water @ moved) + self.rng.normal(0, 0.2, 2) + flow)
        self.eased += self.EASE * (self.mouse.total - self.eased)
        landing = LANDING_START + (self.ring @ self.eased) + self.rng.normal(0, 0.4, 2)
        landing[0] = LANDING_START[0]
        if (index % 9) == 4:
            landing[1] += 32.0
        off = (self.offWater is not None) and self.offWater(self.mouse.total)
        self.tracker.landing = None if off else tuple(landing)
        self.landings.append(self.tracker.landing)
        position = self.fishStart + (self.water @ self.mouse.total) + np.array([0.1 * index, 0.05 * index])
        self.track.x, self.track.y = position + self.rng.normal(0, 1.0, 2)
        self.track.ident = 7 + (index // 15)
        self.tracker.tracks = [self.track] if self.fishSeen else []
        return self.tracker


def _Run(game: Game, frames: int = 150, logs: list | None = None) -> Steerer:
    steerer = Steerer(game.mouse, lambda _level, text: (logs.append(text) if (logs is not None) else None))
    steerer.Start(0.0)
    for index in range(frames):
        steerer.Tick(game.Frame(index), index * 0.1)
        if steerer.finished:
            break
    return steerer


# How far from the fish the ring ended: a lead away, never on top of it
def _RingToFish(game: Game) -> float:
    ring = LANDING_START + (game.ring @ game.mouse.total)
    fish = game.fishStart + (game.water @ game.mouse.total)
    return float(np.hypot(*(fish - ring)))


def test_CastsALeadShortOfTheFishNeverOnIt():
    mouse = HeldMouse()
    game = Game(mouse, water=[[-0.41, 0.0], [-0.04, -0.2]], ring=[[0.0, 0.0], [0.0, -0.135]], fishOffset=(40, -40))
    steerer = _Run(game)
    assert steerer.finished and (not mouse.held)
    assert "on target" in steerer.status
    assert abs(_RingToFish(game) - LEAD_PX) < 10.0


def test_SteersASlowCameraAsWell():
    mouse = HeldMouse()
    game = Game(mouse, water=[[-0.08, 0.0], [0.0, -0.02]], ring=[[0.0, 0.0], [0.0, 0.05]], fishOffset=(15, -8))
    steerer = _Run(game)
    assert "on target" in steerer.status
    assert abs(_RingToFish(game) - LEAD_PX) < 10.0


def _EdgeGame(mouse, fishOffset):
    return Game(mouse, water=[[-0.41, 0.0], [-0.04, -0.2]], ring=[[0.0, 0.0], [0.0, -0.135]], fishOffset=fishOffset,
                offWater=lambda total: total[1] > 300)


def test_ACastNearTheWaterEdgeStaysOnTheWater():
    mouse = HeldMouse()
    steerer = _Run(_EdgeGame(mouse, (20, 0)))
    assert steerer.finished
    assert (not mouse.held) and (not steerer.fallBack)
    assert 200 < mouse.total[1] <= 300
    assert "on target" in steerer.status


def test_AFishPastTheWaterEdgeFallsBackToTheStartingAimUncast():
    mouse = HeldMouse()
    steerer = _Run(_EdgeGame(mouse, (20, 60)))
    assert steerer.finished
    assert steerer.fallBack
    assert mouse.held
    assert not mouse.total.any()


def test_NoFishLeavesTheCastToTheCallerFromTheStartingAim():
    mouse = HeldMouse()
    game = Game(mouse, water=[[-0.41, 0.0], [-0.04, -0.2]], ring=[[0.0, 0.0], [0.0, -0.135]], fishOffset=(40, -40),
                fishSeen=False)
    steerer = _Run(game)
    assert steerer.fallBack
    assert mouse.held
    assert not mouse.total.any()


def test_SticksToOneFishWhileItsTrackFlickers():
    mouse = HeldMouse()
    game = Game(mouse, water=[[-0.41, 0.0], [-0.04, -0.2]], ring=[[0.0, 0.0], [0.0, -0.135]], fishOffset=(40, -40))
    logs: list = []
    _Run(game, logs=logs)
    assert sum(1 for line in logs if "aiming at fish" in line) == 1
    assert not any("now aiming at" in line for line in logs)
