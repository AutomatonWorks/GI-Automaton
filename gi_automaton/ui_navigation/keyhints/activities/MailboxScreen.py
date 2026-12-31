from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.CursorBackKeys import CursorBackKeys
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class MailboxScreen(CursorBackKeys):

    TITLE = PixelDef("", Position.L, AspectRatio.U, "MailboxScreen.TITLE", {
        Resolution.FHD: [200, 30, 330, 64, Offset.NONE],
        Resolution.QHD: [270, 40, 440, 85, Offset.NONE],
    })
    # Two points of the help button left of the close button, checked before the OCR (the bag has text there,
    # and its icon top left matches the envelope's)
    HELP_TOP = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MailboxScreen.HELP_TOP", {
        Resolution.FHD: [2303, 38, Offset.NONE],
        Resolution.QHD: [3095, 51, Offset.NONE],
    })
    HELP_BOTTOM = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MailboxScreen.HELP_BOTTOM", {
        Resolution.FHD: [2326, 56, Offset.NONE],
        Resolution.QHD: [3126, 75, Offset.NONE],
    })
    CLOSE_DISC = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MailboxScreen.CLOSE_DISC", {
        Resolution.FHD: [2412, 29, Offset.NONE],
        Resolution.QHD: [3241, 39, Offset.NONE],
    })
    PIXEL_VARIATION = 10
    CLAIM_ALL = PixelDef("", Position.L, AspectRatio.U, "MailboxScreen.CLAIM_ALL", {
        Resolution.FHD: [220, 1017, Offset.NONE],
        Resolution.QHD: [294, 1355, Offset.NONE],
    })
    DELETE_READ = PixelDef("", Position.L, AspectRatio.U, "MailboxScreen.DELETE_READ", {
        Resolution.FHD: [493, 1017, Offset.NONE],
        Resolution.QHD: [657, 1355, Offset.NONE],
    })
    CLAIM_ALL_CAP = PixelDef("", Position.L, AspectRatio.U, "MailboxScreen.CLAIM_ALL_CAP", {
        Resolution.FHD: [202, 1035, Offset.NONE],
        Resolution.QHD: [269, 1380, Offset.NONE],
    })
    DELETE_READ_CAP = PixelDef("", Position.L, AspectRatio.U, "MailboxScreen.DELETE_READ_CAP", {
        Resolution.FHD: [475, 1035, Offset.NONE],
        Resolution.QHD: [632, 1380, Offset.NONE],
    })

    def __init__(self) -> None:
        marker = AllMarkers(
            PixelMarker([MailboxScreen.HELP_TOP, MailboxScreen.HELP_BOTTOM, MailboxScreen.CLOSE_DISC],
                        MailboxScreen.PIXEL_VARIATION),
            OcrMarker(MailboxScreen.TITLE, "screen.mailbox"))
        buttons = {QoLKey.SecondAction: MailboxScreen.CLAIM_ALL, QoLKey.ThirdAction: MailboxScreen.DELETE_READ}
        caps = {QoLKey.SecondAction: MailboxScreen.CLAIM_ALL_CAP, QoLKey.ThirdAction: MailboxScreen.DELETE_READ_CAP}
        super().__init__("MailboxScreen", marker, buttons, KeyCaps.CORNER, caps)

    @staticmethod
    def All() -> list:
        return [MailboxScreen()]
