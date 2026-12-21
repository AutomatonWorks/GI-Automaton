import threading
import time
from dataclasses import dataclass

import numpy as np

from automaton_commons.worker.Capture import Frame
from automaton_commons.worker.Region import Region
from gi_automaton.myriad_melodies.detection.Detector import HOLD_RGB, TAP_RGB
from gi_automaton.myriad_melodies.detection.Geometry import ComputeGeometry, Geometry
from gi_automaton.myriad_melodies.Options import Options

GEOMETRY = ComputeGeometry(Region(0, 0, 1920, 1080))
FRAME_INTERVAL_S = 0.008
# Radii of the tap run along the lane centre, measured at 3440x1440 and brought to the 1080p canvas.
BIG_RADIUS = 47.6
NORMAL_RADIUS = 38.25
SMALL_RADIUS = 30.4
# Dark ring between a hold disc and its body.
RING_GAP = 15
# A see-through hold body over the dark lane (lane 3 at 2560x1080, frame dump of 2026-11-17).
SEE_THROUGH_BODY_RGB = (91, 79, 149)

Span = tuple[int, float, float, tuple[int, int, int]]


@dataclass(frozen=True)
class FakeNote:
    lane: int
    hitAt: float  # perf_counter when the disc centre is on the hit line
    speed: float = 1000.0  # px/s
    radius: float = BIG_RADIUS
    holdLength: float = 0.0  # head centre to tail centre; 0 is a tap
    bodyGap: tuple[float, float] | None = None  # a stretch of body that does not read as purple, above the head
    ringGap: float = RING_GAP  # 0 is a solid hold: head, body and tail read as one run
    bodyRgb: tuple[int, int, int] = HOLD_RGB

    def Spans(self, at: float) -> list[Span]:
        centre = GEOMETRY.hitY - (self.speed * (self.hitAt - at))
        radius = self.radius
        if self.holdLength == 0:
            return [(self.lane, centre - radius, centre + radius, TAP_RGB)]
        tail = centre - self.holdLength
        spans = [
            (self.lane, centre - radius, centre + radius, HOLD_RGB),
            (self.lane, tail - radius, tail + radius, HOLD_RGB),
        ]
        bodyTop, bodyBottom = tail + radius + self.ringGap, centre - radius - self.ringGap
        if self.bodyGap is None:
            return spans + [(self.lane, bodyTop, bodyBottom, self.bodyRgb)]
        gapLow, gapHigh = self.bodyGap
        return spans + [
            (self.lane, centre - gapLow, bodyBottom, self.bodyRgb),
            (self.lane, bodyTop, centre - gapHigh, self.bodyRgb),
        ]


class FakeKeys:
    def __init__(self, focused: bool = True) -> None:
        self.focused = focused
        self.events: list[tuple[str, int]] = []
        self.downTimes: list[tuple[int, float]] = []
        self.upTimes: list[tuple[int, float]] = []
        self._held: set[int] = set()
        self._lock = threading.Lock()

    def Down(self, lane: int) -> bool:
        if not self.EnsureFocus():
            return False
        with self._lock:
            self.events.append(("down", lane))
            self.downTimes.append((lane, time.perf_counter()))
            self._held.add(lane)
        return True

    def Up(self, lane: int) -> None:
        with self._lock:
            if lane in self._held:
                self._held.discard(lane)
                self.events.append(("up", lane))
                self.upTimes.append((lane, time.perf_counter()))

    def IsHeld(self, lane: int) -> bool:
        with self._lock:
            return lane in self._held

    def EnsureFocus(self) -> bool:
        if not self.focused:
            self.ReleaseAll()
        return self.focused

    def ReleaseAll(self) -> None:
        with self._lock:
            for lane in sorted(self._held):
                self.events.append(("up", lane))
            self._held.clear()

    def Held(self) -> set[int]:
        with self._lock:
            return set(self._held)


class FakeCapture:
    # Renders the scene at the moment a frame is asked for, the way a grab would see it.

    def __init__(self) -> None:
        self.notes: list[FakeNote] = []
        self.still: list[Span] = []
        self.active = False

    def Start(self) -> None:
        pass

    def Stop(self) -> None:
        pass

    def SetActive(self, active: bool) -> None:
        self.active = active

    def SetGeometry(self, geometry: Geometry) -> None:
        pass

    def NextFrame(self, previous: Frame | None, timeout: float) -> Frame | None:
        time.sleep(FRAME_INTERVAL_S)
        return self._Render() if self.active else None

    def _Render(self) -> Frame:
        at = time.perf_counter()
        spans = list(self.still)
        for note in self.notes:
            spans += note.Spans(at)
        return MakeFrame(spans, capturedAt=at)


def MakeFrame(spans: list[Span], geometry: Geometry = GEOMETRY, capturedAt: float = 0.0) -> Frame:
    region = geometry.CaptureRegion()
    pixels = np.zeros((region.height, region.width, 4), dtype=np.uint8)
    for lane, yFrom, yTo, rgb in spans:
        x = geometry.LanePx(lane) - region.left
        y1 = min(region.height, max(0, round(yFrom) - region.top))
        y2 = min(region.height, max(0, round(yTo) - region.top))
        pixels[y1:y2, (x - 3):(x + 3), :3] = rgb[::-1]
    return Frame(pixels, region, geometry, capturedAt)


def MakeOptions(**overrides) -> Options:
    values = {
        "gameHwnd": 1,
        "keys": (16, 31, 32, 36, 37, 38),
        "hitOffsetMs": 0,
        "tapMs": 5,
        "holdTimeoutMs": 30000,
        "calibratePng": None,
        "frameDumpDir": None,
        "misses": 0,
        "missesExtra": 0,
    }
    values.update(overrides)
    return Options(**values)


def WaitFor(predicate, timeout: float = 2.0) -> bool:
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()
