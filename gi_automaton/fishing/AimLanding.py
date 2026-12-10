"""Where the cast would land: the landing ring."""

# While aiming, the game keeps the landing ring at a fixed horizontal spot on screen (LANDING_X of the width, measured
# on day and night recordings) and turns the camera instead; only its height changes with the cast distance. The
# arc's falling branch drops straight into it there, so the landing is the bottom of the longest near-white vertical
# run in that column. Other white bits in the column (the character, glints) are shorter or detached from it. Out of
# bounds the ring turns red and is not found.

import cv2
import numpy as np

# Fraction of the frame width, and the half width of the column searched around it
LANDING_X = 0.513
COLUMN_HALF_WIDTH = 0.012
# The arc and the ring are near-white; fish and water are saturated
WHITE_HSV_LOW = (0, 0, 200)
WHITE_HSV_HIGH = (180, 45, 255)
# The falling branch is a run of white this tall at least, which a stray glint is not
MIN_DROP_PX = 8
# Rows without white inside a run that still count as the same run (the arc is dashed in places)
MAX_GAP_PX = 3


def FindLanding(frame: np.ndarray) -> tuple[float, float] | None:
    """The landing point in frame pixels, or None when no aiming arc is on screen."""
    width = frame.shape[1]
    left = int((LANDING_X - COLUMN_HALF_WIDTH) * width)
    right = int((LANDING_X + COLUMN_HALF_WIDTH) * width) + 1
    hsv = cv2.cvtColor(np.ascontiguousarray(frame[:, left:right]), cv2.COLOR_BGR2HSV)
    whiteRows = np.nonzero(cv2.inRange(hsv, np.array(WHITE_HSV_LOW), np.array(WHITE_HSV_HIGH)).any(axis=1))[0]
    run = _LongestRun(whiteRows)
    if run is None:
        return None
    return LANDING_X * width, float(run[1])


def _LongestRun(rows: np.ndarray) -> tuple[int, int] | None:
    if rows.size == 0:
        return None
    breaks = np.nonzero(np.diff(rows) > (MAX_GAP_PX + 1))[0]
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [rows.size - 1]))
    lengths = rows[ends] - rows[starts]
    best = int(np.argmax(lengths))
    if lengths[best] < MIN_DROP_PX:
        return None
    return int(rows[starts[best]]), int(rows[ends[best]])
