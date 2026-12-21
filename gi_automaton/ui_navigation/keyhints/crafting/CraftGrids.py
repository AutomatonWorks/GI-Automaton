from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.dailies.Forge import Forge
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class CraftGrids:

    # Selected tab of the forge: cream here, slate when it is the other one
    FORGE_MATERIALS_TAB = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "CraftGrids.FORGE_MATERIALS_TAB", {
        Resolution.FHD: [168, 134, Offset.NONE],
        Resolution.QHD: [224, 179, Offset.NONE],
    })
    # Gold bar under the first of the top tabs
    CRAFT_TAB = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "CraftGrids.CRAFT_TAB", {
        Resolution.FHD: [1183, 93, Offset.NONE],
        Resolution.QHD: [1591, 125, Offset.NONE],
    })
    # Gold bar under the second (middle) top tab
    CONVERT_TAB = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "CraftGrids.CONVERT_TAB", {
        Resolution.FHD: [1280, 93, Offset.NONE],
        Resolution.QHD: [1720, 125, Offset.NONE],
    })

    CRAFT_TITLE = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.CRAFT_TITLE", {
        Resolution.FHD: [200, 30, 450, 64, Offset.NONE],
        Resolution.QHD: [270, 40, 600, 85, Offset.NONE],
    })

    FORGE_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.FORGE_FIRST_TILE", {
        Resolution.FHD: [182, 291, Offset.NONE],
        Resolution.QHD: [243, 387, Offset.NONE],
    })
    FORGE_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.FORGE_LAST_TILE", {
        Resolution.FHD: [754, 806, Offset.NONE],
        Resolution.QHD: [1006, 1075, Offset.NONE],
    })
    CRAFT_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.CRAFT_FIRST_TILE", {
        Resolution.FHD: [182, 269, Offset.NONE],
        Resolution.QHD: [243, 358, Offset.NONE],
    })
    CRAFT_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.CRAFT_LAST_TILE", {
        Resolution.FHD: [754, 783, Offset.NONE],
        Resolution.QHD: [1006, 1044, Offset.NONE],
    })

    KEY_HINT = PixelDef("", Position.L, AspectRatio.U, "CraftGrids.KEY_HINT", {
        Resolution.FHD: [908, 988, Offset.NONE],
        Resolution.QHD: [1211, 1319, Offset.NONE],
    })
    WHEEL_NOTCHES = 9
    PIXEL_VARIATION = 10

    # AHK held the three ItemGrids as statics; QuantityKeys shares their markers, so those stay here and the
    # grids are built in All(), after each settings save, because their hint shows QoL keys.
    # The queue tab, slate while Materials is selected, tells the forge from the shop (same gold title, cream first tab)
    FORGE_MARKER = PixelMarker([Game.UI.FORGE_TITLE, FORGE_MATERIALS_TAB, Forge.QUEUE_TAB], PIXEL_VARIATION)
    # The pixels alone also match the Battle Pass (same menu logo, gold bar under its first tab)
    CRAFT_MARKER = AllMarkers(PixelMarker([CraftingBench.TITLE, CRAFT_TAB], PIXEL_VARIATION),
                              OcrMarker(CRAFT_TITLE, "screen.craft"))
    # Same grid as Craft; the pixels alone also match the Battle Pass missions tab
    CONVERT_MARKER = AllMarkers(PixelMarker([CraftingBench.TITLE, CONVERT_TAB], PIXEL_VARIATION),
                                OcrMarker(CRAFT_TITLE, "screen.convert"))

    @classmethod
    def All(cls) -> list:
        wasdHint = KeyCaps.WasdHint(cls.KEY_HINT)
        forge = ItemGrid("Forge", cls.FORGE_MARKER, cls.FORGE_FIRST_TILE, cls.FORGE_LAST_TILE, 5, 4, wasdHint,
                         cls.WHEEL_NOTCHES)
        craft = ItemGrid("Craft", cls.CRAFT_MARKER, cls.CRAFT_FIRST_TILE, cls.CRAFT_LAST_TILE, 5, 4, wasdHint,
                         cls.WHEEL_NOTCHES)
        convert = ItemGrid("Convert", cls.CONVERT_MARKER, cls.CRAFT_FIRST_TILE, cls.CRAFT_LAST_TILE, 5, 4, wasdHint,
                           cls.WHEEL_NOTCHES)
        return [forge, craft, convert]
