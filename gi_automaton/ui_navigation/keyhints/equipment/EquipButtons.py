from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.equipment.EquipGrids import EquipGrids
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps
from gi_automaton.ui_navigation.keyhints.SlidingButtonKeys import SlidingButtonKeys


# T locks the weapon or artifact shown on the character's equip screens. The lock sits under the item name,
# so it moves down a row per extra line of name; the positions below are for a one-line name.
class EquipButtons:

    WEAPON_LOCK = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.WEAPON_LOCK", {
        Resolution.FHD: [2418, 200, Offset.NONE],
        Resolution.QHD: [3250, 267, Offset.NONE],
    })
    WEAPON_LOCK_CAP = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.WEAPON_LOCK_CAP", {
        Resolution.FHD: [2397, 221, Offset.NONE],
        Resolution.QHD: [3222, 295, Offset.NONE],
    })
    # Inside the button, right of its icon: away from the cap, which is drawn over the button's left side
    WEAPON_LOCK_COLUMN = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.WEAPON_LOCK_COLUMN", {
        Resolution.FHD: [2429, 172, 2429, 345, Offset.NONE],
        Resolution.QHD: [3265, 230, 3265, 460, Offset.NONE],
    })
    ARTIFACT_LOCK = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.ARTIFACT_LOCK", {
        Resolution.FHD: [2373, 188, Offset.NONE],
        Resolution.QHD: [3189, 251, Offset.NONE],
    })
    ARTIFACT_LOCK_CAP = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.ARTIFACT_LOCK_CAP", {
        Resolution.FHD: [2352, 209, Offset.NONE],
        Resolution.QHD: [3161, 279, Offset.NONE],
    })
    ARTIFACT_LOCK_COLUMN = PixelDef("", Position.R, AspectRatio.U, "EquipButtons.ARTIFACT_LOCK_COLUMN", {
        Resolution.FHD: [2384, 165, 2384, 330, Offset.NONE],
        Resolution.QHD: [3205, 220, 3205, 440, Offset.NONE],
    })
    # Button fill when locked and when unlocked
    LOCK_FILLS = (0x495366, 0xCCDEDC)

    @classmethod
    def All(cls) -> list:
        weaponKeys = SlidingButtonKeys("EquipWeaponLock", EquipGrids.WEAPON_MARKER, QoLKey.ThirdAction,
                                       cls.WEAPON_LOCK, cls.WEAPON_LOCK_CAP, cls.WEAPON_LOCK_COLUMN, cls.LOCK_FILLS,
                                       KeyCaps.CORNER)
        artifactKeys = SlidingButtonKeys("EquipArtifactLock", EquipGrids.ARTIFACT_MARKER, QoLKey.ThirdAction,
                                         cls.ARTIFACT_LOCK, cls.ARTIFACT_LOCK_CAP, cls.ARTIFACT_LOCK_COLUMN,
                                         cls.LOCK_FILLS, KeyCaps.CORNER)
        return [weaponKeys, artifactKeys]
