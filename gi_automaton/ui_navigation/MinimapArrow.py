import math

import cv2
import numpy as np

from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.resolution.OffsetDef import OffsetDef
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from yorha.vision.Capture import ScreenSnapshot


def AngleBetween(start: float, end: float) -> float:
    """Degrees from start to end the short way round, clockwise positive."""
    return ((end - start + 180) % 360) - 180


class MinimapArrow:
    """The cyan arrow in the middle of the minimap: where the character faces, in degrees clockwise from north."""

    # Its outline at QHD when it points north, around the point it turns on
    OUTLINE = np.array([
        [0, -17.02], [15.8, 12.35], [5.69, 10.62], [0.81, 15.25], [-0.81, 15.25], [-5.69, 10.62], [-15.8, 12.35],
    ])
    # That point is this far from the middle of CENTER's pixel at QHD
    PIVOT = np.array([-0.56, -0.12])
    # The arrow reaches this far at QHD; right behind it the train icon has a similar blue
    REACH = 21
    # Half the side of the captured square
    HALF_SIZE = OffsetDef({Resolution.FHD: 18, Resolution.QHD: 24})
    HALF_SIZE_QHD = 24
    SUPERSAMPLE = 8
    COARSE_STEP = 5
    FINE_STEP = 0.25
    # Mean squared difference to the outline: 0.02 with the arrow there
    MAX_ERROR = 0.08
    # Share of its circle that no icon may cover
    MIN_KNOWN = 0.5

    CENTER = PixelDef("", Position.L, AspectRatio.U, "MinimapArrow.CENTER", {
        Resolution.FHD: [240, 125, Offset.NONE],
        Resolution.QHD: [320, 166, Offset.NONE],
    })

    @classmethod
    def Read(cls) -> float | None:
        x, y = (int(value) for value in cls.CENTER.Require().GetCoords())
        half = int(cls.HALF_SIZE.Get())
        try:
            snapshot = ScreenSnapshot.LiveArea(x - half, y - half, x + half, y + half)
        except OSError:  # no capture, a locked screen for one
            return None
        return cls.Measure(snapshot.pixels)

    @classmethod
    def Measure(cls, pixels: np.ndarray) -> float | None:
        bgr = pixels[:, :, :3].astype(np.float32)
        size = bgr.shape[0]
        scale = (size - 1) / (2 * cls.HALF_SIZE_QHD)
        # The arrow has no red at all, the map's blues have plenty
        seen = np.clip((bgr[:, :, 0] - bgr[:, :, 2] - 90) / 110, 0, 1)
        rows, columns = np.indices(seen.shape) - (size // 2)
        inReach = np.hypot(rows, columns) <= (cls.REACH * scale)
        # Map icons drawn over the arrow are near black and white
        known = inReach & (bgr.max(axis=2) > 90) & (bgr.min(axis=2) < 235)
        if known.sum() < (cls.MIN_KNOWN * inReach.sum()):
            return None

        def error(angle: float) -> float:
            return float(np.mean(((seen - cls._Shape(angle, scale, size)) ** 2)[known]))

        coarse = min(np.arange(0, 360, cls.COARSE_STEP), key=error)
        fine = np.arange(coarse - cls.COARSE_STEP, coarse + cls.COARSE_STEP, cls.FINE_STEP)
        best = min(fine, key=error)
        return float(best % 360) if (error(best) <= cls.MAX_ERROR) else None

    # How much of each pixel the arrow covers
    @classmethod
    def _Shape(cls, angle: float, scale: float, size: int) -> np.ndarray:
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        points = ((cls.OUTLINE @ np.array([[cos, sin], [-sin, cos]])) + cls.PIVOT) * scale
        canvas = np.zeros((size * cls.SUPERSAMPLE, size * cls.SUPERSAMPLE), dtype=np.uint8)
        cv2.fillPoly(canvas, [np.round((points + (size / 2)) * cls.SUPERSAMPLE).astype(np.int32)], 255)
        return cv2.resize(canvas, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
