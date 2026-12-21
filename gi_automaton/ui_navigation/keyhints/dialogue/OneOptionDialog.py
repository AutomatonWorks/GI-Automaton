from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class OneOptionDialog(ButtonKeys):

    CONFIRM_LABEL = PixelDef("", Position.C, AspectRatio.U, "OneOptionDialog.CONFIRM_LABEL", {
        Resolution.FHD: [1200, 875, 1395, 935, Offset.NONE],
        Resolution.QHD: [1610, 1165, 1870, 1245, Offset.NONE],
    })
    # The dark ring of the button icon and the right end of the cream button, checked before the OCR
    ICON_RING = PixelDef("0x313131", Position.C, AspectRatio.U, "OneOptionDialog.ICON_RING", {
        Resolution.FHD: [1143, 904, Offset.NONE],
        Resolution.QHD: [1537, 1205, Offset.NONE],
    })
    PILL_END = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "OneOptionDialog.PILL_END", {
        Resolution.FHD: [1408, 903, Offset.NONE],
        Resolution.QHD: [1892, 1204, Offset.NONE],
    })
    PIXEL_VARIATION = 10
    CONFIRM_BUTTON = PixelDef("", Position.C, AspectRatio.U, "OneOptionDialog.CONFIRM_BUTTON", {
        Resolution.FHD: [1280, 905, Offset.NONE],
        Resolution.QHD: [1720, 1206, Offset.NONE],
    })
    CONFIRM_CAP = PixelDef("", Position.C, AspectRatio.U, "OneOptionDialog.CONFIRM_CAP", {
        Resolution.FHD: [1123, 925, Offset.NONE],
        Resolution.QHD: [1511, 1233, Offset.NONE],
    })

    def __init__(self) -> None:
        marker = AllMarkers(
            PixelMarker([OneOptionDialog.ICON_RING, OneOptionDialog.PILL_END], OneOptionDialog.PIXEL_VARIATION),
            OcrMarker(OneOptionDialog.CONFIRM_LABEL, "screen.dialog_confirm"))
        super().__init__("OneOptionDialog", marker, {QoLKey.MainAction: OneOptionDialog.CONFIRM_BUTTON},
                         KeyCaps.CORNER, {QoLKey.MainAction: OneOptionDialog.CONFIRM_CAP})

    @staticmethod
    def All() -> list:
        return [OneOptionDialog()]
