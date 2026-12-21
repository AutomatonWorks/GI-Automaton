from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.inventory.BagTabs import BagTabMarker, BagTabs
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# WASD over the bag's 12-column grid on all nine tabs. Artifacts start a row of toggles lower
# and show their fifth row cut by the bottom bar; every other tab shares the Weapons layout.
class BagGrids:

    FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "BagGrids.FIRST_TILE", {
        Resolution.FHD: [241, 192, Offset.NONE],
        Resolution.QHD: [322, 257, Offset.NONE],
    })
    LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "BagGrids.LAST_TILE", {
        Resolution.FHD: [1781, 870, Offset.NONE],
        Resolution.QHD: [2400, 1158, Offset.NONE],
    })
    ARTIFACT_FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "BagGrids.ARTIFACT_FIRST_TILE", {
        Resolution.FHD: [241, 251, Offset.NONE],
        Resolution.QHD: [322, 336, Offset.NONE],
    })
    ARTIFACT_LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "BagGrids.ARTIFACT_LAST_TILE", {
        Resolution.FHD: [1781, 929, Offset.NONE],
        Resolution.QHD: [2400, 1236, Offset.NONE],
    })

    # Center of the row: level with the game's buttons, its right end under the grid's last column
    KEY_HINT = PixelDef("", Position.L, AspectRatio.U, "BagGrids.KEY_HINT", {
        Resolution.FHD: [1707, 1018, Offset.NONE],
        Resolution.QHD: [2303, 1355, Offset.NONE],
    })
    COLUMNS = 12
    ROWS = 5
    WHEEL_NOTCHES = 9

    @staticmethod
    def _TabsExcept(excluded):
        tabs = []
        for tab in range(1, BagTabs.COUNT + 1):
            if tab != excluded:
                tabs.append(tab)
        return tabs

    # Built after each settings save: the hint shows QoL keys.
    @classmethod
    def All(cls) -> list:
        wasdHint = KeyCaps.WasdRowHint(cls.KEY_HINT)
        items = ItemGrid("Bag", BagTabMarker(cls._TabsExcept(BagTabs.ARTIFACTS)),
                         cls.FIRST_TILE, cls.LAST_TILE, cls.COLUMNS, cls.ROWS, wasdHint, cls.WHEEL_NOTCHES)
        artifacts = ItemGrid("BagArtifacts", BagTabMarker([BagTabs.ARTIFACTS]),
                             cls.ARTIFACT_FIRST_TILE, cls.ARTIFACT_LAST_TILE, cls.COLUMNS, cls.ROWS, wasdHint,
                             cls.WHEEL_NOTCHES)
        return [items, artifacts]
