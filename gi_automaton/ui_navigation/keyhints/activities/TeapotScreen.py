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


class TeapotScreen:

    CREATION_TITLE = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.CREATION_TITLE", {
        Resolution.FHD: [200, 30, 525, 64, Offset.NONE],
        Resolution.QHD: [270, 40, 700, 85, Offset.NONE],
    })
    OBTAIN_ALL_PILL = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "TeapotScreen.OBTAIN_ALL_PILL", {
        Resolution.FHD: [267, 997, Offset.NONE],
        Resolution.QHD: [343, 1325, Offset.NONE],
    })
    OBTAIN_ALL_DISC = PixelDef("0x313131", Position.L, AspectRatio.U, "TeapotScreen.OBTAIN_ALL_DISC", {
        Resolution.FHD: [213, 1017, Offset.NONE],
        Resolution.QHD: [284, 1356, Offset.NONE],
    })
    OBTAIN_ALL = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.OBTAIN_ALL", {
        Resolution.FHD: [227, 1017, Offset.NONE],
        Resolution.QHD: [303, 1356, Offset.NONE],
    })
    OBTAIN_ALL_CAP = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.OBTAIN_ALL_CAP", {
        Resolution.FHD: [209, 1035, Offset.NONE],
        Resolution.QHD: [278, 1381, Offset.NONE],
    })

    SCHEMATICS_TAB = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "TeapotScreen.SCHEMATICS_TAB", {
        Resolution.FHD: [281, 128, Offset.NONE],
        Resolution.QHD: [378, 172, Offset.NONE],
    })
    FILTER_EDGE = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "TeapotScreen.FILTER_EDGE", {
        Resolution.FHD: [124, 1017, Offset.NONE],
        Resolution.QHD: [165, 1356, Offset.NONE],
    })
    FILTER = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.FILTER", {
        Resolution.FHD: [143, 1017, Offset.NONE],
        Resolution.QHD: [191, 1356, Offset.NONE],
    })
    FILTER_CAP = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.FILTER_CAP", {
        Resolution.FHD: [126, 1034, Offset.NONE],
        Resolution.QHD: [169, 1378, Offset.NONE],
    })

    CONFIRM_FILTER_LABEL = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.CONFIRM_FILTER_LABEL", {
        Resolution.FHD: [750, 995, 1010, 1045, Offset.NONE],
        Resolution.QHD: [1000, 1325, 1350, 1395, Offset.NONE],
    })
    CONFIRM_FILTER_PILL = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "TeapotScreen.CONFIRM_FILTER_PILL", {
        Resolution.FHD: [1050, 1020, Offset.NONE],
        Resolution.QHD: [1400, 1358, Offset.NONE],
    })
    CONFIRM_FILTER = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.CONFIRM_FILTER", {
        Resolution.FHD: [657, 1020, Offset.NONE],
        Resolution.QHD: [876, 1358, Offset.NONE],
    })
    CONFIRM_FILTER_CAP = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.CONFIRM_FILTER_CAP", {
        Resolution.FHD: [638, 1035, Offset.NONE],
        Resolution.QHD: [850, 1378, Offset.NONE],
    })

    SPIRIT_TITLE = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.SPIRIT_TITLE", {
        Resolution.FHD: [1765, 610, 2050, 655, Offset.NONE],
        Resolution.QHD: [2380, 815, 2760, 870, Offset.NONE],
    })
    RANK_BONUS_PILL = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "TeapotScreen.RANK_BONUS_PILL", {
        Resolution.FHD: [2048, 992, Offset.NONE],
        Resolution.QHD: [2752, 1333, Offset.NONE],
    })
    RANK_BONUS_DISC = PixelDef("0x313131", Position.R, AspectRatio.U, "TeapotScreen.RANK_BONUS_DISC", {
        Resolution.FHD: [1911, 1020, Offset.NONE],
        Resolution.QHD: [2572, 1358, Offset.NONE],
    })
    CAULDRON = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.CAULDRON", {
        Resolution.FHD: [1647, 975, Offset.NONE],
        Resolution.QHD: [2223, 1299, Offset.NONE],
    })
    COMPANION_REWARD = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.COMPANION_REWARD", {
        Resolution.FHD: [2380, 715, Offset.NONE],
        Resolution.QHD: [3200, 952, Offset.NONE],
    })
    CAULDRON_CAP = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.CAULDRON_CAP", {
        Resolution.FHD: [1626, 996, Offset.NONE],
        Resolution.QHD: [2195, 1327, Offset.NONE],
    })
    COMPANION_REWARD_CAP = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.COMPANION_REWARD_CAP", {
        Resolution.FHD: [2359, 736, Offset.NONE],
        Resolution.QHD: [3172, 980, Offset.NONE],
    })

    DEPOT_Q_CAP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "TeapotScreen.DEPOT_Q_CAP", {
        Resolution.FHD: [943, 38, Offset.NONE],
        Resolution.QHD: [1270, 51, Offset.NONE],
    })
    DEPOT_E_CAP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "TeapotScreen.DEPOT_E_CAP", {
        Resolution.FHD: [1595, 38, Offset.NONE],
        Resolution.QHD: [2141, 51, Offset.NONE],
    })
    DEPOT_EXCHANGE = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.DEPOT_EXCHANGE", {
        Resolution.FHD: [2180, 995, 2360, 1045, Offset.NONE],
        Resolution.QHD: [2930, 1325, 3170, 1390, Offset.NONE],
    })
    DEPOT_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.DEPOT_FIRST_TILE", {
        Resolution.FHD: [266, 206, Offset.NONE],
        Resolution.QHD: [367, 277, Offset.NONE],
    })
    DEPOT_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "TeapotScreen.DEPOT_LAST_TILE", {
        Resolution.FHD: [1756, 909, Offset.NONE],
        Resolution.QHD: [2356, 1210, Offset.NONE],
    })
    DEPOT_KEY_HINT = PixelDef("", Position.R, AspectRatio.U, "TeapotScreen.DEPOT_KEY_HINT", {
        Resolution.FHD: [1668, 988, Offset.NONE],
        Resolution.QHD: [2250, 1319, Offset.NONE],
    })
    DEPOT_COLUMNS = 10
    DEPOT_ROWS = 5
    WHEEL_NOTCHES = 9

    PIXEL_VARIATION = 10

    @classmethod
    def All(cls) -> list:
        creationMarker = AllMarkers(
            PixelMarker([cls.OBTAIN_ALL_PILL, cls.OBTAIN_ALL_DISC], cls.PIXEL_VARIATION),
            OcrMarker(cls.CREATION_TITLE, "screen.creation_furnishings")
        )
        creation = CursorBackKeys("TeapotCreation", creationMarker, {QoLKey.SecondAction: cls.OBTAIN_ALL},
                                  KeyCaps.CORNER, {QoLKey.SecondAction: cls.OBTAIN_ALL_CAP})

        schematicsMarker = AllMarkers(
            PixelMarker([cls.SCHEMATICS_TAB, cls.FILTER_EDGE], cls.PIXEL_VARIATION),
            OcrMarker(cls.CREATION_TITLE, "screen.creation_furnishings")
        )
        schematics = CursorBackKeys("TeapotSchematics", schematicsMarker, {QoLKey.SecondAction: cls.FILTER},
                                    KeyCaps.CORNER, {QoLKey.SecondAction: cls.FILTER_CAP})

        filterPanelMarker = AllMarkers(
            PixelMarker([cls.CONFIRM_FILTER_PILL], cls.PIXEL_VARIATION),
            OcrMarker(cls.CONFIRM_FILTER_LABEL, "screen.confirm_filter")
        )
        filterPanel = ButtonKeys("TeapotFilterPanel", filterPanelMarker, {QoLKey.MainAction: cls.CONFIRM_FILTER},
                                 KeyCaps.CORNER, {QoLKey.MainAction: cls.CONFIRM_FILTER_CAP})

        spiritMarker = AllMarkers(
            PixelMarker([cls.RANK_BONUS_PILL, cls.RANK_BONUS_DISC], cls.PIXEL_VARIATION),
            OcrMarker(cls.SPIRIT_TITLE, "screen.companions_hosted")
        )
        spirit = CursorBackKeys("TeapotSpirit", spiritMarker,
                                {QoLKey.MainAction: cls.CAULDRON, QoLKey.SecondAction: cls.COMPANION_REWARD},
                                KeyCaps.CORNER,
                                {QoLKey.MainAction: cls.CAULDRON_CAP, QoLKey.SecondAction: cls.COMPANION_REWARD_CAP})

        depotMarker = AllMarkers(
            PixelMarker([cls.DEPOT_Q_CAP, cls.DEPOT_E_CAP], cls.PIXEL_VARIATION),
            OcrMarker(cls.DEPOT_EXCHANGE, "screen.exchange")
        )
        depot = ItemGrid("TeapotDepot", depotMarker, cls.DEPOT_FIRST_TILE, cls.DEPOT_LAST_TILE,
                         cls.DEPOT_COLUMNS, cls.DEPOT_ROWS, KeyCaps.WasdHint(cls.DEPOT_KEY_HINT), cls.WHEEL_NOTCHES)

        return [creation, schematics, filterPanel, spirit, depot]
