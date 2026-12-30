import traceback
from types import SimpleNamespace

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.dailies.CraftingBench import CraftingBench
from gi_automaton.dailies.Forge import Forge
from gi_automaton.dailies.Katherine import Katherine
from gi_automaton.movement.Itinerary import Itinerary
from gi_automaton.types.DailyNation import DailyNation
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport, Report

# =======================================
# Dailies orchestrator
# -
# Plans a trip over the places that still have something to do (CraftingBench, Kath, Forge) and
# runs it through Itinerary. A place whose lock is held is left out of the trip, so a locked
# bench costs no teleport and Kath is reached straight from its own anchor.
# =======================================


class Dailies:
    PLACES = ["CraftingBench", "Kath", "Forge"]
    PLACE_LOCKS = {
        "CraftingBench": [Lock.CRAFT_RESIN],
        "Kath": [Lock.KATH_DAILIES, Lock.KATH_EXPEDITIONS],
        "Forge": [Lock.FORGE_QUEUE],
    }

    # Places whose action started in the current DoDailies run.
    reachedPlaces = {}

    @classmethod
    def DoDailies(cls):
        Logger.Log("+++ DoDailies Start", LogLevel.DEBUG)

        actions = {
            "CraftingBench": cls.CraftResin,
            "Kath": cls.ClaimKath,
            "Forge": cls.CraftOre,
        }
        stops = []
        for place in cls.PLACES:
            if cls.IsPlaceLocked(place):
                Logger.Log("Dailies: " + place + " is locked, skipping it", LogLevel.DEBUG)
                GlobalReport.AddItem("locked", cls.ReportOf(place), Report.ALREADY_CLAIMED)
                continue
            anchors = DailyNation.Candidates(place)
            if len(anchors) > 0:
                stops.append(SimpleNamespace(place=place, anchors=anchors, action=actions[place]))

        cls.reachedPlaces = {}
        try:
            if not Itinerary.Run(stops):
                cls._ReportUnreachedStops(stops)
            GlobalReport.EndReport()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 1000, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
        Logger.Log("+++ DoDailies End", LogLevel.DEBUG)

    # Itinerary only logs a stop it could not reach (in DEBUG), so the report names it here.
    @classmethod
    def _ReportUnreachedStops(cls, stops):
        for stop in stops:
            if stop.place not in cls.reachedPlaces:
                GlobalReport.AddItem("failed", cls.ReportOf(stop.place), Locale.Get("dailies.not_reached"))

    @classmethod
    def IsPlaceLocked(cls, place):
        for lockId in cls.PLACE_LOCKS[place]:
            if Lock.IsUnlocked(lockId):
                return False
        return True

    @staticmethod
    def ReportOf(place):
        if place == "CraftingBench":
            return Report.RESIN
        if place == "Kath":
            return Report.KATH
        if place == "Forge":
            return Report.FORGE

    @classmethod
    def CraftResin(cls):
        cls.reachedPlaces["CraftingBench"] = True
        StatusOverlay.Step(Locale.Get("dailies.step_crafting_resin"))
        if not CraftingBench.OpenCraftingBench():
            GlobalReport.AddItem("failed", Report.RESIN)
            return False
        return CraftingBench.DoDailyCraft()

    @classmethod
    def ClaimKath(cls):
        cls.reachedPlaces["Kath"] = True
        StatusOverlay.Step(Locale.Get("step.katherine"))
        done = Katherine.OpenKath() and Katherine.DoKath()
        if done:
            GlobalReport.AddItem("done", Report.KATH)
        else:
            GlobalReport.AddItem("failed", Report.KATH)
        return done

    @classmethod
    def CraftOre(cls):
        cls.reachedPlaces["Forge"] = True
        StatusOverlay.Step(Locale.Get("step.forge"))
        done = Forge.OpenForge() and Forge.DoForge()
        if done:
            GlobalReport.AddItem("done", Report.FORGE)
        else:
            GlobalReport.AddItem("failed", Report.FORGE)
        return done
