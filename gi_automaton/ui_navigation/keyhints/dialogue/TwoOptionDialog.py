from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class TwoOptionDialog(ButtonKeys):

    CANCEL_LABEL = PixelDef("", Position.C, AspectRatio.U, "TwoOptionDialog.CANCEL_LABEL", {
        Resolution.FHD: [1018, 731, 1168, 784, Offset.NONE],
        Resolution.QHD: [1370, 975, 1570, 1045, Offset.NONE],
    })
    CONFIRM_LABEL = PixelDef("", Position.C, AspectRatio.U, "TwoOptionDialog.CONFIRM_LABEL", {
        Resolution.FHD: [1415, 731, 1588, 784, Offset.NONE],
        Resolution.QHD: [1900, 975, 2130, 1045, Offset.NONE],
    })
    # The right end of both slate buttons, checked before the OCR
    CANCEL_PILL = PixelDef("0x4A5366", Position.C, AspectRatio.U, "TwoOptionDialog.CANCEL_PILL", {
        Resolution.FHD: [1229, 758, Offset.NONE],
        Resolution.QHD: [1651, 1011, Offset.NONE],
    })
    CONFIRM_PILL = PixelDef("0x4A5366", Position.C, AspectRatio.U, "TwoOptionDialog.CONFIRM_PILL", {
        Resolution.FHD: [1638, 758, Offset.NONE],
        Resolution.QHD: [2201, 1011, Offset.NONE],
    })
    PANEL = PixelDef("0xE5E2DD", Position.C, AspectRatio.U, "TwoOptionDialog.PANEL", {
        Resolution.FHD: [1280, 717, Offset.NONE],
        Resolution.QHD: [1720, 956, Offset.NONE],
    })
    PIXEL_VARIATION = 10
    CONFIRM_BUTTON = PixelDef("", Position.C, AspectRatio.U, "TwoOptionDialog.CONFIRM_BUTTON", {
        Resolution.FHD: [1484, 758, Offset.NONE],
        Resolution.QHD: [1992, 1010, Offset.NONE],
    })

    CANCEL_CAP = PixelDef("", Position.C, AspectRatio.U, "TwoOptionDialog.CANCEL_CAP", {
        Resolution.FHD: [905, 776, Offset.NONE],
        Resolution.QHD: [1220, 1034, Offset.NONE],
    })
    CONFIRM_CAP = PixelDef("", Position.C, AspectRatio.U, "TwoOptionDialog.CONFIRM_CAP", {
        Resolution.FHD: [1312, 776, Offset.NONE],
        Resolution.QHD: [1763, 1034, Offset.NONE],
    })
    ESC_HINT = {"rows": [[{"key": "esc", "label": "Esc"}]], "at": CANCEL_CAP, "style": KeyCaps.CORNER_ESC}

    # Same layout everywhere; only the confirm button's label changes (Confirm, Salvage, ...)
    def __init__(self, name, confirmTextId) -> None:
        marker = AllMarkers(
            PixelMarker([TwoOptionDialog.CANCEL_PILL, TwoOptionDialog.CONFIRM_PILL, TwoOptionDialog.PANEL],
                        TwoOptionDialog.PIXEL_VARIATION),
            OcrMarker(TwoOptionDialog.CANCEL_LABEL, "screen.dialog_cancel"),
            OcrMarker(TwoOptionDialog.CONFIRM_LABEL, confirmTextId)
        )
        super().__init__(name, marker, {QoLKey.MainAction: TwoOptionDialog.CONFIRM_BUTTON}, KeyCaps.CORNER,
                         {QoLKey.MainAction: TwoOptionDialog.CONFIRM_CAP})

    def Hints(self):
        hints = list(super().Hints())
        hints.append(TwoOptionDialog.ESC_HINT)
        return hints

    @staticmethod
    def All() -> list:
        return [
            TwoOptionDialog("TwoOptionDialog", "screen.dialog_confirm"),
            TwoOptionDialog("SalvageConfirmDialog", "screen.dialog_salvage"),
        ]
