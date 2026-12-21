from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class RewardScreen(ButtonKeys):

    TITLE = PixelDef("", Position.C, AspectRatio.U, "RewardScreen.TITLE", {
        Resolution.FHD: [1170, 262, 1410, 330, Offset.NONE],
        Resolution.QHD: [1560, 350, 1880, 440, Offset.NONE],
    })
    # Everything else is the dimmed screen below: the left stroke of the "O" and the stem of the "b", checked before the OCR
    TITLE_O = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "RewardScreen.TITLE_O", {
        Resolution.FHD: [1206, 297, Offset.NONE],
        Resolution.QHD: [1621, 396, Offset.NONE],
    })
    TITLE_B = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "RewardScreen.TITLE_B", {
        Resolution.FHD: [1235, 298, Offset.NONE],
        Resolution.QHD: [1660, 397, Offset.NONE],
    })
    PIXEL_VARIATION = 10
    # Centered under "Click anywhere in the blank area to continue"
    CAP = PixelDef("", Position.C, AspectRatio.U, "RewardScreen.CAP", {
        Resolution.FHD: [1290, 788, Offset.NONE],
        Resolution.QHD: [1720, 1050, Offset.NONE],
    })

    def __init__(self) -> None:
        marker = AllMarkers(
            PixelMarker([RewardScreen.TITLE_O, RewardScreen.TITLE_B], RewardScreen.PIXEL_VARIATION),
            OcrMarker(RewardScreen.TITLE, "screen.obtained"))
        super().__init__("RewardScreen", marker, {QoLKey.MainAction: RewardScreen.CAP}, KeyCaps.CORNER)

    def Keys(self):
        return {QoLKey.MainAction: lambda: SendKey("Esc")}

    @staticmethod
    def All() -> list:
        return [RewardScreen()]
