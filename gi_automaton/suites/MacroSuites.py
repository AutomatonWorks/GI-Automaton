import traceback

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Hotkey, Sleep, TargetError

# =======================================
# Macro functions - For in-game usage
# =======================================

class MacroSuites:

    lastBindingState = ""
    boundLootKey = ""
    lastBindingError = ""

    # PixelColor.Wait spins for the whole timeout on a miss, stalling hotkey threads
    PIXEL_CHECK_MS = 15

    @classmethod
    def ConfigureContextualBindings(cls):
        try:
            from gi_automaton.fishing.Fishing import Fishing
            from gi_automaton.lazy_macros.BasicAuto import BasicAuto
            from gi_automaton.ui_navigation.Game import Game
            from gi_automaton.ui_navigation.keyhints.dialogue.HiddenDialogueUi import HiddenDialogueUi
            from gi_automaton.ui_navigation.Navigation import Back

            inGame = 1 if Game.UI.PAIMON_ICON.Wait(cls.PIXEL_CHECK_MS, 0, False) else 0
            if inGame:
                ScreenKeys.Disable()
                HiddenDialogueUi.Forget()
            else:
                ScreenKeys.Refresh()
            shooterMode = Game.UI.AIMING_PROMPT.Wait(cls.PIXEL_CHECK_MS, 0, False)
            specialMode = "TPS" if shooterMode else ("Fishing" if Fishing.IsRunning() else "")
            BasicAuto.AutoDisableContext(specialMode != "", specialMode)
            cls.lastBindingError = ""
            contextState = "On" if BasicAuto.ContextActionOn else "Off"
            lootKey = BasicAuto.LootHoldKey()
            bindingState = f"{inGame}-{contextState}-{lootKey}"
            if bindingState == cls.lastBindingState:
                return
            cls.lastBindingState = bindingState
            # another account can have another Interact key
            if cls.boundLootKey not in ("", lootKey):
                Hotkey("~$*" + cls.boundLootKey, lambda *_: BasicAuto.LootPress(), "Off")
            cls.boundLootKey = lootKey
            contextHotkey = BasicAuto.ContextActionHotkey()

            if inGame:
                if contextHotkey != "":
                    Hotkey(contextHotkey, lambda *_: BasicAuto.StrongAttack(), contextState)
                if lootKey != "":
                    Hotkey("~$*" + lootKey, lambda *_: BasicAuto.LootPress(), "On")
                    BasicAuto.ResumeLootIfHeld(lootKey)
            else:
                # Enable right click to go back in menus if we're in a menu
                if contextHotkey != "":
                    Hotkey(contextHotkey, lambda *_: Back.Once(), contextState)
                if lootKey != "":
                    Hotkey("~$*" + lootKey, lambda *_: BasicAuto.LootPress(), "Off")
        except Exception as bindError:
            # Catching all to prevent raising exceptions when locking the screen; each new error is logged once.
            # A lost capture or game window is expected there; anything else is a bug and must show at INFO.
            frame = traceback.extract_tb(bindError.__traceback__)[-1]
            where = f"{bindError} ({frame.filename}:{frame.lineno})"
            if where != cls.lastBindingError:
                cls.lastBindingError = where
                expected = isinstance(bindError, (OSError, TargetError))
                Logger.Log("Contextual bindings: " + where, (LogLevel.DEBUG if expected else LogLevel.ERROR))
            return False

    @staticmethod
    def HandleCurrentContext():
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards
        from gi_automaton.ui_navigation.Game import Game

        Logger.Log("Handling Current Context", LogLevel.DEBUG)
        if IsInScreen(Game.UI.IN_GAME, 25):
            BattlePass.ClaimBattlePass()
        elif IsInScreen(Miliastra.PAIMON_ICON, 25):
            MiliastraRewards.ClaimBattlePass()
        else:
            Logger.Log("No action possible in current context", LogLevel.DEBUG)

    # First step of a mode that spends resin. Leaves the Handbook open on its Domains tab.
    @staticmethod
    def ReadResin() -> None:
        from gi_automaton.types.State import State
        from gi_automaton.ui_navigation.Handbook import Handbook

        gameState = State.GetInstance()
        StatusOverlay.Step(Locale.Get("step.reading_resin"))
        Handbook.OpenOnDomains()
        resin, condensed = Handbook.ReadResinBar()
        gameState.SetOcrResin(resin)
        gameState.SetCondensedResin(condensed)
        gameState.SetResin(0 if (resin is None) else resin)

    # Reads the resin and opens the stage picker on it, the Handbook stays open behind it. False when the user closes it.
    @classmethod
    def _PickStage(cls) -> bool:
        from automaton_commons.gui.menus.StageSelectCore import RunStageSelect
        from gi_automaton.ui_navigation.Game import Game

        cls.ReadResin()
        StatusOverlay.Step(Locale.Get("step.picking_stage"))
        if RunStageSelect():
            return True
        # The Handbook closes slowly, and a second Esc would open the pause menu
        BackToScreen(Game.UI.IN_GAME, 10, 2000, 300)
        return False

    @classmethod
    def GoToStage(cls) -> None:
        if cls._PickStage():
            cls.RunPickedStage()

    # What the picker's Start does. State holds the pick: GetStageTypeID, GetStageID, GetRuns (the resin of each run),
    # GetCondensedRuns and GetTeamPreset (0 is the team selected in the game).
    @staticmethod
    def RunPickedStage() -> None:
        from gi_automaton.teleport.Teleportation import Teleportation
        from gi_automaton.types.StageDatabase import StageDatabase
        from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
        from gi_automaton.types.State import State

        pick = (State.GetInstance().GetStageTypeID(), State.GetInstance().GetStageID())
        stageDB = StageDatabase.GetInstance()
        domain = stageDB.GetDomain(*pick)
        StatusOverlay.Step(Locale.Get("step.teleporting_to_stage"))
        option = StageTypeDatabase.GetInstance().GetDomainOption(pick[0])
        if not Teleportation.ToDomain(option, domain, stageDB.GetOtherDomains(*pick)):
            raise RuntimeError(Locale.Get("navigation.couldnt_reach").format(place=domain))
        # The character stands at the domain's door with its prompt up: the runs start here

    @classmethod
    def MiliastraCombo(cls, msgBoxInfo: bool = True):
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
        from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards

        if msgBoxInfo:
            GlobalReport.Clear()
        dailyWasFree = Lock.IsUnlocked(Lock.MILIASTRA_DAILY)
        extraWasFree = Lock.IsUnlocked(Lock.MILIASTRA_EXTRA)
        farmsExp = MiliastraFarm.IsExperienceEnabled()
        expIsDone = (not farmsExp) or Lock.IsLocked(Lock.MILIASTRA_WEEKLY_EXP)
        Miliastra.levelCapped = False
        # Already in the lobby it still claims whatever is left, but it does not go in for that
        if (not dailyWasFree) and expIsDone and (not IsInScreen(Miliastra.PAIMON_ICON, 200)):
            Logger.Log("Nothing left to do in Miliastra, not entering", LogLevel.DEBUG)
            skippedKey = "report.miliastra_skipped_all" if farmsExp else "report.miliastra_skipped_dailies"
            GlobalReport.AddItem("locked", Report.MILIASTRA, Locale.Get(skippedKey))
        else:
            if dailyWasFree:
                if farmsExp:
                    MiliastraFarm.CheckExpBeforeStages()
                StatusOverlay.Step(Locale.Get("step.raiment_collection"))
                MiliastraFarm.FarmRaimentCollection()
            else:
                StatusOverlay.Step(Locale.Get("step.pending_rewards"))
                MiliastraRewards.ClaimPendingRewards()
            counter = -1
            if farmsExp:
                StatusOverlay.Step(Locale.Get("step.farming_exp"))
                counter = MiliastraFarm.FarmExperience()
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            MiliastraRewards.ClaimBattlePass()
            if msgBoxInfo:
                Miliastra.LeaveMiliastra()
            cls.ReportMiliastra(dailyWasFree, extraWasFree, counter, farmsExp and Miliastra.levelCapped)
        if msgBoxInfo:
            GlobalReport.AddItem("info", Report.MACRO, Report.MILIASTRA_COMBO)
            GlobalReport.EndReport()

    # What the Miliastra run did, judged by which locks it took.
    @staticmethod
    def ReportMiliastra(dailyWasFree, extraWasFree, rounds: int = -1, levelCapped: bool = False):
        if not dailyWasFree:
            GlobalReport.AddItem("locked", Report.MILIASTRA_DAILIES, Report.ALREADY_CLAIMED)
        elif Lock.IsLocked(Lock.MILIASTRA_DAILY):
            GlobalReport.AddItem("done", Report.MILIASTRA_DAILIES)
        else:
            GlobalReport.AddItem("failed", Report.MILIASTRA_DAILIES)
        if extraWasFree and Lock.IsLocked(Lock.MILIASTRA_EXTRA):
            GlobalReport.AddItem("done", Report.MILIASTRA_EXTRA)
        if rounds > 0:
            GlobalReport.AddItem("done", Report.MILIASTRA_EXP, Locale.Get("report.miliastra_rounds").format(rounds=rounds))
        elif (rounds == 0) and (not levelCapped):
            GlobalReport.AddItem("nothing", Report.MILIASTRA_EXP, Locale.Get("report.miliastra_nothing_to_farm"))
        if levelCapped:
            GlobalReport.AddItem("info", Report.MILIASTRA_EXP, Locale.Get("report.miliastra_level_cap"))

    @staticmethod
    def OnlyMiliastraEXP(msgBoxInfo: bool = True):
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
        from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards

        if not MiliastraFarm.IsExperienceEnabled():
            Logger.Log("EXP farming is off for this account, not entering Miliastra", LogLevel.DEBUG)
            if msgBoxInfo:
                GuiBridge.Alert(Locale.Get("alert.miliastra_exp_off"), Locale.Get("alert.miliastra_title"))
            return
        if Lock.IsLocked(Lock.MILIASTRA_WEEKLY_EXP):
            Logger.Log("Weekly EXP is locked, not entering Miliastra", LogLevel.DEBUG)
            return
        counter = MiliastraFarm.FarmExperience()
        MiliastraRewards.ClaimBattlePass()
        if msgBoxInfo:
            Miliastra.LeaveMiliastra()
            if Miliastra.levelCapped:
                GuiBridge.Alert(Locale.Get("alert.miliastra_level_cap"), Locale.Get("alert.miliastra_title"))
            elif counter > 0:
                GuiBridge.Alert(Locale.Get("alert.miliastra_finished").format(rounds=counter),
                                Locale.Get("alert.miliastra_title"))

    @staticmethod
    def ClaimKath():
        from gi_automaton.dailies.Katherine import Katherine

        if not Katherine.OpenKathFromAnywhere():
            return False
        return Katherine.DoKath()

    @staticmethod
    def CraftResin():
        from gi_automaton.dailies.CraftingBench import CraftingBench

        if not CraftingBench.OpenCraftingBenchFromAnywhere():
            return False
        return CraftingBench.DoCraftingBench()

    @staticmethod
    def CraftOre():
        from gi_automaton.dailies.Forge import Forge

        if not Forge.OpenForgeFromAnywhere():
            return False
        return Forge.DoForge()

    # Katheryne, then battle pass and mail. False when Katheryne failed: nothing after her is claimed then.
    @classmethod
    def _ClaimDailies(cls) -> bool:
        StatusOverlay.Step(Locale.Get("step.katherine"))
        if not cls.ClaimKath():
            GlobalReport.AddItem("failed", Report.KATH)
            return False
        GlobalReport.AddItem("done", Report.KATH)
        cls._ClaimPassAndMail()
        return True

    @staticmethod
    def _ClaimPassAndMail() -> None:
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail

        StatusOverlay.Step(Locale.Get("step.battle_pass"))
        BattlePass.ClaimBattlePass()
        StatusOverlay.Step(Locale.Get("step.mail"))
        Mail.ClaimAllMail()

    # Katheryne, then battle pass and mail, from anywhere in the open world.
    # Use from anywhere after completing dailies. Will tp to the configured Kath.
    @classmethod
    def DoDailies(cls):
        GlobalReport.Clear()
        cls._ClaimDailies()
        GlobalReport.AddItem("info", Report.MACRO, Report.DAILIES_ONLY)
        GlobalReport.EndReport()

    # Katheryne, battle pass and mail, then the Miliastra raiment, outfit and battle pass rewards.
    # Use from anywhere after completing dailies. Will tp to the configured Kath.
    @classmethod
    def DoDailiesMiliastra(cls):
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
        from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards

        GlobalReport.Clear()
        if cls._ClaimDailies():
            if Lock.IsLocked(Lock.MILIASTRA_DAILY):
                Logger.Log("Dailies are locked, not entering Miliastra", LogLevel.DEBUG)
                GlobalReport.AddItem("locked", Report.MILIASTRA, Locale.Get("report.miliastra_skipped_dailies"))
            else:
                extraWasFree = Lock.IsUnlocked(Lock.MILIASTRA_EXTRA)
                StatusOverlay.Step(Locale.Get("step.raiment_collection"))
                MiliastraFarm.FarmRaimentCollection()
                StatusOverlay.Step(Locale.Get("step.miliastra_battle_pass"))
                MiliastraRewards.ClaimBattlePass()
                Miliastra.LeaveMiliastra()
                cls.ReportMiliastra(True, extraWasFree)
        GlobalReport.AddItem("info", Report.MACRO, Report.DAILIES_MILIASTRA)
        GlobalReport.EndReport()

    # =======================================
    # Dailies and resin. Not finished: nothing fights yet, the stage ends at its domain's door.
    # =======================================

    @staticmethod
    def _BackToWorld() -> None:
        from gi_automaton.suites.LauncherSuites import LauncherSuites

        LauncherSuites.ReturnToWorld()

    # Whether the game is back in the world
    @staticmethod
    def _AddError(error: Exception) -> bool:
        from gi_automaton.suites.LauncherSuites import LauncherSuites

        Logger.Log(str(error), LogLevel.ERROR)
        Logger.Log(traceback.format_exc(), LogLevel.ERROR)
        GlobalReport.AddError(error)
        return LauncherSuites.BackToGame()

    # A failed stage does not cost the claims, unless the game is stuck outside the world
    @classmethod
    def _StageThenClaims(cls, stage, claims) -> None:
        try:
            stage()
        except Exception as error:
            if not cls._AddError(error):
                return
        try:
            claims()
        except Exception as error:
            cls._AddError(error)

    @staticmethod
    def _EndRun(macroName: str, status: str = "completed") -> None:
        from gi_automaton.ui_navigation.Game import Game

        Game.EndScreen(status)
        GlobalReport.AddItem("info", Report.MACRO, macroName)
        GlobalReport.EndReport()

    # The stage comes first: the resin it spends counts for the battle pass
    @classmethod
    def _RunStage(cls) -> None:
        from gi_automaton.ui_navigation.Game import Game

        cls.RunPickedStage()
        GlobalReport.AddItem("nothing", Report.COMBAT, Report.NOT_BUILT)
        Sleep(Game.ARRIVAL_MS)

    # All the resin there is on the saved stage. False when there is nothing to run, the report says why.
    @classmethod
    def _PlanPreset(cls, typeID: int, stageID: int) -> bool:
        from gi_automaton.Constants import Condensed
        from gi_automaton.gui.StageSelectLogic import PlanRuns
        from gi_automaton.types.StageDatabase import StageDatabase
        from gi_automaton.types.State import State

        gameState = State.GetInstance()
        stageDB = StageDatabase.GetInstance()
        PlanRuns(typeID, stageID, 0)
        GlobalReport.SetHeader(Report.CombatHeader())
        closed = stageDB.UnavailableReason(stageDB.GetByIDs(typeID, stageID))
        if closed != "":
            GlobalReport.AddItem("nothing", Report.COMBAT, closed)
            return False
        cls.ReadResin()
        gameState.SetCondensedRuns(min(gameState.GetCondensedResin() or 0, Condensed.MAX_OWNED))
        PlanRuns(typeID, stageID, gameState.GetResin())
        if (len(gameState.GetRuns()) > 0) or (gameState.GetCondensedRuns() > 0):
            return True
        if gameState.GetOcrResin() is None:
            GlobalReport.AddItem("failed", Report.COMBAT, Report.RESIN_UNREAD)
        else:
            GlobalReport.AddItem("nothing", Report.COMBAT, Report.NO_RESIN)
        cls._BackToWorld()
        return False

    # Reads the resin, opens the stage picker, runs the pick and claims the dailies.
    # False when the user closes the picker, None after an error before the pick, which is already reported.
    @classmethod
    def DoDailiesEnergy(cls, withEndScreen: bool = True):
        Logger.Log("--------------------------Launching DoDailiesEnergy--------------------------", LogLevel.DEBUG)
        GlobalReport.Clear()
        try:
            cls._BackToWorld()
            if not cls._PickStage():
                return False
            GlobalReport.SetHeader(Report.CombatHeader())
        except Exception as error:
            cls._AddError(error)
            cls._EndRun(Report.DAILIES_ENERGY, "error")
            return None
        cls._StageThenClaims(cls._RunStage, cls._ClaimDailies)
        if withEndScreen:
            cls._EndRun(Report.DAILIES_ENERGY)
        Logger.Log("--------------------------Finished DoDailiesEnergy!--------------------------", LogLevel.DEBUG)
        return True

    # The account's saved stage without the picker, then the claims. False when no stage is saved.
    # withKath: off right after the game started, the day's commissions are not done yet then.
    @classmethod
    def DoDailiesEnergyPreset(cls, withEndScreen: bool = True, macroName: str = "", withKath: bool = True) -> bool:
        from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs

        Logger.Log("--------------------------Launching DoDailiesEnergyPreset--------------------------", LogLevel.DEBUG)
        typeID, stageID = PresetStageIDs()
        if (typeID == 0) or (stageID == 0):
            Logger.Log("Preset stage not configured, aborting.", LogLevel.ERROR)
            GlobalReport.AlertOrError(Locale.Get("preset.not_configured"))
            return False
        GlobalReport.Clear()

        def Stage() -> None:
            cls._BackToWorld()
            if cls._PlanPreset(typeID, stageID):
                cls._RunStage()

        cls._StageThenClaims(Stage, cls._ClaimDailies if withKath else cls._ClaimPassAndMail)
        if withEndScreen:
            cls._EndRun(macroName or Report.DAILIES_ENERGY_PRESET)
        Logger.Log("--------------------------Finished DoDailiesEnergyPreset!--------------------------", LogLevel.DEBUG)
        return True

    # DoDailiesEnergy (or its saved-stage variant), then the Miliastra combo.
    @classmethod
    def DoEverything(cls, usePreset: bool = False) -> None:
        started = cls.DoDailiesEnergyPreset(False) if usePreset else cls.DoDailiesEnergy(False)
        if started:
            cls.FinishEverything(Report.EVERYTHING)

    # What Do everything adds to the dailies and the resin, with the end screen and the report.
    @classmethod
    def FinishEverything(cls, macroName: str) -> None:
        try:
            cls.MiliastraCombo(False)
        except Exception as error:
            cls._AddError(error)
        cls._EndRun(macroName)
