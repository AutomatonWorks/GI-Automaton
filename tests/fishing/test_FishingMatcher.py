import time

import numpy as np
import pytest

from automaton_commons.worker.Region import Region
from gi_automaton.fishing.Assets import TEMPLATE_NAMES, LoadTemplates
from gi_automaton.fishing.Geometry import UPSTREAM_RESOLUTIONS, ComputeGeometry
from gi_automaton.fishing.Matcher import TRANSPARENT_RGB, AsHaystack, Find, TemplateFromRgba


def _Needle() -> np.ndarray:
    rgba = np.zeros((5, 4, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    rgba[:, :, :3] = TRANSPARENT_RGB
    rgba[1:4, 1:3, :3] = (200, 40, 90)
    rgba[0, 0, :3] = (10, 220, 30)
    return rgba


def _HaystackWith(rgba: np.ndarray, x: int, y: int, size=(60, 80)) -> np.ndarray:
    rng = np.random.default_rng(1)
    bgra = rng.integers(0, 120, size=(size[0], size[1], 4), dtype=np.uint8)
    keep = ~np.all(rgba[:, :, :3] == TRANSPARENT_RGB, axis=2)
    patch = bgra[y:y + rgba.shape[0], x:x + rgba.shape[1]]
    patch[keep, :3] = rgba[keep, :3][:, ::-1]
    return bgra


def test_FindsTheNeedleAndIgnoresFuchsiaPixels():
    rgba = _Needle()
    haystack = AsHaystack(_HaystackWith(rgba, 37, 21))
    assert Find(haystack, TemplateFromRgba("n", rgba), tolerance=0) == (37, 21)


def test_ToleranceIsPerChannel():
    rgba = _Needle()
    bgra = _HaystackWith(rgba, 10, 10)
    bgra[11:14, 11:13, 0] += 12
    template = TemplateFromRgba("n", rgba)
    assert Find(AsHaystack(bgra), template, tolerance=8) is None
    assert Find(AsHaystack(bgra), template, tolerance=12) == (10, 10)


def test_NeedleMustFitWholeInsideTheHaystack():
    rgba = _Needle()
    haystack = AsHaystack(_HaystackWith(rgba, 0, 0)[:4, :4])
    assert Find(haystack, TemplateFromRgba("n", rgba), tolerance=0) is None


def test_FirstMatchScansRowsTopDown():
    rgba = _Needle()
    bgra = _HaystackWith(rgba, 50, 5)
    second = _HaystackWith(rgba, 3, 30)
    bgra[30:35, 3:7] = second[30:35, 3:7]
    assert Find(AsHaystack(bgra), TemplateFromRgba("n", rgba), tolerance=0) == (50, 5)


@pytest.mark.parametrize("resolution", UPSTREAM_RESOLUTIONS)
def test_EveryUpstreamResolutionHasItsTemplates(resolution):
    templates = LoadTemplates(Region(0, 0, *resolution))
    assert set(templates) == set(TEMPLATE_NAMES)
    for template in templates.values():
        assert template.mask.any()
        assert not template.mask.all(), f"{template.name} has no transparent pixel"


def test_BarSearchAtUwqhdStaysCheap():
    # Worst case per reel tick before the bar shows: the whole bar area, no match. Roughly 10x the usual time, so a
    # slow box passes but a per-pixel Python loop does not.
    geometry = ComputeGeometry(Region(0, 0, 3440, 1440))
    templates = LoadTemplates(geometry.client)
    rect = geometry.BarRect()
    rng = np.random.default_rng(3)
    haystack = AsHaystack(rng.integers(0, 256, size=(rect.height, rect.width, 4), dtype=np.uint8))
    started = time.perf_counter()
    assert Find(haystack, templates["bar"], tolerance=20) is None
    assert (time.perf_counter() - started) < 0.500
