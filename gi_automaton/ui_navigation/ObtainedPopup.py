from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from yorha import Sleep


class ObtainedPopup:
    CONFIRM = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "ObtainedPopup.CONFIRM", {
        Resolution.FHD: [1408, 903, Offset.NONE],
        Resolution.QHD: [1892, 1204, Offset.NONE],
    })
    COUNT = PixelDef("", Position.C, AspectRatio.U, "ObtainedPopup.COUNT", {
        Resolution.FHD: [1226, 580, 1353, 606, Offset.NONE],
        Resolution.QHD: [1636, 772, 1804, 807, Offset.NONE],
    })

    @classmethod
    def Wait(cls, timeout=4000):
        return cls.CONFIRM.Wait(timeout)

    @classmethod
    def ReadCount(cls):
        Sleep(300)
        return Game.ReadNumber(cls.COUNT, r"\d+")

    @classmethod
    def Dismiss(cls):
        Click(cls.CONFIRM)
