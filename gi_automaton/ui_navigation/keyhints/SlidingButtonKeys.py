import numpy as np

from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseClick


class _Point:
    def __init__(self, x: int, y: int) -> None:
        self.coords = [x, y]

    def GetCoords(self) -> list[int]:
        return self.coords


# One button whose height follows the text above it (an item name on one or more lines). It is found down a
# column of pixels inside it: the longest run of any of its fill colours (one per state, e.g. locked/unlocked).
# `button` and `cap` are where button and key cap sit when the button is highest; both move with it.
class SlidingButtonKeys:
    FILL_VARIATION = 12
    MIN_RUN = 12

    def __init__(self, name: str, marker, key: str, button, cap, column, fills: tuple, style) -> None:
        self.name = name
        self.marker = marker
        self.key = key
        self.button = button
        self.cap = cap
        self.column = column
        self.fills = fills
        self.style = style
        self._y: int | None = None
        # One hint per height: KeyHints redraws only when it gets a different hint object.
        self._hints: dict[int, dict] = {}

    def IsOnScreen(self) -> bool:
        if not self.marker.IsOnScreen():
            return False
        self._y = self._FindY()
        return self._y is not None

    def Keys(self) -> dict:
        return {self.key: self._Click}

    def Hints(self) -> list:
        if self._y not in self._hints:
            button, cap = self.button.GetCoords(), self.cap.GetCoords()
            at = _Point(cap[0], self._y + (cap[1] - button[1]))
            self._hints[self._y] = {"rows": [[{"key": self.key, "label": self.key.upper()}]], "at": at,
                                    "style": self.style, "revealKey": ""}
        return [self._hints[self._y]]

    # ScreenKeys checks IsOnScreen right before the press, so the height is fresh.
    def _Click(self) -> None:
        MouseClick("left", int(self.button.GetCoords()[0]), self._y, 1, 0)

    def _FindY(self) -> int | None:
        area = self.column.Require()
        x, top = (int(value) for value in area.GetTopLeftCoords())
        bottom = int(area.GetBottomRightCoords()[1])
        pixels = ScreenSnapshot.LiveArea(x, top, x, bottom).pixels[:, 0, :3].astype(np.int16)
        matches = np.zeros(len(pixels), dtype=bool)
        for fill in self.fills:
            bgr = np.array([fill & 0xFF, (fill >> 8) & 0xFF, (fill >> 16) & 0xFF], dtype=np.int16)
            matches |= np.all(np.abs(pixels - bgr) <= self.FILL_VARIATION, axis=1)
        start, end = self._LongestRun(matches)
        if (end - start) < self.MIN_RUN:
            return None
        return top + ((start + end - 1) // 2)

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
