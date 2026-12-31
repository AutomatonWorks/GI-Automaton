from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.dailies.Forge import Forge
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.keyhints.crafting.CraftGrids import CraftGrids
from gi_automaton.ui_navigation.keyhints.CursorBackKeys import CursorBackKeys
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class ForgeScreen(CursorBackKeys):

    # Cream of the bottom-left button above its icon, whatever the label says
    BUTTON_PILL = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "ForgeScreen.BUTTON_PILL", {
        Resolution.FHD: [225, 997, Offset.NONE],
        Resolution.QHD: [300, 1329, Offset.NONE],
    })
    # Dark disc of that icon; the mailbox has cream there too but its icon sits further right
    BUTTON_DISC = PixelDef("0x313131", Position.L, AspectRatio.U, "ForgeScreen.BUTTON_DISC", {
        Resolution.FHD: [136, 1017, Offset.NONE],
        Resolution.QHD: [181, 1355, Offset.NONE],
    })
    BUTTON = PixelDef("", Position.L, AspectRatio.U, "ForgeScreen.BUTTON", {
        Resolution.FHD: [151, 1017, Offset.NONE],
        Resolution.QHD: [201, 1355, Offset.NONE],
    })
    CAP = PixelDef("", Position.L, AspectRatio.U, "ForgeScreen.CAP", {
        Resolution.FHD: [133, 1035, Offset.NONE],
        Resolution.QHD: [176, 1380, Offset.NONE],
    })
    PIXEL_VARIATION = 10

    def __init__(self, name, marker) -> None:
        super().__init__(name, marker, {QoLKey.SecondAction: ForgeScreen.BUTTON}, KeyCaps.CORNER,
                         {QoLKey.SecondAction: ForgeScreen.CAP})

    @staticmethod
    def All() -> list:
        # Without the slate tab the title probe matches the gold "Search" of filter panels
        forgeMaterials = PixelMarker([Game.UI.FORGE_TITLE, Forge.QUEUE_TAB, ForgeScreen.BUTTON_PILL,
                                      ForgeScreen.BUTTON_DISC], ForgeScreen.PIXEL_VARIATION)
        forgeQueue = PixelMarker([Game.UI.FORGE_TITLE, Forge.MATERIALS_TAB, ForgeScreen.BUTTON_PILL,
                                  ForgeScreen.BUTTON_DISC], ForgeScreen.PIXEL_VARIATION)
        craft = AllMarkers(
            PixelMarker([CraftingBench.TITLE, CraftGrids.CRAFT_TAB, ForgeScreen.BUTTON_PILL], ForgeScreen.PIXEL_VARIATION),
            OcrMarker(CraftGrids.CRAFT_TITLE, "screen.craft")
        )
        return [
            ForgeScreen("ForgeMaterials", forgeMaterials),
            ForgeScreen("ForgeQueue", forgeQueue),
            ForgeScreen("CraftScreen", craft),
        ]
