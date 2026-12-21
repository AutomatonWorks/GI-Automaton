from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.inventory.SelectedTileGlow import SelectedTileGlow
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class EquipGrids:

    WEAPON_TITLE = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.WEAPON_TITLE", {
        Resolution.FHD: [195, 19, 525, 75, Offset.NONE],
        Resolution.QHD: [260, 25, 700, 100, Offset.NONE],
    })
    # Two points on the cream sort pill at the bottom, checked before the OCR
    WEAPON_SORT_LEFT = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "EquipGrids.WEAPON_SORT_LEFT", {
        Resolution.FHD: [384, 996, Offset.NONE],
        Resolution.QHD: [516, 1328, Offset.NONE],
    })
    WEAPON_SORT_RIGHT = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "EquipGrids.WEAPON_SORT_RIGHT", {
        Resolution.FHD: [512, 1007, Offset.NONE],
        Resolution.QHD: [688, 1343, Offset.NONE],
    })
    WEAPON_COMPARE = PixelDef("0xDDD2C6", Position.R, AspectRatio.U, "EquipGrids.WEAPON_COMPARE", {
        Resolution.FHD: [2317, 56, Offset.NONE],
        Resolution.QHD: [3113, 75, Offset.NONE],
    })
    COMPARE_VARIATION = 20
    WEAPON_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.WEAPON_FIRST_TILE", {
        Resolution.FHD: [171, 213, Offset.NONE],
        Resolution.QHD: [228, 285, Offset.NONE],
    })
    WEAPON_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.WEAPON_LAST_TILE", {
        Resolution.FHD: [596, 885, Offset.NONE],
        Resolution.QHD: [795, 1181, Offset.NONE],
    })

    # The artifact screen has no title, but only it has this button.
    ARTIFACT_TITLE = PixelDef("", Position.R, AspectRatio.U, "EquipGrids.ARTIFACT_TITLE", {
        Resolution.FHD: [2016, 21, 2204, 75, Offset.NONE],
        Resolution.QHD: [2715, 28, 2965, 100, Offset.NONE],
    })
    # The button is a gold gradient: one point at each end, checked before the OCR
    ARTIFACT_BUTTON_LEFT = PixelDef("0xD9B97F", Position.R, AspectRatio.U, "EquipGrids.ARTIFACT_BUTTON_LEFT", {
        Resolution.FHD: [2045, 36, Offset.NONE],
        Resolution.QHD: [2748, 48, Offset.NONE],
    })
    ARTIFACT_BUTTON_RIGHT = PixelDef("0xE4D298", Position.R, AspectRatio.U, "EquipGrids.ARTIFACT_BUTTON_RIGHT", {
        Resolution.FHD: [2176, 47, Offset.NONE],
        Resolution.QHD: [2924, 63, Offset.NONE],
    })
    ARTIFACT_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.ARTIFACT_FIRST_TILE", {
        Resolution.FHD: [171, 201, Offset.NONE],
        Resolution.QHD: [228, 268, Offset.NONE],
    })
    ARTIFACT_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.ARTIFACT_LAST_TILE", {
        Resolution.FHD: [596, 873, Offset.NONE],
        Resolution.QHD: [795, 1164, Offset.NONE],
    })

    KEY_HINT = PixelDef("", Position.L, AspectRatio.U, "EquipGrids.KEY_HINT", {
        Resolution.FHD: [763, 979, Offset.NONE],
        Resolution.QHD: [1018, 1305, Offset.NONE],
    })
    PIXEL_VARIATION = 10
    WHEEL_NOTCHES = 9

    # Shared with EquipButtons
    WEAPON_MARKER = AllMarkers(PixelMarker([WEAPON_SORT_LEFT, WEAPON_SORT_RIGHT], PIXEL_VARIATION),
                               PixelMarker([WEAPON_COMPARE], COMPARE_VARIATION),
                               OcrMarker(WEAPON_TITLE, "screen.weapon_selection"))
    ARTIFACT_MARKER = AllMarkers(PixelMarker([ARTIFACT_BUTTON_LEFT, ARTIFACT_BUTTON_RIGHT], PIXEL_VARIATION),
                                 OcrMarker(ARTIFACT_TITLE, "screen.artifact_recommendations"))

    # Built after each settings save: the hint shows QoL keys.
    @classmethod
    def All(cls) -> list:
        wasdHint = KeyCaps.WasdHint(cls.KEY_HINT)
        weapons = ItemGrid("Weapons", cls.WEAPON_MARKER, cls.WEAPON_FIRST_TILE, cls.WEAPON_LAST_TILE, 4, 5, wasdHint,
                           cls.WHEEL_NOTCHES, SelectedTileGlow.Find)
        artifacts = ItemGrid("Artifacts", cls.ARTIFACT_MARKER, cls.ARTIFACT_FIRST_TILE, cls.ARTIFACT_LAST_TILE, 4, 5,
                             wasdHint, cls.WHEEL_NOTCHES, SelectedTileGlow.Find)
        return [weapons, artifacts]
