import numpy as np

from automaton_commons.worker.Region import Region
from gi_automaton.fishing.Assets import LoadTemplates
from gi_automaton.fishing.Detector import HUD_LOST_S, FindBarRow, FindMarkers, Hud, HudTracker, Markers
from gi_automaton.fishing.Geometry import ComputeGeometry, Rect
from gi_automaton.fishing.Matcher import Template

GEOMETRY = ComputeGeometry(Region(0, 0, 1920, 1080))
TEMPLATES = LoadTemplates(GEOMETRY.client)


def _Paint(haystack: np.ndarray, template: Template, x: int, y: int) -> None:
    patch = haystack[y:y + template.height, x:x + template.width]
    patch[template.mask] = template.pixels[template.mask]


def _Blank(rect: Rect) -> np.ndarray:
    return np.zeros((rect.height, rect.width, 3), dtype=np.uint8)


def test_HudStateFollowsTheIconAndOutlivesItForAWhile():
    tracker = HudTracker(TEMPLATES)
    rect = tracker.SearchRect(GEOMETRY)
    haystack = _Blank(rect)
    _Paint(haystack, TEMPLATES["casting"], 120, 40)
    assert tracker.Update(haystack, rect, now=0.0) == Hud.CASTING
    assert tracker.SearchRect(GEOMETRY) != rect
    assert tracker.Update(_Blank(rect), rect, now=1.0) == Hud.CASTING
    assert tracker.Update(_Blank(rect), rect, now=1.0 + HUD_LOST_S) == Hud.UNKNOWN
    assert tracker.SearchRect(GEOMETRY) == rect


LAVA_BGR = np.array([30, 120, 240])


def _OverLava(pixels: np.ndarray) -> np.ndarray:
    # The half-transparent backdrop blends the strokes with the lava under them
    return ((0.55 * pixels) + (0.45 * LAVA_BGR)).astype(np.uint8)


def _TintedBite(rect: Rect) -> np.ndarray:
    # The bite icon over lava: its strokes shifted towards orange, far past the per-channel tolerance
    haystack = _Blank(rect)
    haystack[:] = LAVA_BGR
    reel = TEMPLATES["reel"]
    tinted = _OverLava(reel.pixels)
    patch = haystack[40:40 + reel.height, 120:120 + reel.width]
    patch[reel.mask] = tinted[reel.mask]
    return haystack


def test_ATintedBiteCountsOnlyWhileABiteCanCome():
    rect = HudTracker(TEMPLATES).SearchRect(GEOMETRY)
    haystack = _TintedBite(rect)
    assert HudTracker(TEMPLATES).Update(haystack, rect, now=0.0) == Hud.UNKNOWN
    assert HudTracker(TEMPLATES).Update(haystack, rect, now=0.0, bitePossible=True) == Hud.REEL


def test_ATintedReadyIconIsNotABite():
    tracker = HudTracker(TEMPLATES)
    rect = tracker.SearchRect(GEOMETRY)
    haystack = _Blank(rect)
    haystack[:] = LAVA_BGR
    ready = TEMPLATES["ready"]
    tinted = _OverLava(ready.pixels)
    patch = haystack[40:40 + ready.height, 120:120 + ready.width]
    patch[ready.mask] = tinted[ready.mask]
    assert tracker.Update(haystack, rect, now=0.0, bitePossible=True) != Hud.REEL


def test_BarRowAndMarkersInClientCoordinates():
    barRect = GEOMETRY.BarRect()
    haystack = _Blank(barRect)
    _Paint(haystack, TEMPLATES["bar"], 300, 40)
    barY = FindBarRow(haystack, barRect, TEMPLATES["bar"])
    assert barY == barRect.top + 40
    band = GEOMETRY.BandRect(barY)
    strip = _Blank(band)
    for name, x in (("left", 200), ("right", 420), ("cur", 300)):
        _Paint(strip, TEMPLATES[name], x, 5)
    markers = FindMarkers(strip, band, GEOMETRY, TEMPLATES, Markers())
    assert markers == Markers(left=band.left + 200, right=band.left + 420, cur=band.left + 300)
    # Next tick searches around the last positions and still finds them.
    assert FindMarkers(strip, band, GEOMETRY, TEMPLATES, markers) == markers
