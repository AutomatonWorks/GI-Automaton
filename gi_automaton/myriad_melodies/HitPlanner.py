import math
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from statistics import median

from gi_automaton.myriad_melodies.detection.Detector import NoteKind
from gi_automaton.myriad_melodies.detection.EdgeTrack import REF_MAX_SPEED, Arrival, Edge
from gi_automaton.myriad_melodies.detection.Geometry import Geometry

# Fewer samples than this and the song's speed is trusted over the note's own fit.
MIN_FIT_SAMPLES = 4
# Reference px/s; the 0.75x fall speed is ~490.
REF_MIN_SPEED = 150.0
SPEED_HISTORY = 9
RADIUS_HISTORY = 9
# Disc radius until a disc has been measured: the normal note size (big is 47.6, small 30.4).
REF_DEFAULT_RADIUS = 38.25
# A hold head's run is a few px longer than a tap's; each kind falls back on the other's measure.
RADIUS_FALLBACK = {NoteKind.TAP: NoteKind.HOLD, NoteKind.HOLD: NoteKind.TAP}
REPORT_CHANGE = 0.05


@dataclass(frozen=True, slots=True)
class LineFit:
    speed: float  # px/s
    residual: float  # RMS px


@dataclass(frozen=True, slots=True)
class _Speed:
    value: float
    source: str
    fit: LineFit | None


def FitLine(samples: tuple[tuple[float, float], ...]) -> LineFit:
    count = len(samples)
    meanT = sum(t for t, _ in samples) / count
    meanY = sum(y for _, y in samples) / count
    spread = sum((t - meanT) ** 2 for t, _ in samples)
    speed = sum((t - meanT) * (y - meanY) for t, y in samples) / spread
    squares = sum(((y - meanY) - (speed * (t - meanT))) ** 2 for t, y in samples)
    return LineFit(speed, math.sqrt(squares / count))


def _EdgeAt(samples: tuple[tuple[float, float], ...], speed: float, at: float) -> float:
    # The line through the samples' centroid with this slope, read at one instant.
    return sum(y + (speed * (at - t)) for t, y in samples) / len(samples)


