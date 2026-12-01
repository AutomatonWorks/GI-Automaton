"""Genshin-Automaton entry point (Genshin-Automaton.ahk2).

Threads: Main() runs the Qt event loop on the main thread (GUI windows, overlay, tray). The AHK
script's auto-execute section (AppBootstrap.Run, the hotkeys, LaunchFlow.Decide) runs on a
"startup" thread, as it blocks on alerts, menus and game launches. Hotkeys come from the
Yorha hook thread, timers from the Yorha timer thread, macros run on the macro thread.
"""

from __future__ import annotations

import importlib
import os
import sys
import threading

import gi_automaton
import yorha
from automaton_commons import LibCommon
from automaton_commons.gui import ConfigPayloadCore, MacroMenuCore, StageSelectCore
from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote import RemoteCli, RemoteSchema
from automaton_commons.types import StageDatabaseCore
from automaton_commons.utils import (
    AppBootstrap as AppBootstrapModule,
)
from automaton_commons.utils import (
    AppVersion,
    BasicAutoCore,
    CalendarUpdate,
    ImageLoader,
    IniUpdater,
    LauncherCore,
    MacroStack,
    Reminder,
    ReportCore,
)
from automaton_commons.utils import (
    DevMode as DevModeModule,
)
from automaton_commons.utils import (
    FileHelper as FileHelperModule,
)
from automaton_commons.utils import (
    IniValidator as IniValidatorModule,
)
from automaton_commons.utils import (
    LaunchFlow as LaunchFlowModule,
)
from automaton_commons.utils.AccountHotkeys import AccountHotkeys
from automaton_commons.utils.AppBootstrap import AppBootstrap
from automaton_commons.utils.DevMode import DevMode
from automaton_commons.utils.FileHelper import FileHelper
from automaton_commons.utils.GameLaunch import GameLaunch
from automaton_commons.utils.IniValidator import IniValidator
from automaton_commons.utils.LaunchFlow import LaunchFlow
from automaton_commons.utils.Logger import Logger, LogLevel
from automaton_commons.utils.SettingsCache import SettingsCache
from gi_automaton import Constants
from gi_automaton.gui.ConfigPayload import AccountForm, ConfigBlock
from gi_automaton.gui.MacroMenu import MacroMenu
from gi_automaton.gui.StageSelectLogic import StageSelectHooks
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.login.LoginManager import LoginManager
from gi_automaton.suites.LauncherSuites import LauncherSuites
from gi_automaton.types.LaunchOption import LaunchOption
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.utils.BountyWarning import BountyWarning
from gi_automaton.utils.Key import Key
from gi_automaton.utils.Lock import Lock
from gi_automaton.utils.Report import GlobalReport
from gi_automaton.utils.ResetRules import ResetRules
from yorha import SetTimer, SetTimerOnOwnThread

PACKAGE_DIR = os.path.dirname(os.path.abspath(gi_automaton.__file__))


# =======================================
# Things the game provides (@host)
# =======================================
def AssignHosts() -> None:
    FileHelperModule.App = Constants.App
    FileHelperModule.Ini = Constants.Ini
    confFile = FileHelper.GetConfFileLocation()
    for module in (BasicAutoCore, DevModeModule, ReportCore, Reminder, LaunchFlowModule):
        module.CONF_FILE = confFile
    CalendarUpdate.CALENDAR_URL = Constants.App.calendarUrl
    Reminder.BOUNTY_IDS = BountyWarning.IDS
    LocaleModule.Lang_en = Lang_en
    MacroStack.GlobalReport = GlobalReport
    LibCommon.ResetRules = ResetRules
    IniValidatorModule.ResetRules = ResetRules
    IniValidatorModule.StageDatabase = StageDatabase
    IniValidatorModule.StageTypeDatabase = StageTypeDatabase
    StageDatabaseCore.StageTypeDatabase = StageTypeDatabase
    AppVersion.VERSION_FILE = os.path.join(PACKAGE_DIR, "VERSION")
    ImageLoader.IMAGE_DIR = os.path.join(PACKAGE_DIR, ".img")
    IniUpdater.SCHEMA_FILE = os.path.join(PACKAGE_DIR, "utils", "IniGenerator.py")
    AppBootstrapModule.LaunchOption = LaunchOption
    AppBootstrapModule.MacroMenu = MacroMenu
    AppBootstrapModule.Lock = Lock
    LaunchFlowModule.LauncherSuites = LauncherSuites
    LaunchFlowModule.LaunchOption = LaunchOption
    LaunchFlowModule.configBlock = ConfigBlock
    LauncherCore.MacroMenu = MacroMenu
    LauncherCore.LoginManager = LoginManager
    LauncherCore.GlobalReport = GlobalReport
    ConfigPayloadCore.LaunchOption = LaunchOption
    ConfigPayloadCore.StageDatabase = StageDatabase
    ConfigPayloadCore.StageTypeDatabase = StageTypeDatabase
    ConfigPayloadCore.Lock = Lock
    MacroMenuCore.configBlock = ConfigBlock
    StageSelectCore.State = State
    StageSelectCore.StageSelectHooks = StageSelectHooks
    StageSelectCore.StageDatabase = StageDatabase
    StageSelectCore.StageTypeDatabase = StageTypeDatabase
    StageSelectCore.configBlock = ConfigBlock
    RemoteSchema.AccountGroups = AccountForm


