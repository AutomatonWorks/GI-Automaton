import os
import traceback

from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs
from automaton_commons.gui.overlay.OverlayNotice import OverlayNotice
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, ScreenNavError
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.LauncherCore import LauncherCore
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton.suites.MacroSuites import MacroSuites
from gi_automaton.utils.launch import FpsUnlockerConfig
from gi_automaton.utils.reporting.Report import GlobalReport, Report
from yorha.vision.PixelGroup import AnyOf

# =======================================
# Launcher core functions
# =======================================

class LauncherSuites(LauncherCore):
    XXMI_COUNTS_AS_RUNNING = True
    BACK_STEP_MS = 300

    @classmethod
    def InGameScreen(cls):
        from gi_automaton.ui_navigation.Game import Game

        return Game.UI.IN_GAME

    # A run can end in Miliastra's lobby or Stygian's arena, which Esc never leaves.
    @classmethod
    def ReturnToWorld(cls) -> None:
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.ui_navigation.Stygian import Stygian

        BackToScreen(AnyOf(cls.InGameScreen(), Miliastra.PAIMON_ICON, Stygian.IN_ARENA), cls.BACK_LOOPS, cls.BACK_DELAY_MS,
                     cls.BACK_STEP_MS)
        if IsInScreen(Miliastra.PAIMON_ICON, 100):
            Miliastra.LeaveMiliastra()
        elif IsInScreen(Stygian.IN_ARENA, 100):
            Stygian.LeaveArena()

    @classmethod
    def GameExe(cls) -> str:
        return SettingsCache.Read(FileHelper.GetConfFileLocation(), FileHelperModule.Ini.Config.Section.GENERAL,
                                  "game_exe", "")

    @classmethod
    def _FpsUnlocker(cls) -> str:
        return SettingsCache.Read(FileHelper.GetConfFileLocation(), FileHelperModule.Ini.Config.Section.GENERAL,
                                  "fps_unlocker_exe", "")

    @classmethod
    def LaunchViaHelper(cls) -> bool:
        unlocker = cls._FpsUnlocker()
        if (unlocker != "") and os.path.exists(unlocker):
            FpsUnlockerConfig.Apply(unlocker)
        if FileHelper.RunExe(unlocker):
            Logger.Log("Launching through FPS Unlocker!", LogLevel.DEBUG)
            return True
        return False

    @classmethod
    def HelperPaths(cls) -> list:
        return [cls._FpsUnlocker()]

    # Launch the game and log in, then claim battle pass and mail, ending in the open world.
    @classmethod
    def PlayGameDailies(cls) -> None:
        Logger.Log("-----------------Launching PlayGameDailies! (via EnterGame)-----------------", LogLevel.DEBUG)
        if cls._EnterAndClaim(Report.DAILIES_ONLY):
            Logger.Log("-------------------Finished PlayGameDailies! (via EnterGame)-----------------", LogLevel.DEBUG)

    # Launch the game and log in, then claim battle pass and mail and run the Miliastra combo.
    @classmethod
    def PlayGameDailiesMiliastra(cls) -> None:
        Logger.Log("-------Launching PlayGameDailiesMiliastra! (via EnterGame)-------", LogLevel.DEBUG)
        if cls._EnterAndClaim(Report.DAILIES_MILIASTRA, withMiliastra=True):
            Logger.Log("--------Finished PlayGameDailiesMiliastra! (via EnterGame)--------", LogLevel.DEBUG)

    # Checks the saved stage, enters the game, then DoDailiesEnergyPreset with its report.
    @classmethod
    def PlayGameDailiesEnergyPreset(cls, withEndScreen: bool = True) -> bool:
        from gi_automaton.suites.PresetNotice import PresetNotice

        Logger.Log("-------Launching PlayGameDailiesEnergyPreset! (via EnterGame)-------", LogLevel.DEBUG)
        typeID, stageID = PresetStageIDs()
        if (typeID == 0) or (stageID == 0):
            cls._AbortPreset(Locale.Get("launch.preset.no_stage"))
            return False

        StatusOverlay.Step(Locale.Get("step.entering_game"))
        PresetNotice.Show(typeID, stageID, everything=(not withEndScreen))
        if not cls.EnterGameOrEnd():
            return False

        MacroSuites.DoDailiesEnergyPreset(withEndScreen, Report.DAILIES_ENERGY + Report.ENTER_GAME, withKath=False)
        Logger.Log("--------Finished PlayGameDailiesEnergyPreset! (via EnterGame)--------", LogLevel.DEBUG)
        return True

    # PlayGameDailiesEnergyPreset, then the Miliastra combo.
    @classmethod
    def PlayGameEverything(cls) -> None:
        Logger.Log("-------Launching PlayGameEverything! (via EnterGame)-------", LogLevel.DEBUG)
        if cls.PlayGameDailiesEnergyPreset(False):
            MacroSuites.FinishEverything(Report.EVERYTHING + Report.ENTER_GAME)
            Logger.Log("--------Finished PlayGameEverything! (via EnterGame)--------", LogLevel.DEBUG)

    # False when the game could not be entered; the error is already reported then.
    @classmethod
    def _EnterAndClaim(cls, macroName, withMiliastra: bool = False) -> bool:
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail
        from gi_automaton.ui_navigation.Game import Game

        # Entering the game
        StatusOverlay.Step(Locale.Get("step.entering_game"))
        OverlayNotice.Show(Reminder.CheckReminders())

        if not cls.EnterGameOrEnd():
            return False

        GlobalReport.Clear()
        try:
            # Doing the Macros
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.ClaimBattlePass()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()  # TODO Add a tracker to check if a new birthday mail dropped -> MsgBox Endscreen Information

            if withMiliastra:
                MacroSuites.MiliastraCombo(False)

            # Ending in a specified screen OR ending in InGame to allow more macros afterwards
            Game.EndScreen()
            GlobalReport.AddItem("info", Report.MACRO, macroName + Report.ENTER_GAME)
            GlobalReport.EndReport()

        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 1000, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
            Game.EndScreen("error")
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
        return True
