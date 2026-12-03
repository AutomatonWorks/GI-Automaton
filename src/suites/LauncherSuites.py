import traceback

from automaton_commons.gui.OverlayNotice import OverlayNotice
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils import FileHelper as FileHelperModule
from automaton_commons.utils.FileHelper import FileHelper
from automaton_commons.utils.LauncherCore import LauncherCore
from automaton_commons.utils.Logger import Logger, LogLevel
from automaton_commons.utils.Reminder import Reminder
from automaton_commons.utils.SettingsCache import SettingsCache
from gi_automaton.suites.MacroSuites import MacroSuites
from gi_automaton.utils.Report import GlobalReport, Report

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
        if FileHelper.RunExe(cls._FpsUnlocker()):
            Logger.Log("Launching through FPS Unlocker!", LogLevel.DEBUG)
            return True
        return False

    @classmethod
    def HelperPaths(cls) -> list:
        return [cls._FpsUnlocker()]

    # Launch the game and log in, then claim battle pass and mail, ending in the open world.
    @classmethod
    def PlayGameDailies(cls) -> None:
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail
        from gi_automaton.ui_navigation.Game import Game

        Logger.Log("-----------------Launching PlayGameDailies! (via EnterGame)-----------------", LogLevel.DEBUG)

        # Entering the game
        StatusOverlay.Step(Locale.Get("step.entering_game"))
        OverlayNotice.Show(Reminder.CheckReminders())

        try:
            if not cls.EnterGame():
                return
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
            return

        # Doing the dailies
        GlobalReport.Clear()
        try:
            # Doing the Macros
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.ClaimBattlePass()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()

            # Ending in a specified screen OR ending in InGame to allow more macros afterwards
            Game.EndScreen()
            GlobalReport.Add(Report.DAILIES_ONLY)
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

        Logger.Log("-------------------Finished PlayGameDailies! (via EnterGame)-----------------", LogLevel.DEBUG)

    # Launch the game and log in, then claim battle pass and mail and run the Miliastra combo.
    @classmethod
    def PlayGameDailiesMiliastra(cls) -> None:
        from gi_automaton.dailies.BattlePass import BattlePass
        from gi_automaton.dailies.Mail import Mail
        from gi_automaton.ui_navigation.Game import Game

        Logger.Log("-------Launching PlayGameDailiesMiliastra! (via EnterGame)-------", LogLevel.DEBUG)

        # Entering the game
        StatusOverlay.Step(Locale.Get("step.entering_game"))
        OverlayNotice.Show(Reminder.CheckReminders())

        try:
            if not cls.EnterGame():
                return
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
            return

        # Doing the dailies and Miliastra
        GlobalReport.Clear()
        try:
            # Doing the Macros
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.ClaimBattlePass()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()  # TODO Add a tracker to check if a new birthday mail dropped -> MsgBox Endscreen Information

            MacroSuites.MiliastraCombo(False)

            # Ending in a specified screen OR ending in InGame to allow more macros afterwards
            Game.EndScreen()
            GlobalReport.Add(Report.DAILIES_MILIASTRA)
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

        Logger.Log("--------Finished PlayGameDailiesMiliastra! (via EnterGame)--------", LogLevel.DEBUG)
