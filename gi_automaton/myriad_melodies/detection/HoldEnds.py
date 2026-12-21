from collections.abc import Callable
from dataclasses import dataclass

from automaton_commons.worker.Capture import Frame
from gi_automaton.myriad_melodies.detection.Detector import NoteKind, Run
from gi_automaton.myriad_melodies.detection.EdgeTrack import REF_STILL_PX, Arrival, ClosestStep, Edge, EdgeTrack


@dataclass(slots=True)
class _Hold:
    holdId: int | None  # None for a hold whose head was gone when tracking started
    end: EdgeTrack | None = None  # top of the topmost purple while the band above it is clear
    endGap: float | None = None


class HoldEnds:
    # A hold ends at the top of its last purple. Per lane, the open hold follows the top of the topmost
    # purple run while nothing purple is above it. Purple coming in above it first is more of the body;
    # once the clear stretch above it is longer than the end gap, that top is the end, followed until it
    # leaves the band and then handed back once as a trailing Arrival.

    def __init__(self, laneCount: int, log: Callable[[str, str], None]) -> None:
        self._laneCount = laneCount
        self._log = log
        self._open: list[_Hold | None] = [None] * laneCount
        self._ending: list[list[_Hold]] = [[] for _ in range(laneCount)]

    def Reset(self) -> None:
        self._open = [None] * self._laneCount
        self._ending = [[] for _ in range(self._laneCount)]

    def IsOpen(self, lane: int) -> bool:
        return self._open[lane] is not None

    def Open(self, lane: int, holdId: int | None) -> None:
        self._open[lane] = _Hold(holdId)

    def UpdateLane(self, lane: int, purple: list[Run], frame: Frame, elapsed: float | None) -> list[Arrival]:
        arrivals = self._FollowEnding(lane, purple, frame, elapsed)
        hold = self._open[lane]
        if hold is not None:
            endingTops = {each.end.position for each in self._ending[lane] if each.end is not None}
            free = [run for run in purple if run.top not in endingTops]
            arrivals += self._FollowOpen(lane, hold, free, frame, elapsed)
        return arrivals

    def _FollowEnding(self, lane: int, purple: list[Run], frame: Frame, elapsed: float | None) -> list[Arrival]:
        scale = frame.geometry.scale
        arrivals: list[Arrival] = []
        kept: list[_Hold] = []
        claimed: set[float] = set()
        for hold in self._ending[lane]:
            tops = [run.top for run in purple if (not run.fromTop) and (run.top not in claimed)]
            top = None if (elapsed is None) else ClosestStep(hold.end, tops, elapsed, scale)
            if top is None:
                arrivals.append(hold.end.Arrival(lane, NoteKind.HOLD, Edge.TRAILING, hold.holdId, hold.endGap))
                continue
            claimed.add(top)
            hold.end.Add(frame.capturedAt, top, REF_STILL_PX * scale)
            kept.append(hold)
        self._ending[lane] = kept
        return arrivals

    def _FollowOpen(
        self, lane: int, hold: _Hold, purple: list[Run], frame: Frame, elapsed: float | None
    ) -> list[Arrival]:
        geometry = frame.geometry
        if not purple:
            self._open[lane] = None
            if hold.end is None:
                if hold.holdId is not None:
                    self._log("WARNING", f"lane {lane + 1}: hold end not seen; its release is left to the timeout")
                return []
            bandHeight = geometry.bandBottomY - geometry.bandTopY
            return [hold.end.Arrival(lane, NoteKind.HOLD, Edge.TRAILING, hold.holdId, bandHeight)]
        topmost = min(purple, key=lambda run: run.top)
        if topmost.fromTop:
            hold.end = None
            return []
        # A top that jumped (more body showed up above it) starts the end over.
        sameTop = (hold.end is not None) and (elapsed is not None) and (
            ClosestStep(hold.end, [topmost.top], elapsed, geometry.scale) is not None
        )
        if not sameTop:
            hold.end = EdgeTrack()
        hold.end.Add(frame.capturedAt, topmost.top, REF_STILL_PX * geometry.scale)
        gap = topmost.top - geometry.bandTopY
        if gap > geometry.holdEndGap:
            hold.endGap = gap
            self._open[lane] = None
            self._ending[lane].append(hold)
        return []
