import traceback

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Hotkey, TargetError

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
            GlobalReport.Add(Report.MILIASTRA_SKIPPED + Locale.Get(skippedKey))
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
            GlobalReport.Add(Report.MILIASTRA_COMBO)
            GlobalReport.EndReport()

    # What the Miliastra run did, judged by which locks it took.
    @staticmethod
    def ReportMiliastra(dailyWasFree, extraWasFree, rounds: int = -1, levelCapped: bool = False):
        if not dailyWasFree:
            GlobalReport.Add(Report.MILIASTRA_DAILIES + Report.CLAIMED)
        elif Lock.IsLocked(Lock.MILIASTRA_DAILY):
            GlobalReport.Add(Report.MILIASTRA_DAILIES + Report.DONE)
        else:
            GlobalReport.AddFailed(Report.MILIASTRA_DAILIES)
        if extraWasFree and Lock.IsLocked(Lock.MILIASTRA_EXTRA):
            GlobalReport.Add(Report.MILIASTRA_EXTRA + Report.DONE)
        if rounds > 0:
            GlobalReport.Add(Report.MILIASTRA_EXP + Locale.Get("report.miliastra_rounds").format(rounds=rounds))
        elif (rounds == 0) and (not levelCapped):
            GlobalReport.Add(Report.MILIASTRA_EXP + Locale.Get("report.miliastra_nothing_to_farm"))
        if levelCapped:
            GlobalReport.Add(Report.MILIASTRA_EXP + Locale.Get("report.miliastra_level_cap"))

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

    # Katheryne, then battle pass and mail, from anywhere in the open world.
    # Use from anywhere after completing dailies. Will tp to the configured Kath.
    @classmethod
    def DoDailies(cls):
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail

        GlobalReport.Clear()
        StatusOverlay.Step(Locale.Get("step.katherine"))
        kathDone = cls.ClaimKath()
        if kathDone:
            GlobalReport.Add(Report.KATH + Report.DONE)
        else:
            GlobalReport.AddFailed(Report.KATH)
        if kathDone:
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.ClaimBattlePass()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()
        GlobalReport.Add(Report.DAILIES_ONLY)
        GlobalReport.EndReport()

    # Katheryne, battle pass and mail, then the Miliastra raiment, outfit and battle pass rewards.
    # Use from anywhere after completing dailies. Will tp to the configured Kath.
    @classmethod
    def DoDailiesMiliastra(cls):
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
        from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards

        GlobalReport.Clear()
        StatusOverlay.Step(Locale.Get("step.katherine"))
        kathDone = cls.ClaimKath()
        if kathDone:
            GlobalReport.Add(Report.KATH + Report.DONE)
        else:
            GlobalReport.AddFailed(Report.KATH)
        if kathDone:
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.ClaimBattlePass()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()

            if Lock.IsLocked(Lock.MILIASTRA_DAILY):
                Logger.Log("Dailies are locked, not entering Miliastra", LogLevel.DEBUG)
                GlobalReport.Add(Report.MILIASTRA_SKIPPED + Locale.Get("report.miliastra_skipped_dailies"))
            else:
                extraWasFree = Lock.IsUnlocked(Lock.MILIASTRA_EXTRA)
                StatusOverlay.Step(Locale.Get("step.raiment_collection"))
                MiliastraFarm.FarmRaimentCollection()
                StatusOverlay.Step(Locale.Get("step.miliastra_battle_pass"))
                MiliastraRewards.ClaimBattlePass()
                Miliastra.LeaveMiliastra()
                cls.ReportMiliastra(True, extraWasFree)
        GlobalReport.Add(Report.DAILIES_MILIASTRA)
        GlobalReport.EndReport()
