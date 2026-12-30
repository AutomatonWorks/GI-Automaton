import numpy as np

from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from yorha import Sleep, TickCount
from yorha.vision.Capture import ScreenSnapshot

POLL_MS = 50


def _Near(pixels: np.ndarray, color: int, variation: int) -> np.ndarray:
    bgr = np.array([color & 0xFF, (color >> 8) & 0xFF, (color >> 16) & 0xFF], dtype=np.int16)
    return np.all(np.abs(pixels - bgr) <= variation, axis=2)


class TrainIcon:
    """The Snezhnaya train's row in the list at the top left of the map; the quests above it push it down."""

    STAR = 0x1E9BBA
    SMALL_STAR = 0xEDE5DA
    BODY = 0x2F2E2C
    VARIATION = 12
    # At QHD: the height of the strip, and how far the small cream star is above the blue one and the dark body below it
    STRIP_HEIGHT = 720
    SMALL_STAR_ABOVE = 9
    BODY_BELOW = 18

    # Icon column over the first 9 rows or so
    STRIP = PixelDef("", Position.L, AspectRatio.U, "TrainIcon.STRIP", {
        Resolution.FHD: [112, 30, 125, 570, Offset.NONE],
        Resolution.QHD: [150, 40, 166, 760, Offset.NONE],
    })

    # The star alone also matches water and waypoints on the map, so the rest of the icon has to be around it.
    @classmethod
    def Find(cls) -> list[int] | None:
        area = cls.STRIP.Require()
        left, top = (int(value) for value in area.GetTopLeftCoords())
        right, bottom = (int(value) for value in area.GetBottomRightCoords())
        try:
            pixels = ScreenSnapshot.LiveArea(left, top, right, bottom).pixels[:, :, :3].astype(np.int16)
        except OSError:  # no capture, a locked screen for one
            return None
        scale = (bottom - top) / cls.STRIP_HEIGHT
        above, below = round(cls.SMALL_STAR_ABOVE * scale), round(cls.BODY_BELOW * scale)
        icon = (_Near(pixels[above:-below], cls.STAR, cls.VARIATION)
                & _Near(pixels[:-(above + below)], cls.SMALL_STAR, cls.VARIATION)
                & _Near(pixels[(above + below):], cls.BODY, cls.VARIATION))
        found = np.argwhere(icon)
        if len(found) == 0:
            return None
        return [left + int(found[0][1]), top + above + int(found[0][0])]

    # Its place once two looks in a row agree, so a list still sliding in is not clicked.
    @classmethod
    def Wait(cls, timeout: int) -> list[int] | None:
        start = TickCount()
        last = None
        while True:
            spot = cls.Find()
            if (spot is not None) and (spot == last):
                Logger.Log(f"Train icon at {spot}", LogLevel.VERBOSE)
                return spot
            if (TickCount() - start) >= timeout:
                return None
            last = spot
            Sleep(POLL_MS)