class HitPlanner:
    # Turns an Arrival into the moment the disc centre meets the hit line: a press for a leading edge,
    # a hold's release for a trailing one. Learns the song's speed and disc radius from the notes it sees.

    def __init__(self, hitOffsetS: float, log: Callable[[str, str], None]) -> None:
        self._hitOffsetS = hitOffsetS
        self._log = log
        self._speeds: deque[float] = deque(maxlen=SPEED_HISTORY)
        self._lengths: dict[NoteKind, deque[float]] = {kind: deque(maxlen=RADIUS_HISTORY) for kind in NoteKind}
        self._reported: tuple[float, ...] | None = None
        self._holdPresses: dict[int, float] = {}

    def Reset(self) -> None:
        self._speeds.clear()
        for lengths in self._lengths.values():
            lengths.clear()
        self._reported = None
        self._holdPresses.clear()

    def Plan(self, arrival: Arrival, geometry: Geometry, now: float) -> float | None:
        trailing = arrival.edge is Edge.TRAILING
        if trailing and (arrival.holdId not in self._holdPresses):
            self._log("VERBOSE", f"lane {arrival.lane + 1}: end of a hold that was not pressed; ignored")
            return None
        speed = self._ChooseSpeed(arrival, geometry)
        if speed is None:
            return None
        if arrival.lengths:
            self._lengths[arrival.kind].append(median(arrival.lengths))
        lastAt = arrival.samples[-1][0]
        edge = _EdgeAt(arrival.samples, speed.value, lastAt)
        radius = self._Radius(arrival.kind, geometry)
        # The disc centre is a radius above a leading edge and below a trailing one.
        target = (geometry.hitY - radius) if trailing else (geometry.hitY + radius)
        due = lastAt + ((target - edge) / speed.value) + self._hitOffsetS
        leadMs = (due - now) * 1000
        if trailing:
            pressedAt = self._holdPresses.pop(arrival.holdId)
            self._LogRelease(arrival, geometry, speed, (due - pressedAt) * 1000, leadMs)
        else:
            if arrival.holdId is not None:
                self._holdPresses[arrival.holdId] = due
            self._LogPress(arrival, geometry, speed, leadMs)
        self._ReportSong(geometry)
        return due

    def _ChooseSpeed(self, arrival: Arrival, geometry: Geometry) -> _Speed | None:
        what = self._Describe(arrival)
        samples = arrival.samples
        if arrival.frames == 1:
            self._log("WARNING", f"{what} seen in one frame only; not planned")
            return None
        if not arrival.moved:
            self._log("VERBOSE", f"{what}: colour that never moved; ignored")
            return None
        # A note that started moving just before it left the band may have a single sample.
        fit = FitLine(samples) if (len(samples) >= 2) else None
        plausible = (fit is not None) and (
            (REF_MIN_SPEED * geometry.scale) <= fit.speed <= (REF_MAX_SPEED * geometry.scale)
        )
        if len(samples) >= MIN_FIT_SAMPLES:
            if not plausible:
                self._log("VERBOSE", f"{what} moving at {fit.speed:.0f} px/s; ignored")
                return None
            self._speeds.append(fit.speed)
            return _Speed(fit.speed, "own fit", fit)
        if self._speeds:
            return _Speed(median(self._speeds), "song", fit)
        if plausible:
            return _Speed(fit.speed, "own fit", fit)
        self._log("WARNING", f"{what}: {len(samples)} samples, no usable speed yet; not planned")
        return None

    def _Radius(self, kind: NoteKind, geometry: Geometry) -> float:
        for measured in (kind, RADIUS_FALLBACK[kind]):
            if self._lengths[measured]:
                return median(self._lengths[measured]) / 2
        return REF_DEFAULT_RADIUS * geometry.scale

    @staticmethod
    def _Describe(arrival: Arrival) -> str:
        what = "hold end" if (arrival.edge is Edge.TRAILING) else arrival.kind.value
        return f"lane {arrival.lane + 1} {what}"

    @staticmethod
    def _FitText(arrival: Arrival, speed: _Speed) -> str:
        fit = speed.fit
        fitted = "n/a" if (fit is None) else f"{fit.speed:.0f} px/s residual {fit.residual:.2f} px"
        return f"{len(arrival.samples)} samples, fit {fitted}, using {speed.value:.0f} px/s ({speed.source})"

    def _LogPress(self, arrival: Arrival, geometry: Geometry, speed: _Speed, leadMs: float) -> None:
        edgeY = arrival.samples[-1][1] - geometry.client.top
        what = self._Describe(arrival)
        self._log("VERBOSE", f"{what}: {self._FitText(arrival, speed)}, edge y {edgeY:.0f}, lead {leadMs:.0f} ms")
        if leadMs < 0:
            self._log("WARNING", f"{what} planned {-leadMs:.0f} ms after its hit time")

    def _LogRelease(
        self, arrival: Arrival, geometry: Geometry, speed: _Speed, lengthMs: float, leadMs: float
    ) -> None:
        edgeY = arrival.samples[-1][1] - geometry.client.top
        what = self._Describe(arrival)
        self._log(
            "VERBOSE",
            f"{what}: {self._FitText(arrival, speed)}, clear gap {arrival.endGap:.0f} px, edge y {edgeY:.0f}, "
            f"hold {lengthMs:.0f} ms, release lead {leadMs:.0f} ms",
        )
        if leadMs < 0:
            self._log("WARNING", f"{what}: release planned {-leadMs:.0f} ms after its time")

    def _ReportSong(self, geometry: Geometry) -> None:
        if not self._speeds:
            return
        speed = median(self._speeds)
        tap = self._Radius(NoteKind.TAP, geometry)
        hold = self._Radius(NoteKind.HOLD, geometry)
        current = (speed, tap, hold)
        if (self._reported is not None) and not any(
            abs(now - before) > (REPORT_CHANGE * before) for now, before in zip(current, self._reported)
        ):
            return
        self._reported = current
        measured = "" if any(self._lengths.values()) else " (default, no disc measured yet)"
        self._log("INFO", f"song speed {speed:.0f} px/s, disc radius tap {tap:.1f} px, hold {hold:.1f} px{measured}")
