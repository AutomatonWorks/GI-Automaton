import numpy as np

from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from yorha import MouseGetPos, Sleep


def _Round(value: float) -> int:
    return int(value + 0.5) if (value >= 0) else -int(-value + 0.5)


# The selected tile grows a little and gets a white frame; the one shown in the side panel while another is
# hovered gets a pale glow instead, and that glow pulses (hence the retries). Only the left side is read: a band of
# pixel columns over the frame against one in the gap, so a scrolled list (rows off the tile lattice) still matches.
class SelectedTileGlow:
    # Tile centre to its left frame and to the middle of the gap on its left, in column pitches:
    # the glow sits at 0.452, the white frame of the grown tile at 0.464-0.48
    BORDER_NEAR = 0.44
    BORDER_FAR = 0.49
    GAP_RATIO = 0.5
    # Darkest channel of the frame above that of the gap: the glow is near white, tiles and sky are not
    MIN_CONTRAST = 60
    # Of the row pitch: longer than a tile's cream level strip, shorter than a tile
    MIN_RUN_RATIO = 0.5
    ATTEMPTS = 3
    ATTEMPT_GAP_MS = 120

    @classmethod
    def Find(cls, layout: dict) -> tuple[float, float] | None:
        for attempt in range(cls.ATTEMPTS):
            if attempt > 0:
                Sleep(cls.ATTEMPT_GAP_MS)
            found = cls._FindOnce(layout)
            if found is not None:
                return found
        return None

    @classmethod
    def _FindOnce(cls, layout: dict) -> tuple[float, float] | None:
        first, last = layout["first"], layout["last"]
        pitchX = (last[0] - first[0]) / (layout["columns"] - 1)
        pitchY = (last[1] - first[1]) / (layout["rows"] - 1)
        left = _Round(first[0] - (cls.GAP_RATIO * pitchX))
        top = _Round(first[1] - (pitchY / 2))
        frame = ScreenSnapshot.LiveArea(left, top, _Round(last[0]), _Round(last[1] + (pitchY / 2)))
        tiles = cls.GlowingTiles(frame.pixels[:, :, :3], frame.left, frame.top, layout)
        return cls._Pick(tiles, pitchX, pitchY)

    # Centres of the tiles whose left frame glows, from pixels whose top-left is (left, top).
    @classmethod
    def GlowingTiles(cls, pixels: np.ndarray, left: int, top: int, layout: dict) -> list[tuple[float, float]]:
        first, last = layout["first"], layout["last"]
        columns = layout["columns"]
        pitchX = (last[0] - first[0]) / (columns - 1)
        pitchY = (last[1] - first[1]) / (layout["rows"] - 1)
        whiteness = pixels.min(axis=2).astype(np.int16)
        tiles = []
        for column in range(columns):
            centerX = first[0] + (column * pitchX)
            nearX = _Round(centerX - (cls.BORDER_NEAR * pitchX)) - left
            farX = _Round(centerX - (cls.BORDER_FAR * pitchX)) - left
            gapX = _Round(centerX - (cls.GAP_RATIO * pitchX)) - left
            border = whiteness[:, farX:(nearX + 1)].max(axis=1)
            start, end = cls._LongestRun((border - whiteness[:, gapX]) >= cls.MIN_CONTRAST)
            if (end - start) >= (cls.MIN_RUN_RATIO * pitchY):
                tiles.append((centerX, top + ((start + end - 1) / 2)))
        return tiles

    @staticmethod
    def _LongestRun(mask: np.ndarray) -> tuple[int, int]:
        best = (0, 0)
        start = None
        for index, on in enumerate(list(mask) + [False]):
            if on and (start is None):
                start = index
            elif (not on) and (start is not None):
                if (index - start) > (best[1] - best[0]):
                    best = (start, index)
                start = None
        return best

    # A tile under the cursor glows too (hover), so a second one is the selected tile.
    @staticmethod
    def _Pick(tiles: list, pitchX: float, pitchY: float) -> tuple[float, float] | None:
        if len(tiles) <= 1:
            return tiles[0] if tiles else None
        mouseX, mouseY = MouseGetPos()
        for x, y in tiles:
            if (abs(x - mouseX) > (pitchX / 2)) or (abs(y - mouseY) > (pitchY / 2)):
                return (x, y)
        return tiles[0]
