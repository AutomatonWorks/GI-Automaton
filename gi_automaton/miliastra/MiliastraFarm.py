from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenNav import (
    LOAD_TIMEOUT_MS,
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    WaitSettled,
)
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards
from gi_automaton.miliastra.PopularElementalShaft import PopularElementalShaft
from gi_automaton.miliastra.PopularFadingYears import PopularFadingYears
from gi_automaton.miliastra.XPFarmAuto import XPFarmAuto
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.locks.Lock import Lock
from yorha import Checkpoint

# Consecutive runs that never reach the lobby door before the exp loop gives up
MAX_FAILED_STARTS = 3


class MiliastraFarm(Miliastra):

    PopularStage1 = PopularElementalShaft
    PopularStage2 = PopularFadingYears

    @classmethod
    def EnterFromWorld(cls):
        if (not IsInScreen(Miliastra.PAIMON_ICON, 25)) and IsInScreen(Game.UI.IN_GAME, 75):
            cls.EnterMiliastra()

    # How many runs started (each leaves a save row to reset).
    @classmethod
    def FarmPopularStage(cls, stage, attempts=1):
        startedRuns = 0
        for index in range(1, attempts + 1):
            StatusOverlay.Step(Locale.Get("miliastra.step_popular_run").format(index=index, attempts=attempts))
            if not cls.QuickStartGame(stage.ID):
                Logger.Log(f"Popular stage {stage.ID} did NOT start, skipping its actions", LogLevel.WARN)
                continue
            startedRuns += 1
            if attempts > 1:
                Logger.Log(f"Miliastra Popular stage Farm iteration {index}", LogLevel.INFO)
            # Stage actions
            StatusOverlay.Step(Locale.Get("miliastra.step_popular_run_playing").format(index=index, attempts=attempts))
            stage.DoActions()
            cls.ReturnToLobby()
            # The next run needs the lobby loaded, or its first check fails and the run is skipped
            cls.WaitDismissingLevelUp(Miliastra.PAIMON_ICON, LOAD_TIMEOUT_MS)
        BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
        WaitSettled(Miliastra.PAIMON_ICON, UI_TIMEOUT_MS)
        return startedRuns

    # =======================================
    # Main Farm loops
    # =======================================
    # This farms the free outfit we get each patch and usually requires to do this 20 times in a 42 day cycle.
    # The daily point and the battle pass are claimed before the extra stage, so they don't wait for it.
    @classmethod
    def FarmRaimentCollection(cls):
        Logger.Log("==== FarmRaimentCollection Start", LogLevel.DEBUG)

        cls.EnterFromWorld()

        if IsInScreen(Miliastra.PAIMON_ICON, 1000):
            if cls.OpenRoom(201):
                Logger.Log("Closing room before starting", LogLevel.DEBUG)
                cls.QuitRoom()
            # --- Main loop that will usually remain active, since each cycle requires a different amount of popular stages completed. ---
            # Current cycle "Clear Radiance" requires 1 Popular Stage
            REQUIRED_DAILY_ATTEMPTS = 1
            Logger.Log("=== Starting Popular Stages:", LogLevel.INFO)
            Logger.Log("== Popular Stage 1:", LogLevel.INFO)
            StatusOverlay.Step(Locale.Get("miliastra.step_raiment_stage_1"))
            stage1Runs = cls.FarmPopularStage(cls.PopularStage1, REQUIRED_DAILY_ATTEMPTS)
            Logger.Log("== Popular Stage 2:", LogLevel.INFO)
            StatusOverlay.Step(Locale.Get("miliastra.step_raiment_stage_2"))
            stage2Runs = cls.FarmPopularStage(cls.PopularStage2)
            Logger.Log("=== Finished Popular Stages", LogLevel.INFO)

            dailyClaimed = cls.ClaimOutfitFromLobby()
            MiliastraRewards.ClaimBattlePass()

            # --- Since each Raiment Collection have different requirements, we place any secondary actions here.
            # --- This block will usually change each cycle
            # --- Switch the boolean to disable this block when the cycle doesn't need it
            EXTRA_ACTIONS = True
            extraStarted = False
            if EXTRA_ACTIONS and Lock.IsUnlocked(Lock.MILIASTRA_EXTRA):
                Logger.Log("=== Starting EXTRA Stages:", LogLevel.INFO)
                # Played for the battle pass, not for EXP: a capped account needs it too
                StatusOverlay.Step(Locale.Get("miliastra.step_raiment_extra"))
                extraStarted = cls.QuickStartGame(XPFarmAuto.ID)
                cls.ReturnToLobby()
                if extraStarted:
                    Lock.UpdateLock(Lock.MILIASTRA_EXTRA)
                else:
                    Logger.Log("EXTRA stage did not start, leaving its lock free", LogLevel.INFO)
                Logger.Log("=== Finished EXTRA Stages", LogLevel.INFO)
            cls.WaitDismissingLevelUp(Miliastra.PAIMON_ICON, 20000)
            WaitSettled(Miliastra.PAIMON_ICON, UI_TIMEOUT_MS)
            StatusOverlay.Step(Locale.Get("miliastra.step_raiment_wrapping"))
            # One save per run that really started
            savesToReset = stage1Runs + stage2Runs + int(extraStarted)
            if savesToReset > 0:
                cls.ResetLastAchievements(savesToReset)
            # --- End of extra block ---
            if extraStarted or (not dailyClaimed):
                cls.ClaimOutfitFromLobby(not dailyClaimed)
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
            Logger.Log("==== FarmRaimentCollection End", LogLevel.DEBUG)

    # Popular is opened first: ClaimOutfit would otherwise rely on the red mark of its lobby icon.
    @classmethod
    def ClaimOutfitFromLobby(cls, takesLock=True):
        BackToScreen(Miliastra.PopularMW.STAR, 10, 500, 400, Miliastra.PAIMON_ICON, Key.MWPopular)
        return MiliastraRewards.ClaimOutfit(takesLock)

    # Looks at the level before any stage is played, so a capped account is known from the start.
    @classmethod
    def CheckExpBeforeStages(cls):
        Miliastra.levelCapped = False
        if Lock.IsLocked(Lock.MILIASTRA_WEEKLY_EXP):
            return
        cls.EnterFromWorld()
        if IsInScreen(Miliastra.PAIMON_ICON, 1000):
            cls.IsExpFarmOver()
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

    @staticmethod
    def IsExperienceEnabled():
        return str(AccountSettings.Read("FarmMiliastraExp", 1)).strip() != "0"

    @classmethod
    def FarmExperience(cls):
        Logger.Log("==== FarmExperience Start", LogLevel.DEBUG)

        counter = 0

        cls.EnterFromWorld()

        if Lock.IsLocked(Lock.MILIASTRA_WEEKLY_EXP):
            Logger.Log("Weekly exp limit already reached this week, skipping the exp loop", LogLevel.DEBUG)
            return counter
        Miliastra.levelCapped = False

        if IsInScreen(Miliastra.PAIMON_ICON, 1000):
            if cls.IsExpFarmOver():
                return counter
            if cls.OpenRoom(201):
                Logger.Log("Closing room before starting", LogLevel.DEBUG)
                cls.QuitRoom()
            cls.CreateRoom(XPFarmAuto.ID)
            stageStarted = cls.StartMWStage()
            index = 0
            failedStarts = 0
            while failedStarts < MAX_FAILED_STARTS:
                Checkpoint()
                if stageStarted:
                    failedStarts = 0
                    index += 1
                    StatusOverlay.Step(Locale.Get("miliastra.step_farming_run").format(index=index))
                    Logger.Log(f"Miliastra Auto Farm iteration {index}", LogLevel.INFO)
                    # Stage actions
                    XPFarmAuto.DoActions()
                    counter += 1
                    cls.ReturnToLobby()
                    cls.ResetLastAchievements(1)
                    BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

                    if cls.IsExpFarmOver():
                        return counter
                else:
                    failedStarts += 1
                    Logger.Log(f"Stage did not start ({failedStarts}/{MAX_FAILED_STARTS})", LogLevel.WARN)
                    BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

                cls.OpenRoom()
                stageStarted = cls.StartMWStage()
            Logger.Log("Stage kept failing to start, stopping the exp loop", LogLevel.WARN)

        Logger.Log("==== FarmExperience End", LogLevel.DEBUG)
        return counter
