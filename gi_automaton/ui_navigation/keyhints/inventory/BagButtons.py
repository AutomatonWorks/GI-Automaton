from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.CursorBackKeys import CursorBackKeys
from gi_automaton.ui_navigation.keyhints.inventory.BagTabs import BagTabMarker, BagTabs
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# T locks the selected weapon or artifact; R opens Salvage on the Artifacts tab.
# The artifact panel has a star button where the weapon panel has its lock, so the locks differ.
class BagButtons:

    WEAPON_LOCK = PixelDef("", Position.R, AspectRatio.U, "BagButtons.WEAPON_LOCK", {
        Resolution.FHD: [2321, 441, Offset.NONE],
        Resolution.QHD: [3123, 589, Offset.NONE],
    })
    WEAPON_LOCK_CAP = PixelDef("", Position.R, AspectRatio.U, "BagButtons.WEAPON_LOCK_CAP", {
        Resolution.FHD: [2300, 462, Offset.NONE],
        Resolution.QHD: [3095, 617, Offset.NONE],
    })
    ARTIFACT_LOCK = PixelDef("", Position.R, AspectRatio.U, "BagButtons.ARTIFACT_LOCK", {
        Resolution.FHD: [2264, 441, Offset.NONE],
        Resolution.QHD: [3046, 589, Offset.NONE],
    })
    ARTIFACT_LOCK_CAP = PixelDef("", Position.R, AspectRatio.U, "BagButtons.ARTIFACT_LOCK_CAP", {
        Resolution.FHD: [2243, 462, Offset.NONE],
        Resolution.QHD: [3018, 617, Offset.NONE],
    })
    SALVAGE = PixelDef("", Position.L, AspectRatio.U, "BagButtons.SALVAGE", {
        Resolution.FHD: [729, 1017, Offset.NONE],
        Resolution.QHD: [973, 1356, Offset.NONE],
    })
    # Bottom-left of the button's vase icon
    SALVAGE_CAP = PixelDef("", Position.L, AspectRatio.U, "BagButtons.SALVAGE_CAP", {
        Resolution.FHD: [619, 1035, Offset.NONE],
        Resolution.QHD: [824, 1381, Offset.NONE],
    })

    @classmethod
    def All(cls) -> list:
        weaponKeys = CursorBackKeys("BagWeapons", BagTabMarker([BagTabs.WEAPONS]),
                                    {QoLKey.ThirdAction: cls.WEAPON_LOCK}, KeyCaps.CORNER,
                                    {QoLKey.ThirdAction: cls.WEAPON_LOCK_CAP})
        artifactKeys = CursorBackKeys("BagArtifactButtons", BagTabMarker([BagTabs.ARTIFACTS]),
                                      {QoLKey.ThirdAction: cls.ARTIFACT_LOCK, QoLKey.SecondAction: cls.SALVAGE},
                                      KeyCaps.CORNER,
                                      {QoLKey.ThirdAction: cls.ARTIFACT_LOCK_CAP, QoLKey.SecondAction: cls.SALVAGE_CAP})
        return [weaponKeys, artifactKeys]