# Game is in ui_navigation, which LauncherCore needs only once a macro runs
def _AssignGameHost() -> None:
    from gi_automaton.ui_navigation.Game import Game
    LauncherCore.Game = Game


def RegisterGameTimers() -> None:
    from gi_automaton.lazy_macros.Cheats import Cheats
    from gi_automaton.suites.MacroSuites import MacroSuites

    AppBootstrap.ApplyOnSave(RegisterScreenKeys)
    SetTimerOnOwnThread(MacroSuites.ConfigureContextualBindings, 500, "screen-keys")
    # if interval is less than 250ms, timer becomes buggy, especially during a reload
    SetTimer(Cheats.Unfreeze, 250)


# The key sets read the QoL keys, so a settings save builds and registers them again.
def RegisterScreenKeys() -> None:
    from automaton_commons.screen.ScreenKeys import ScreenKeys
    from gi_automaton.ui_navigation.keyhints.BagButtons import BagButtons
    from gi_automaton.ui_navigation.keyhints.BagGrids import BagGrids
    from gi_automaton.ui_navigation.keyhints.CraftGrids import CraftGrids
    from gi_automaton.ui_navigation.keyhints.DialogueScreen import DialogueScreen
    from gi_automaton.ui_navigation.keyhints.EquipGrids import EquipGrids
    from gi_automaton.ui_navigation.keyhints.EventsScreen import EventsScreen
    from gi_automaton.ui_navigation.keyhints.ForgeScreen import ForgeScreen
    from gi_automaton.ui_navigation.keyhints.MailboxScreen import MailboxScreen
    from gi_automaton.ui_navigation.keyhints.OneOptionDialog import OneOptionDialog
    from gi_automaton.ui_navigation.keyhints.QuantityKeys import QuantityKeys
    from gi_automaton.ui_navigation.keyhints.RewardScreen import RewardScreen
    from gi_automaton.ui_navigation.keyhints.SalvageScreen import SalvageScreen
    from gi_automaton.ui_navigation.keyhints.TeapotScreen import TeapotScreen
    from gi_automaton.ui_navigation.keyhints.TwoOptionDialog import TwoOptionDialog

    # a new list, so a refresh running on the timer thread keeps iterating the old one
    ScreenKeys.sets = []
    ScreenKeys.Register(BagButtons.All())
    ScreenKeys.Register(BagGrids.All())
    ScreenKeys.Register(CraftGrids.All())
    ScreenKeys.Register(TeapotScreen.All())
    ScreenKeys.Register(DialogueScreen.All())
    ScreenKeys.Register(EquipGrids.All())
    ScreenKeys.Register(EventsScreen.All())
    ScreenKeys.Register(ForgeScreen.All())
    ScreenKeys.Register(QuantityKeys.All())
    ScreenKeys.Register(MailboxScreen.All())
    ScreenKeys.Register(RewardScreen.All())
    ScreenKeys.Register(SalvageScreen.All())
    ScreenKeys.Register(OneOptionDialog.All())
    ScreenKeys.Register(TwoOptionDialog.All())


# =======================================
# Launch modes
# =======================================
def RunLaunchMode(launchMode, stageChosen) -> None:
    buttons = LaunchOption.BUTTONS
    if launchMode == LaunchOption.LAUNCH_GUI:
        Logger.Log("Launch Mode selected: Launch menu", LogLevel.INFO)
        LaunchFlow.ShowMenu()
    elif launchMode == LaunchOption.LAUNCH:
        Logger.Log("Launch Mode selected: Just Launch the game", LogLevel.INFO)
        # The exit timer must not fire while the game process is still starting up
        AppBootstrap.PauseExitTimer()
        fpsUnlocker = SettingsCache.Read(FileHelper.GetConfFileLocation(), Constants.Ini.Config.Section.GENERAL,
                                         "fps_unlocker_exe", "")
        try:
            GameLaunch.Start(lambda: LauncherSuites.LaunchGame(), LaunchFlow.MenuFn, [fpsUnlocker])
        finally:
            AppBootstrap.ResumeExitTimer()
    elif launchMode == LaunchOption.LAUNCH_LOGIN:
        Logger.Log("Launch Mode selected: Launch + Enter the game", LogLevel.INFO)
        StatusOverlay.RunMacro(buttons[LaunchOption.LAUNCH_LOGIN]["label"], lambda: LauncherSuites.EnterGame())
    elif launchMode == LaunchOption.BASIC_AUTO:
        Logger.Log("Launch Mode selected: Launch + Enter + BP", LogLevel.INFO)
        StatusOverlay.RunMacro(buttons[LaunchOption.BASIC_AUTO]["label"], lambda: LauncherSuites.PlayGame_BASIC())
    elif launchMode == LaunchOption.MW_AND_BASIC:
        Logger.Log("Launch Mode selected: Launch + Enter + BP + Miliastra", LogLevel.INFO)
        StatusOverlay.RunMacro(buttons[LaunchOption.MW_AND_BASIC]["label"],
                               lambda: LauncherSuites.PlayGame_BasicMiliastra())
    else:
        Logger.Log("No valid mode found, opening the launch menu.", LogLevel.INFO)
        LaunchFlow.ShowMenu()


