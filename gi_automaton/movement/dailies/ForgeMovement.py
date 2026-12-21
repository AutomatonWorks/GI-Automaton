from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.Legs import Legs
from gi_automaton.teleport.Anchor import Anchor


class ForgeMovement:
    # Not recorded yet: the Unrecorded prefix keeps Legs from registering it. Drop the prefix once it has a route.
    @staticmethod
    def UnrecordedWalkToForgeFromLiyueWaypoint():
        pass

    @staticmethod
    def WalkToForge(selectedNation):
        Logger.Log("+=+=+ WalkToForge +=+=+", LogLevel.DEBUG)
        if not Legs.Has(selectedNation, Legs.START, "Forge"):
            raise RuntimeError("Not implemented for this Nation yet.")

        if Legs.Walk(selectedNation, Legs.START, "Forge"):
            Logger.Log("Forge was found.", LogLevel.DEBUG)
            return True
        Logger.Log("Forge was NOT found.", LogLevel.DEBUG)
        return False

    @staticmethod
    def ToNationForge(selectedNation):
        Logger.Log("+=+=+ ToNationForge +=+=+", LogLevel.DEBUG)
        if not Anchor.Teleport(selectedNation):
            return False
        return ForgeMovement.WalkToForge(selectedNation)
