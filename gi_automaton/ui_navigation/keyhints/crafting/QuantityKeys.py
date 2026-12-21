from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.crafting.CraftGrids import CraftGrids
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Craft, Convert and Forge draw the quantity slider in the same place
class QuantityKeys(ButtonKeys):

    MINUS_CAP = PixelDef("", Position.C, AspectRatio.U, "QuantityKeys.MINUS_CAP", {
        Resolution.FHD: [1376, 691, Offset.NONE],
        Resolution.QHD: [1848, 919, Offset.NONE],
    })
    PLUS_CAP = PixelDef("", Position.C, AspectRatio.U, "QuantityKeys.PLUS_CAP", {
        Resolution.FHD: [1909, 691, Offset.NONE],
        Resolution.QHD: [2565, 919, Offset.NONE],
    })

    def __init__(self, name, marker) -> None:
        super().__init__(name, marker,
                         {QoLKey.Decrease: CraftingBench.SLIDER_MINUS, QoLKey.Increase: CraftingBench.SLIDER_PLUS},
                         KeyCaps.CORNER,
                         {QoLKey.Decrease: QuantityKeys.MINUS_CAP, QoLKey.Increase: QuantityKeys.PLUS_CAP})

    @staticmethod
    def All() -> list:
        return [
            QuantityKeys("CraftQuantity", CraftGrids.CRAFT_MARKER),
            QuantityKeys("ConvertQuantity", CraftGrids.CONVERT_MARKER),
            QuantityKeys("ForgeQuantity", CraftGrids.FORGE_MARKER),
        ]
