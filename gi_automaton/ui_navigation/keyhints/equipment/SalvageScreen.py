from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.CursorBackKeys import CursorBackKeys
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Artifact Salvage: WASD over its 13-column grid (fifth row cut by the selection bar),
# T locks the selected artifact, R presses Quick Select (F then confirms in its side panel),
# F presses Salvage while it is enabled.
class SalvageScreen:

    TITLE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.TITLE", {
        Resolution.FHD: [200, 22, 430, 72, Offset.NONE],
        Resolution.QHD: [270, 30, 580, 95, Offset.NONE],
    })

    FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.FIRST_TILE", {
        Resolution.FHD: [181, 194, Offset.NONE],
        Resolution.QHD: [243, 259, Offset.NONE],
    })
    LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LAST_TILE", {
        Resolution.FHD: [1799, 842, Offset.NONE],
        Resolution.QHD: [2424, 1136, Offset.NONE],
    })

    LOCK = PixelDef("", Position.R, AspectRatio.U, "SalvageScreen.LOCK", {
        Resolution.FHD: [2336, 442, Offset.NONE],
        Resolution.QHD: [3142, 589, Offset.NONE],
    })
    LOCK_CAP = PixelDef("", Position.R, AspectRatio.U, "SalvageScreen.LOCK_CAP", {
        Resolution.FHD: [2315, 463, Offset.NONE],
        Resolution.QHD: [3114, 617, Offset.NONE],
    })
    QUICK_SELECT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.QUICK_SELECT", {
        Resolution.FHD: [378, 1019, Offset.NONE],
        Resolution.QHD: [505, 1359, Offset.NONE],
    })
    # Bottom-left of the pill
    QUICK_SELECT_CAP = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.QUICK_SELECT_CAP", {
        Resolution.FHD: [275, 1038, Offset.NONE],
        Resolution.QHD: [366, 1384, Offset.NONE],
    })

    # Left end of the Quick Select pill, clear of its text
    QUICK_SELECT_PILL = PixelDef("0xDAD5CB", Position.L, AspectRatio.U, "SalvageScreen.QUICK_SELECT_PILL", {
        Resolution.FHD: [277, 1019, Offset.NONE],
        Resolution.QHD: [370, 1359, Offset.NONE],
    })
    # The help button top right, dark on the crafting bench whose filter pill matches QUICK_SELECT_PILL
    HELP_DISC = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "SalvageScreen.HELP_DISC", {
        Resolution.FHD: [2332, 56, Offset.NONE],
        Resolution.QHD: [3134, 75, Offset.NONE],
    })
    SALVAGE = PixelDef("", Position.R, AspectRatio.U, "SalvageScreen.SALVAGE", {
        Resolution.FHD: [2295, 1019, Offset.NONE],
        Resolution.QHD: [3087, 1359, Offset.NONE],
    })
    # Cream only while something is selected; slate when the button is disabled
    SALVAGE_LIT = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "SalvageScreen.SALVAGE_LIT", {
        Resolution.FHD: [2230, 1004, Offset.NONE],
        Resolution.QHD: [3000, 1340, Offset.NONE],
    })
    # Bottom-left of the button's round icon
    SALVAGE_CAP = PixelDef("", Position.R, AspectRatio.U, "SalvageScreen.SALVAGE_CAP", {
        Resolution.FHD: [2165, 1037, Offset.NONE],
        Resolution.QHD: [2913, 1384, Offset.NONE],
    })
    PIXEL_VARIATION = 10

    # Quick Select's side panel covers the title; placed by eye from chat screenshots
    PANEL_TITLE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.PANEL_TITLE", {
        Resolution.FHD: [90, 22, 300, 72, Offset.NONE],
        Resolution.QHD: [120, 30, 400, 95, Offset.NONE],
    })
    # Two points on the cream Confirm Selection button, clear of the WASD hints of the screen below; checked before the OCR
    CONFIRM_SELECTION_PILL = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "SalvageScreen.CONFIRM_SELECTION_PILL", {
        Resolution.FHD: [614, 1039, Offset.NONE],
        Resolution.QHD: [825, 1385, Offset.NONE],
    })
    CONFIRM_SELECTION_END = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "SalvageScreen.CONFIRM_SELECTION_END", {
        Resolution.FHD: [678, 1024, Offset.NONE],
        Resolution.QHD: [911, 1365, Offset.NONE],
    })
    FIRST_ROW = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "SalvageScreen.FIRST_ROW", {
        Resolution.FHD: [384, 128, Offset.NONE],
        Resolution.QHD: [516, 171, Offset.NONE],
    })
    CONFIRM_SELECTION = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.CONFIRM_SELECTION", {
        Resolution.FHD: [407, 1020, Offset.NONE],
        Resolution.QHD: [543, 1359, Offset.NONE],
    })
    # Bottom-left of the pill's round icon
    CONFIRM_SELECTION_CAP = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.CONFIRM_SELECTION_CAP", {
        Resolution.FHD: [120, 1038, Offset.NONE],
        Resolution.QHD: [161, 1384, Offset.NONE],
    })

    # Right of Quick Select, A S D on its row
    KEY_HINT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.KEY_HINT", {
        Resolution.FHD: [588, 991, Offset.NONE],
        Resolution.QHD: [785, 1322, Offset.NONE],
    })
    COLUMNS = 13
    ROWS = 5
    WHEEL_NOTCHES = 9

    @classmethod
    def All(cls) -> list:
        # The title stays readable under the salvage confirm dialog; the pill dims (827F7A) there
        marker = AllMarkers(
            PixelMarker([cls.QUICK_SELECT_PILL, cls.HELP_DISC], cls.PIXEL_VARIATION),
            OcrMarker(cls.TITLE, "screen.artifact_salvage")
        )
        grid = ItemGrid("Salvage", marker, cls.FIRST_TILE, cls.LAST_TILE,
                        cls.COLUMNS, cls.ROWS, KeyCaps.WasdHint(cls.KEY_HINT), cls.WHEEL_NOTCHES)
        buttons = CursorBackKeys("SalvageButtons", marker,
                                 {QoLKey.ThirdAction: cls.LOCK, QoLKey.SecondAction: cls.QUICK_SELECT}, KeyCaps.CORNER,
                                 {QoLKey.ThirdAction: cls.LOCK_CAP, QoLKey.SecondAction: cls.QUICK_SELECT_CAP})
        # The pixel first: it is cheaper than the OCR and usually decides
        salvageMarker = AllMarkers(PixelMarker([cls.SALVAGE_LIT], cls.PIXEL_VARIATION), marker)
        salvageKey = ButtonKeys("SalvageButton", salvageMarker,
                                {QoLKey.MainAction: cls.SALVAGE}, KeyCaps.CORNER, {QoLKey.MainAction: cls.SALVAGE_CAP})
        panelMarker = AllMarkers(
            PixelMarker([cls.CONFIRM_SELECTION_PILL, cls.CONFIRM_SELECTION_END, cls.FIRST_ROW], cls.PIXEL_VARIATION),
            OcrMarker(cls.PANEL_TITLE, "screen.quick_select"))
        panel = ButtonKeys("SalvageQuickSelect", panelMarker,
                           {QoLKey.MainAction: cls.CONFIRM_SELECTION}, KeyCaps.CORNER,
                           {QoLKey.MainAction: cls.CONFIRM_SELECTION_CAP})
        return [grid, buttons, salvageKey, panel]