def _Run(label: str, fn):
    return lambda *_: StatusOverlay.RunMacro(label, fn)


# The macro and navigation menus block until the user picks, so each gets its own thread rather than the
# hotkey dispatcher's.
def _ShowMacroMenu(*_) -> None:
    threading.Thread(target=MacroMenu.Show, name="macro-menu", daemon=True).start()


def _ShowNavigationMenu(*_) -> None:
    from gi_automaton.gui.NavigationMenu import NavigationMenu
    threading.Thread(target=NavigationMenu.Show, name="navigation-menu", daemon=True).start()


# =======================================
# Main hotkeys
# =======================================
# The macro classes are imported when their hotkey fires: their modules read the screen layout as they load.
def _Macro(module: str, className: str, method: str):
    return lambda: getattr(getattr(importlib.import_module(f"gi_automaton.{module}"), className), method)()


def HotkeyDefs() -> list[dict]:
    defs = [
        {"name": "SkipDialogueHK", "default": "~Tab & 0", "opt": "P0 T2",
         "func": _Run("Skip dialogue", _Macro("lazy_macros.BasicAuto", "BasicAuto", "SkipDialogue"))},
        {"name": "AutoWalkHK", "default": "~Tab & 1", "opt": "P0 T2",
         "func": _Run("Auto walk", _Macro("lazy_macros.BasicAuto", "BasicAuto", "AutoWalk"))},
        {"name": "AutoItemHK", "default": "~Tab & 2", "opt": "P0 T2",
         "func": _Run("Auto item", _Macro("lazy_macros.BasicAuto", "BasicAuto", "AutoItem"))},
        {"name": "AutoMiliastraHK", "default": "~Tab & 3", "opt": "P0 T1",
         "func": _Run("MiliastraCombo", _Macro("suites.MacroSuites", "MacroSuites", "MiliastraCombo"))},
        {"name": "MailHK", "default": "~Tab & 5", "opt": "P0 T1",
         "func": _Run("Mail", _Macro("dailies.Mail", "Mail", "ClaimAllMail"))},
        {"name": "BattlePassHK", "default": "~Tab & 6", "opt": "P0 T1",
         "func": _Run("BattlePass", _Macro("dailies.BattlePass", "BattlePass", "ClaimBattlePass"))},
        {"name": "AutoForgeHK", "default": "~Tab & 8", "opt": "P0 T1",
         "func": _Run("DoForge", _Macro("suites.MacroSuites", "MacroSuites", "CraftOre"))},
        {"name": "AutoKathHK", "default": "~Tab & 9", "opt": "P0 T1",
         "func": _Run("DoKath", _Macro("suites.MacroSuites", "MacroSuites", "ClaimKath"))},

        {"name": "BasicAutomatonHK", "default": "~F7", "opt": "P0 T1",
         "func": _Run("Basic suite", _Macro("suites.MacroSuites", "MacroSuites", "BasicAutomaton"))},
        {"name": "FullAutomatonHK", "default": "~F8", "opt": "P0 T1",
         "func": _Run("Full automation", _Macro("suites.MacroSuites", "MacroSuites", "FullAutomaton"))},

        {"name": "HandleContextHK", "default": "~XButton1", "opt": "P0 T1",
         "func": _Run("Current context", _Macro("suites.MacroSuites", "MacroSuites", "HandleCurrentContext"))},
        {"name": "MacroMenuHK", "default": "~Home", "opt": "P0 T2", "func": _ShowMacroMenu},
        {"name": "TeleportMenuHK", "default": "~!x", "opt": "P0 T1", "func": _ShowNavigationMenu},

        {"name": "PauseHK", "default": "Pause", "opt": "P10 T1 S", "func": lambda *_: AppBootstrap.ToggleManualPause()},
        {"name": "ReloadHK", "default": "Insert", "opt": "P10 T1 Panic", "func": lambda *_: AppBootstrap.Reload()},
        {"name": "ExitHK", "default": "Delete", "opt": "P10 T1", "func": lambda *_: AppBootstrap.ExitApp()},

        {"name": "ExitGameHK", "default": "~Numpad4", "opt": "P0 T1", "func": _Run("Log out", lambda: LoginManager.ExitGame())},
        {"name": "RelogHK", "default": "~Numpad7", "opt": "P0 T1", "func": _Run("Relog", lambda: LoginManager.Relog())},
    ]
    defs.extend(AccountHotkeys.Build(LoginManager))
    return defs


