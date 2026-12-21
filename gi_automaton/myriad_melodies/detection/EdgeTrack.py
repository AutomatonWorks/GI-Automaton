from dataclasses import dataclass, field
from enum import Enum

from gi_automaton.myriad_melodies.detection.Detector import NoteKind

# Reference px/s; the 3x fall speed is ~1980, so this leaves headroom for a faster setting.
REF_MAX_SPEED = 3000.0
REF_EDGE_JITTER = 3.0
REF_STILL_PX = 2.0
# Countdown after a resume: an edge that sits this long is frozen, and its samples say nothing of the speed.
STILL_S = 0.1


class Edge(Enum):
    LEADING = "leading"  # a disc's bottom row: the note arriving
    TRAILING = "trailing"  # the top row of a hold's last purple: the hold ending


@dataclass(frozen=True, slots=True)
class Arrival:
    lane: int
    kind: NoteKind
    edge: Edge
    samples: tuple[tuple[float, float], ...]  # (capturedAt, edge screen y)
    lengths: tuple[int, ...]  # run lengths while the whole disc was inside the band
    moved: bool
    frames: int  # frames it was seen in, counting any dropped while it sat still
    holdId: int | None  # pairs a hold's press with its release
    endGap: float | None  # clear px above a hold's end when the end was confirmed


@dataclass(slots=True)
class EdgeTrack:
    samples: list[tuple[float, float]] = field(default_factory=list)
    lengths: list[int] = field(default_factory=list)
    moved: bool = False
    frozen: bool = False
    frames: int = 0

    @property
    def position(self) -> float:
        return self.samples[-1][1]

    def Add(self, capturedAt: float, position: float, stillPx: float) -> None:
        if self.samples and not self.moved:
            firstAt, firstPosition = self.samples[0]
            if abs(position - firstPosition) > stillPx:
                self.moved = True
                if self.frozen:
                    self.samples.clear()
            elif (capturedAt - firstAt) > STILL_S:
                self.frozen = True
                self.samples.clear()
        self.frames += 1
        self.samples.append((capturedAt, position))

    def SpeedEstimate(self) -> float | None:
        if (not self.moved) or (len(self.samples) < 2):
            return None
        (firstAt, firstPosition), (lastAt, lastPosition) = self.samples[0], self.samples[-1]
        return (lastPosition - firstPosition) / (lastAt - firstAt)

    def Arrival(self, lane: int, kind: NoteKind, edge: Edge, holdId: int | None, endGap: float | None) -> Arrival:
        samples = tuple(self.samples)
        return Arrival(lane, kind, edge, samples, tuple(self.lengths), self.moved, self.frames, holdId, endGap)


def ClosestStep(track: EdgeTrack, positions: list[float], elapsed: float, scale: float) -> float | None:
    # Any step a note can make goes; the expected one only picks among several, so a poor early
    # speed estimate (repeated game frames) cannot lose the note.
    jitter = REF_EDGE_JITTER * scale
    low = track.position - jitter
    high = track.position + (REF_MAX_SPEED * scale * elapsed) + jitter
    candidates = [position for position in positions if low <= position <= high]
    if not candidates:
        return None
    speed = track.SpeedEstimate()
    expected = track.position + ((speed * elapsed) if (speed is not None) else 0.0)
    return min(candidates, key=lambda position: abs(position - expected))
