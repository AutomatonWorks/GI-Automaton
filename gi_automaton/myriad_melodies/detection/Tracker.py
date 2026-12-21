from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from automaton_commons.worker.Capture import Frame
from gi_automaton.myriad_melodies.detection.Detector import BandRuns, NoteKind, PurpleRuns, Run
from gi_automaton.myriad_melodies.detection.EdgeTrack import (
    REF_EDGE_JITTER,
    REF_MAX_SPEED,
    REF_STILL_PX,
    Arrival,
    ClosestStep,
    Edge,
    EdgeTrack,
)
from gi_automaton.myriad_melodies.detection.HoldEnds import HoldEnds

# A grab identical to the last one this soon after it is the game showing the same frame again (it may draw
# at 30 fps); its later timestamp would only drag the fits late. Longer is a pause, which the freeze rule sees.
REPEATED_FRAME_S = 0.05


@dataclass(slots=True)
class _Note:
    kind: NoteKind
    track: EdgeTrack = field(default_factory=EdgeTrack)
    # False for a hold's body or tail disc: followed so it is not seen arriving again, never pressed.
    isNote: bool = True
    holdId: int | None = None


class NoteTracker:
    # Follows each note's leading edge down the band; a note whose edge is gone from the band
    # (normally past its bottom) is handed back once as an Arrival. Hold ends come from HoldEnds.

    def __init__(self, laneCount: int, log: Callable[[str, str], None]) -> None:
        self._laneCount = laneCount
        self._log = log
        self._holds = HoldEnds(laneCount, log)
        self._notes: list[list[_Note]] = [[] for _ in range(laneCount)]
        self._lastAt: float | None = None
        self._lastPixels: np.ndarray | None = None
        self._nextHoldId = 0

    def Reset(self) -> None:
        self._notes = [[] for _ in range(self._laneCount)]
        self._lastAt = None
        self._lastPixels = None
        self._holds.Reset()

    def Update(self, frame: Frame) -> list[Arrival]:
        elapsed = None if (self._lastAt is None) else (frame.capturedAt - self._lastAt)
        repeated = (self._lastPixels is not None) and np.array_equal(frame.pixels, self._lastPixels)
        if repeated and (elapsed < REPEATED_FRAME_S):
            return []
        self._lastAt = frame.capturedAt
        self._lastPixels = frame.pixels
        arrivals: list[Arrival] = []
        for lane in range(self._laneCount):
            runs = BandRuns(frame, lane)
            arrivals += self._holds.UpdateLane(lane, PurpleRuns(frame, lane), frame, elapsed)
            arrivals += self._UpdateLane(lane, runs, frame, elapsed)
        return arrivals

    def _UpdateLane(self, lane: int, runs: list[Run], frame: Frame, elapsed: float | None) -> list[Arrival]:
        scale = frame.geometry.scale
        unclaimed = [run for run in runs if not run.toBottom]
        kept: list[_Note] = []
        arrivals: list[Arrival] = []
        for note in sorted(self._notes[lane], key=lambda each: each.track.position, reverse=True):
            edges = [run.bottom for run in unclaimed if run.kind is note.kind]
            edge = None if (elapsed is None) else ClosestStep(note.track, edges, elapsed, scale)
            if edge is None:
                if note.isNote:
                    self._ReportLostInside(lane, note, runs, frame, elapsed)
                    arrivals.append(note.track.Arrival(lane, note.kind, Edge.LEADING, note.holdId, None))
                continue
            run = next(each for each in unclaimed if (each.kind is note.kind) and (each.bottom == edge))
            unclaimed.remove(run)
            self._Record(note.track, frame, run)
            kept.append(note)
        self._notes[lane] = kept + self._NewNotes(lane, unclaimed, runs, frame, elapsed)
        pastHead = any((run.kind is NoteKind.HOLD) and run.toBottom for run in runs)
        if (elapsed is None) and pastHead and not self._holds.IsOpen(lane):
            # A hold whose head already left the band: its end is followed so its tail is not a new head.
            self._holds.Open(lane, None)
        return arrivals

    @staticmethod
    def _Record(track: EdgeTrack, frame: Frame, run: Run) -> None:
        track.Add(frame.capturedAt, run.bottom, REF_STILL_PX * frame.geometry.scale)
        if not (run.fromTop or run.toBottom):
            track.lengths.append(run.length)

    def _NewNotes(
        self, lane: int, unclaimed: list[Run], runs: list[Run], frame: Frame, elapsed: float | None
    ) -> list[_Note]:
        started: list[_Note] = []
        # Lowest first, so a hold head is taken before the purple above it.
        for run in sorted(unclaimed, key=lambda each: each.bottom, reverse=True):
            if not self._Entering(run, frame, elapsed):
                continue
            note = _Note(run.kind)
            self._Record(note.track, frame, run)
            if run.kind is NoteKind.HOLD:
                self._StartHold(lane, note, run, runs, frame, elapsed)
            started.append(note)
        return started

    def _StartHold(
        self, lane: int, note: _Note, run: Run, runs: list[Run], frame: Frame, elapsed: float | None
    ) -> None:
        # While a hold's end is not confirmed, purple coming in is its body. On a first frame there is no
        # history: a head is the lowest purple of its hold, so purple below a run makes it body or tail.
        purpleBelow = any((other.kind is NoteKind.HOLD) and (other.bottom > run.bottom) for other in runs)
        if self._holds.IsOpen(lane) or ((elapsed is None) and purpleBelow):
            note.isNote = False
            edgeY = run.bottom - frame.geometry.client.top
            self._log("VERBOSE", f"lane {lane + 1}: purple edge at y {edgeY} taken as the open hold's body/tail")
            return
        note.holdId = self._nextHoldId
        self._nextHoldId += 1
        self._holds.Open(lane, note.holdId)

    @staticmethod
    def _Entering(run: Run, frame: Frame, elapsed: float | None) -> bool:
        # On a first frame everything is new; later, a note's edge was above the band on the previous frame.
        if elapsed is None:
            return True
        geometry = frame.geometry
        reach = (REF_MAX_SPEED * elapsed) + REF_EDGE_JITTER
        return run.bottom <= (geometry.bandTopY + (reach * geometry.scale))

    def _ReportLostInside(
        self, lane: int, note: _Note, runs: list[Run], frame: Frame, elapsed: float | None
    ) -> None:
        geometry = frame.geometry
        speed = note.track.SpeedEstimate()
        expected = note.track.position + (0.0 if ((speed is None) or (elapsed is None)) else (speed * elapsed))
        if expected >= geometry.bandBottomY:
            return
        top = geometry.client.top
        seen = " ".join(f"{run.kind.value} {run.top - top}-{run.bottom - top}" for run in runs) or "nothing"
        self._log(
            "VERBOSE",
            f"lane {lane + 1} {note.kind.value}: edge lost inside the band at y {note.track.position - top:.0f} "
            f"after {len(note.track.samples)} samples; the lane then had: {seen}",
        )
