from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.Legs import Legs
from gi_automaton.teleport.Anchor import Anchor


class Itinerary:
    @staticmethod
    def Run(stops):
        Logger.Log("+=+=+ Itinerary +=+=+", LogLevel.DEBUG)
        anchorKey = 0
        place = ""
        allDone = True
        for stop in stops:
            StatusOverlay.Step("Going to " + stop.place)
            reached, anchorKey, place = Itinerary.GoTo(stop, anchorKey, place)
            if not reached:
                Logger.Log("Itinerary: could not reach " + stop.place, LogLevel.DEBUG)
                allDone = False
                continue
            StatusOverlay.Step("At " + stop.place)
            action = stop.action
            if not action():
                Logger.Log("Itinerary: action failed at " + stop.place, LogLevel.DEBUG)
                allDone = False
                anchorKey = 0
                place = ""
        return allDone

    # AHK takes anchorKey and place by reference; here they come back as (reached, anchorKey, place)
    @staticmethod
    def GoTo(stop, anchorKey, place):
        for candidate in stop.anchors:
            if (
                (Legs.KeyOf(candidate) == anchorKey)
                and Legs.Has(candidate, place, stop.place)
                and Legs.Walk(candidate, place, stop.place)
            ):
                return True, anchorKey, stop.place
            if not Legs.Has(candidate, Legs.START, stop.place):
                continue
            if not Anchor.Teleport(candidate):
                continue
            anchorKey = Legs.KeyOf(candidate)
            place = Legs.START
            if Legs.Walk(candidate, Legs.START, stop.place):
                return True, anchorKey, stop.place
        return False, 0, ""
