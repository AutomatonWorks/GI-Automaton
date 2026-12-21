from types import SimpleNamespace

from automaton_commons.LibCommon import Drag, SendKey, ZoomIn, ZoomOut
from automaton_commons.screen.capture.LibScreen import AspectRatio, GetGameCenter, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import OpenByKey
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.Constants import Nation
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.movement.Itinerary import Itinerary
from gi_automaton.movement.Legs import Legs
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep
from yorha.vision.PixelGroup import AnyOf


class SumeruDesertPyramid:
    TELEPORT_POINT = PixelDef("", Position.L, AspectRatio.U, "SumeruDesertPyramid.TELEPORT_POINT", {
        Resolution.FHD: [815, 505, Offset.NONE],
        Resolution.QHD: [1060, 656, Offset.NONE],
    })

    @classmethod
    def Teleport(cls):
        OpenByKey(MapNavigation.MAP_KEY, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        ZoomOut()
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.SUMERU)
        center = GetGameCenter()
        Drag([center[0] - 400, center[1] + 400], [center[0] + 400, center[1] - 400], 50)
        Sleep(500)
        ZoomIn(20)
        MapNavigation.TeleportTo(cls.TELEPORT_POINT)
        return True

    @staticmethod
    def WalkToArtifact1FromWaypoint():
        SendKey(Key.MoveForward, 8400)
        Sleep(500)
        SendKey(Key.MoveRight, 2950)
        return True

    # Not recorded yet: the Unrecorded prefix keeps Legs from registering it. Drop the prefix once it has a route.
    @staticmethod
    def UnrecordedWalkToArtifact2FromArtifact1():
        pass

    @staticmethod
    def PressFFiveTimes():
        for _ in range(5):
            SendKey(Key.Interact, 50)
            Sleep(300)
        return True

    @classmethod
    def Route(cls, action=0):
        if not action:
            action = cls.PressFFiveTimes
        return Itinerary.Run([
            SimpleNamespace(place="Artifact1", anchors=[cls], action=action),
            SimpleNamespace(place="Artifact2", anchors=[cls], action=action),
        ])


Legs.Register(SumeruDesertPyramid)
