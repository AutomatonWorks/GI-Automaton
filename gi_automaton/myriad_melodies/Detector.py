from dataclasses import dataclass
from enum import Enum

import numpy as np

from automaton_commons.worker.Capture import Frame

# Note colours as RGB, compared in the BGR order mss delivers.
TAP_RGB = (253, 176, 85)
HOLD_RGB = (165, 138, 255)
TAP_BGR = np.array(TAP_RGB[::-1], dtype=np.int16)
HOLD_BGR = np.array(HOLD_RGB[::-1], dtype=np.int16)
# Mean per-channel distance for a pixel to count as a note colour.
TOLERANCE = 30.0
HOLD_TOLERANCE = 30.0
# A hold's body is drawn see-through over the dark lane: a dark purple far from HOLD_RGB, ~(91, 79, 149) to
# (122, 103, 189) in the 2026-11-17 dumps. Only the hold ends read it; a note's edge is always a solid disc.
BODY_MIN_BLUE = 120
BODY_BLUE_OVER_RED = 35
BODY_RED_OVER_GREEN = 4
BODY_MIN_RED = 60
BODY_MAX_RED = 175


class NoteKind(Enum):
    TAP = "tap"
    HOLD = "hold"


@dataclass(frozen=True, slots=True)
class Run:
    kind: NoteKind
    top: int  # screen y of the first row
    bottom: int  # screen y of the last row: a note's leading edge
    fromTop: bool  # starts on the band's first row, so it may go on above it
    toBottom: bool  # ends on the band's last row, so its leading edge is not in the band

    @property
    def length(self) -> int:
        return (self.bottom - self.top) + 1


def _Patch(frame: Frame, lane: int, yFrom: float, yTo: float) -> np.ndarray | None:
    geometry = frame.geometry
    region = frame.region
    column = geometry.LanePx(lane) - region.left
    height, width = frame.pixels.shape[:2]
    x1 = max(0, column - geometry.patchHalfWidth)
    x2 = min(width, column + geometry.patchHalfWidth)
    y1 = max(0, round(yFrom) - region.top)
    y2 = min(height, round(yTo) - region.top)
    if (x1 >= x2) or (y1 >= y2):
        return None
    return frame.pixels[y1:y2, x1:x2, :3]


def _RowDistances(patch: np.ndarray, colour: np.ndarray) -> np.ndarray:
    return np.abs(patch.astype(np.int16) - colour).mean(axis=2).min(axis=1)


def _Runs(rows: np.ndarray, kind: NoteKind, bandTop: int, mergeGap: int) -> list[Run]:
    hits = np.flatnonzero(rows)
    if hits.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(hits) > (mergeGap + 1))
    starts = hits[np.concatenate(([0], breaks + 1))]
    ends = hits[np.concatenate((breaks, [hits.size - 1]))]
    lastRow = rows.size - 1
    return [
        Run(kind, bandTop + int(start), bandTop + int(end), bool(start == 0), bool(end == lastRow))
        for start, end in zip(starts, ends)
    ]


def _SeeThroughRows(patch: np.ndarray) -> np.ndarray:
    pixels = patch.astype(np.int16)
    blue, green, red = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    body = (
        (blue >= BODY_MIN_BLUE)
        & ((blue - red) >= BODY_BLUE_OVER_RED)
        & ((red - green) >= BODY_RED_OVER_GREEN)
        & (red >= BODY_MIN_RED)
        & (red <= BODY_MAX_RED)
    )
    return body.any(axis=1)


def _NoteRows(patch: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    tapDistance = _RowDistances(patch, TAP_BGR)
    holdDistance = _RowDistances(patch, HOLD_BGR)
    tapRows = (tapDistance < TOLERANCE) & (tapDistance < holdDistance)
    holdRows = (holdDistance < HOLD_TOLERANCE) & ~tapRows
    return tapRows, holdRows


def _BandPatch(frame: Frame, lane: int) -> tuple[int, np.ndarray | None]:
    geometry = frame.geometry
    bandTop = round(geometry.bandTopY)
    return bandTop, _Patch(frame, lane, bandTop, round(geometry.bandBottomY) + 1)


def BandRuns(frame: Frame, lane: int) -> list[Run]:
    bandTop, patch = _BandPatch(frame, lane)
    if patch is None:
        return []
    tapRows, holdRows = _NoteRows(patch)
    mergeGap = frame.geometry.runMergeGap
    return _Runs(tapRows, NoteKind.TAP, bandTop, mergeGap) + _Runs(holdRows, NoteKind.HOLD, bandTop, mergeGap)


def PurpleRuns(frame: Frame, lane: int) -> list[Run]:
    # Hold purple, solid or see-through body, for following where a hold ends.
    bandTop, patch = _BandPatch(frame, lane)
    if patch is None:
        return []
    tapRows, holdRows = _NoteRows(patch)
    purpleRows = holdRows | (_SeeThroughRows(patch) & ~tapRows)
    return _Runs(purpleRows, NoteKind.HOLD, bandTop, frame.geometry.runMergeGap)

