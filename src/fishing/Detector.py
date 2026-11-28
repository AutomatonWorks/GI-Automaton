from dataclasses import dataclass
from enum import Enum

import cv2
import numpy as np

from gi_automaton.fishing.Geometry import FishingGeometry, Rect
from gi_automaton.fishing.Matcher import Find, Template

# Per-channel tolerances upstream uses with each needle
ICON_TOLERANCE = 32
BAR_TOLERANCE = 20
MARKER_TOLERANCE = 16
# The HUD state outlives its icon this long, so a frame or two without it changes nothing.
HUD_LOST_S = 2.0
# The icons sit on a half-transparent backdrop: over lava their strokes turn orange and the per-channel match misses
# the bite. While a bite can come (bait out, or reeling), a bite icon matching in shape (grayscale correlation, which
# a tint does not change) this well counts too: 0.999 on lava, at most 0.943 for the ready icon at 3440x1440.
BITE_SHAPE_MIN_SCORE = 0.99


class Hud(Enum):
    UNKNOWN = "unknown"
    READY = "ready"  # rod out, nothing cast
    CASTING = "casting"  # bait in the water, waiting for a bite
    REEL = "reel"  # a fish bit


# Upstream's order: the first icon found wins.
HUD_ORDER = (Hud.READY, Hud.REEL, Hud.CASTING)


class HudTracker:
    def __init__(self, templates: dict[str, Template]) -> None:
        self._templates = templates
        reel = templates[Hud.REEL.value]
        self._biteShape = (
            cv2.cvtColor(reel.pixels.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32),
            reel.mask.astype(np.float32),
        )
        self.state = Hud.UNKNOWN
        self.seen = False  # whether the last update found an icon
        self._lastHit: tuple[int, int] | None = None
        self._missingSince: float | None = None

    def SearchRect(self, geometry: FishingGeometry) -> Rect:
        if self._lastHit is None:
            return geometry.IconRect()
        return geometry.IconRectNear(*self._lastHit)

    def Update(self, haystack: np.ndarray, rect: Rect, now: float, bitePossible: bool = False) -> Hud:
        for state in HUD_ORDER:
            hit = Find(haystack, self._templates[state.value], ICON_TOLERANCE)
            if hit is not None:
                return self._Seen(state, rect, hit)
        if bitePossible:
            hit = self._BiteByShape(haystack)
            if hit is not None:
                return self._Seen(Hud.REEL, rect, hit)
        self.seen = False
        if self._missingSince is None:
            self._missingSince = now
        if (self.state != Hud.UNKNOWN) and ((now - self._missingSince) >= HUD_LOST_S):
            self.state = Hud.UNKNOWN
            self._lastHit = None
        return self.state

    def _Seen(self, state: Hud, rect: Rect, hit: tuple[int, int]) -> Hud:
        self._lastHit = (rect.left + hit[0], rect.top + hit[1])
        self._missingSince = None
        self.seen = True
        self.state = state
        return state

    def _BiteByShape(self, haystack: np.ndarray) -> tuple[int, int] | None:
        needle, mask = self._biteShape
        if (haystack.shape[0] < needle.shape[0]) or (haystack.shape[1] < needle.shape[1]):
            return None
        gray = cv2.cvtColor(np.ascontiguousarray(haystack), cv2.COLOR_BGR2GRAY).astype(np.float32)
        scores = np.nan_to_num(cv2.matchTemplate(gray, needle, cv2.TM_CCOEFF_NORMED, mask=mask),
                               nan=-1.0, posinf=-1.0, neginf=-1.0)
        _, best, _, (x, y) = cv2.minMaxLoc(scores)
        return (x, y) if (best >= BITE_SHAPE_MIN_SCORE) else None

    def Reset(self) -> None:
        self.state = Hud.UNKNOWN
        self.seen = False
        self._lastHit = None
        self._missingSince = None


@dataclass(frozen=True, slots=True)
class Markers:
    # Client x of each needle's top-left; None when not found this tick.
    left: int | None = None
    right: int | None = None
    cur: int | None = None

    def NoneFound(self) -> bool:
        return (self.left is None) and (self.right is None) and (self.cur is None)


def FindBarRow(haystack: np.ndarray, rect: Rect, bar: Template) -> int | None:
    hit = Find(haystack, bar, BAR_TOLERANCE)
    return None if hit is None else rect.top + hit[1]


def FindMarkers(
    haystack: np.ndarray,
    band: Rect,
    geometry: FishingGeometry,
    templates: dict[str, Template],
    previous: Markers,
) -> Markers:
    found = {}
    for name in ("left", "right", "cur"):
        lastX = getattr(previous, name)
        area = band if lastX is None else geometry.FollowRect(lastX, band)
        crop = haystack[area.top - band.top:area.bottom - band.top, area.left - band.left:area.right - band.left]
        hit = Find(crop, templates[name], MARKER_TOLERANCE)
        found[name] = None if hit is None else area.left + hit[0]
    return Markers(**found)
