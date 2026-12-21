from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from yorha import TickCount


# The bag's top bar: Q and E caps around nine tabs, the selected one underlined in gold.
class BagTabs:

    WEAPONS = 1
    ARTIFACTS = 2
    COUNT = 9

    PIXEL_VARIATION = 10
    # Every bag key set asks on each refresh; one read serves them all
    CACHE_MS = 50

    Q_CAP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "BagTabs.Q_CAP", {
        Resolution.FHD: [817, 47, Offset.NONE],
        Resolution.QHD: [1102, 63, Offset.NONE],
    })
    E_CAP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "BagTabs.E_CAP", {
        Resolution.FHD: [1717, 47, Offset.NONE],
        Resolution.QHD: [2303, 63, Offset.NONE],
    })
    # The fifth tab sits on the screen center
    UNDERLINE_FIFTH = {"fhd": [1280, 93], "qhd": [1720, 125]}
    TAB_PITCH = {"fhd": 95.5, "qhd": 127.75}

    _underlines = []
    _cachedAt = 0
    _cached = 0

    # 0 when the bag is not open
    @classmethod
    def Selected(cls):
        if (TickCount() - cls._cachedAt) < cls.CACHE_MS:
            return cls._cached
        cls._cached = cls._ReadSelected()
        cls._cachedAt = TickCount()
        return cls._cached

    @classmethod
    def _ReadSelected(cls):
        if (not cls.Q_CAP.Wait(1, cls.PIXEL_VARIATION, False)) or (not cls.E_CAP.Wait(1, cls.PIXEL_VARIATION, False)):
            return 0
        for tab, underline in enumerate(cls._underlines, start=1):
            if underline.Wait(1, cls.PIXEL_VARIATION, False):
                return tab
        return 0

    @classmethod
    def _BuildUnderlines(cls):
        underlines = []
        for tab in range(1, cls.COUNT + 1):
            steps = tab - 5
            fhdX = int(cls.UNDERLINE_FIFTH["fhd"][0] + (steps * cls.TAB_PITCH["fhd"]) + 0.5)
            qhdX = int(cls.UNDERLINE_FIFTH["qhd"][0] + (steps * cls.TAB_PITCH["qhd"]) + 0.5)
            underlines.append(PixelDef("0xD3BC8E", Position.C, AspectRatio.U, f"BagTabs.UNDERLINE_{tab}", {
                Resolution.FHD: [fhdX, cls.UNDERLINE_FIFTH["fhd"][1], Offset.NONE],
                Resolution.QHD: [qhdX, cls.UNDERLINE_FIFTH["qhd"][1], Offset.NONE],
            }))
        return underlines


BagTabs._underlines = BagTabs._BuildUnderlines()


# On screen while the bag shows one of `tabs`.
class BagTabMarker:
    def __init__(self, tabs) -> None:
        self.tabs = tabs

    def IsOnScreen(self):
        selected = BagTabs.Selected()
        for tab in self.tabs:
            if tab == selected:
                return True
        return False