def _ToggleFishingOverlay(*_) -> None:
    from gi_automaton.fishing.FishingOverlay import FishingOverlay
    FishingOverlay.Toggle()


# Registers the game's hotkeys from the conf. A settings save clears every hotkey and runs this again.
def RegisterHotkeys() -> None:
    from automaton_commons.screen.ScreenKeys import ScreenKeys
    from gi_automaton.suites.MacroSuites import MacroSuites

    IniValidator.MakeHotkey(HotkeyDefs())
    # The AHK source build registered app.testing's TestFunction here; that test code is not part of the port.
    DevMode.RegisterHotkeys(lambda *_: "")
    if DevMode.IsEnabled():
        IniValidator.MakeHotkey([
            {"name": "FishingOverlayHK", "default": "!f", "opt": "P10 T1", "func": _ToggleFishingOverlay},
        ], Constants.Ini.Config.Section.DEV)
    # the context bindings and screen keys register their keys again on the next refresh
    MacroSuites.lastBindingState = ""
    with ScreenKeys._lock:
        ScreenKeys.active.clear()


# =======================================
# Script initialization (the AHK auto-execute section)
# =======================================
def Startup() -> None:
    CalendarUpdate.Start()
    try:
        AppBootstrap.Run({
            "modsId": "GIMI",
            "afterTimers": RegisterGameTimers,
        })
        AppBootstrap.perf.Lap("AppBootstrap.run end")
        LaunchFlow.Configure({"run": RunLaunchMode, "beforeMenu": BountyWarning.ShowOnce})
        _AssignGameHost()

        AppBootstrap.perf.Lap("LaunchFlow.configure")
        AppBootstrap.ApplyOnSave(RegisterHotkeys)
        AppBootstrap.perf.Lap("hotkeys")
        AppBootstrap.InstallTray(lambda: MacroMenu.Show(), ConfigBlock)
        AppBootstrap.perf.Lap("tray")

        AppBootstrap.ApplyOnSave(Key.LoadKeyMap)
        AppBootstrap.perf.Lap("key map")

        # ==========================================
        # Launching after everything has been set up
        # ==========================================

        # IMPORTANT: Decide must be called AFTER hotkey definitions to allow reloading !!!
        #            With more complex LaunchOptions the more needed it is to be allow reloading
        AppBootstrap.FinishStartup()
        LaunchFlow.Decide()
    except SystemExit:
        pass
    except Exception as error:
        # An AHK auto-execute error stops the section and shows AHK's error dialog; the hotkeys already set
        # up keep working. AHK always had a tray icon to exit from: without ours yet, exit after the dialog.
        Logger.LogException(error)
        GuiBridge.Alert(Locale.Get("app.unhandled_error.message").replace("{1}", f"{type(error).__name__}: {error}"),
                        Locale.Get("app.unhandled_error.title"))
        if AppBootstrap.tray is None:
            AppBootstrap.ExitApp(1)


def Main() -> int:
    from PySide6.QtCore import QTimer

    from automaton_gui.App import BuildApp, GuiHost

    AssignHosts()
    # the manager's agent changing settings while the app is closed: answer and exit, before anything else starts
    if RemoteCli.IsRun():
        return RemoteCli.Run()
    app = BuildApp()
    app.setQuitOnLastWindowClosed(False)
    # a reload's new copy got here while the old one exited; from here on the two would share things
    AppBootstrap.WaitForReplacedProcess()
    # one copy only: launching again focuses the game, like a start with the game already open
    if AppBootstrap.SingleInstance(Constants.App.name, lambda: LibCommon.ActivateGame()):
        return 0
    AppBootstrap.ExitOnCtrlC()
    host = GuiHost(app, GuiBridge.OnGuiMessage)
    GuiBridge.Start(host)
    yorha.Start()
    # once the event loop runs, so the startup's first alert already has a GUI to open in
    QTimer.singleShot(0, lambda: threading.Thread(target=Startup, name="startup", daemon=True).start())
    app.exec()
    yorha.Stop()
    return AppBootstrap.exitCode


if __name__ == "__main__":
    sys.exit(Main())
