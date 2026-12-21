import re

from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.teleport.Anchor import Anchor


class Legs:
    START = "Waypoint"
    PLACES = {"Craft": "CraftingBench", "Kath": "Kath", "Forge": "Forge"}
    _cache = None
    _registered = []

    @staticmethod
    def Register(anchorClass):
        Legs._registered.append(anchorClass)
        Legs._cache = None

    @staticmethod
    def KeyOf(anchorRef):
        return anchorRef if isinstance(anchorRef, int) else anchorRef.__name__

    @staticmethod
    def Has(anchorRef, origin, dest):
        table = Legs.Table()
        key = Legs.KeyOf(anchorRef)
        return (key in table) and (origin in table[key]) and (dest in table[key][origin])

    @staticmethod
    def Walk(anchorRef, origin, dest):
        Logger.Log(f"Leg: {Anchor.NameOf(anchorRef)} {origin} -> {dest}", LogLevel.DEBUG)
        if origin != Legs.START:
            WorldMovement.ResetCamera()
        return Legs.Table()[Legs.KeyOf(anchorRef)][origin][dest]()

    @staticmethod
    def Anchors(dest):
        anchors = []
        for key, origins in Legs.Table().items():
            if isinstance(key, int) and (Legs.START in origins) and (dest in origins[Legs.START]):
                anchors.append(key)
        # AHK Maps enumerate integer keys in ascending order
        return sorted(anchors)

    @staticmethod
    def Table():
        if Legs._cache:
            return Legs._cache

        table = {}
        Legs._AddNationLegs(table)
        Legs._AddClassLegs(table)
        Legs._cache = table
        return table

    @staticmethod
    def _AddNationLegs(table):
        from gi_automaton.movement.dailies.CraftingBenchMovement import CraftingBenchMovement
        from gi_automaton.movement.dailies.ForgeMovement import ForgeMovement
        from gi_automaton.movement.dailies.KathMovement import KathMovement

        destNames = "|".join(Legs.PLACES.keys())
        placeNames = "".join(f"|{place}" for place in Legs.PLACES.values())
        anchorNames = "|".join(Anchor.NAMES.values())
        pattern = f"^WalkTo({destNames})From({anchorNames})({Legs.START}{placeNames})$"

        for provider in [CraftingBenchMovement, ForgeMovement, KathMovement]:
            for name in list(vars(provider)):
                if not re.match(r"^WalkTo\w+From\w+$", name):
                    continue
                parts = re.match(pattern, name)
                if not parts:
                    Logger.Log(f"Leg name not understood: {name}", LogLevel.WARN)
                    continue
                Legs._Add(table, Anchor.FromName(parts[2]), parts[3], Legs.PLACES[parts[1]], getattr(provider, name))

    @staticmethod
    def _AddClassLegs(table):
        for anchorClass in Legs._registered:
            for name in list(vars(anchorClass)):
                parts = re.match(r"^WalkTo(\w+?)From(\w+)$", name)
                if parts:
                    Legs._Add(table, Legs.KeyOf(anchorClass), parts[2], parts[1], getattr(anchorClass, name))

    @staticmethod
    def _Add(table, key, origin, dest, leg):
        table.setdefault(key, {}).setdefault(origin, {})[dest] = leg
