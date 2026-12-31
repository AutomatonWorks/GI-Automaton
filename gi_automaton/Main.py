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
from automaton_commons.gui import ConfigPayloadCore
from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus import AccountSelectorCore, MacroMenuCore, StageSelectCore
from automaton_commons.gui.menus.StageSelectCore import PrepareStageSelect, PresetStageChosen
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote import RemoteCli, RemoteSchema
from automaton_commons.remote.AccountLaunch import AccountLaunch
from automaton_commons.types import StageDatabaseCore
from automaton_commons.utils.calendar import CalendarUpdate, Reminder
from automaton_commons.utils.config import IniUpdater
from automaton_commons.utils.config import IniValidator as IniValidatorModule
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics import DevMode as DevModeModule
from automaton_commons.utils.diagnostics.DevMode import DevMode
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch import LauncherCore
from automaton_commons.utils.launch import LaunchFlow as LaunchFlowModule
from automaton_commons.utils.launch.LaunchFlow import LaunchFlow
from automaton_commons.utils.lifecycle import AppBootstrap as AppBootstrapModule
from automaton_commons.utils.lifecycle.AppBootstrap import AppBootstrap
from automaton_commons.utils.login.AccountHotkeys import AccountHotkeys
from automaton_commons.utils.macros import BasicAutoCore, MacroStack
from automaton_commons.utils.reporting import ReportCore
from automaton_commons.utils.screen import ImageLoader
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from automaton_commons.utils.updates import AppVersion
from gi_automaton import Constants
from gi_automaton.gui.AccountDetails import AccountDetails
from gi_automaton.gui.ConfigPayload import AccountForm, ConfigBlock
from gi_automaton.gui.MacroMenu import MacroMenu
from gi_automaton.gui.StageSelectLogic import StageSelectHooks
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.login.AccountCheck import AccountCheck
from gi_automaton.login.LoginManager import LoginManager
from gi_automaton.suites.LauncherSuites import LauncherSuites
from gi_automaton.types.LaunchOption import LaunchOption
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.utils.calendar.BountyWarning import BountyWarning
from gi_automaton.utils.calendar.ResetRules import ResetRules
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport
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
    IniUpdater.SCHEMA_FILE = os.path.join(PACKAGE_DIR, "utils", "config", "IniGenerator.py")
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
    AccountSelectorCore.AccountDetails = AccountDetails
    StageSelectCore.State = State
    StageSelectCore.StageSelectHooks = StageSelectHooks
    StageSelectCore.StageDatabase = StageDatabase
    StageSelectCore.StageTypeDatabase = StageTypeDatabase
    StageSelectCore.configBlock = ConfigBlock
    AccountLaunch.adapter = AccountCheck.Adapter()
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
    from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
    from gi_automaton.ui_navigation.keyhints.activities.EventsScreen import EventsScreen
    from gi_automaton.ui_navigation.keyhints.activities.MailboxScreen import MailboxScreen
    from gi_automaton.ui_navigation.keyhints.activities.RewardScreen import RewardScreen
    from gi_automaton.ui_navigation.keyhints.activities.TeapotScreen import TeapotScreen
    from gi_automaton.ui_navigation.keyhints.crafting.CraftGrids import CraftGrids
    from gi_automaton.ui_navigation.keyhints.crafting.ForgeScreen import ForgeScreen
    from gi_automaton.ui_navigation.keyhints.crafting.QuantityKeys import QuantityKeys
    from gi_automaton.ui_navigation.keyhints.dialogue.DialogueScreen import DialogueScreen
    from gi_automaton.ui_navigation.keyhints.dialogue.OneOptionDialog import OneOptionDialog
    from gi_automaton.ui_navigation.keyhints.dialogue.TwoOptionDialog import TwoOptionDialog
    from gi_automaton.ui_navigation.keyhints.equipment.EquipButtons import EquipButtons
    from gi_automaton.ui_navigation.keyhints.equipment.EquipGrids import EquipGrids
    from gi_automaton.ui_navigation.keyhints.equipment.SalvageScreen import SalvageScreen
    from gi_automaton.ui_navigation.keyhints.inventory.BagButtons import BagButtons
    from gi_automaton.ui_navigation.keyhints.inventory.BagGrids import BagGrids

    # a new list, so a refresh running on the timer thread keeps iterating the old one
    ScreenKeys.sets = []
    ScreenKeys.Register(BagButtons.All())
    ScreenKeys.Register(BagGrids.All())
    ScreenKeys.Register(CraftGrids.All())
    ScreenKeys.Register(TeapotScreen.All())
    ScreenKeys.Register(DialogueScreen.All())
    ScreenKeys.Register(EquipGrids.All())
    ScreenKeys.Register(EquipButtons.All())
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
    match launchMode:
        case LaunchOption.LAUNCH_GUI:
            Logger.Log("Launch Mode selected: Launch menu", LogLevel.INFO)
            LaunchFlow.ShowMenu()
        case LaunchOption.LAUNCH:
            Logger.Log("Launch Mode selected: Just Launch the game", LogLevel.INFO)
            LauncherSuites.OpenGame()
        case LaunchOption.LAUNCH_LOGIN:
            Logger.Log("Launch Mode selected: Launch + Enter the game", LogLevel.INFO)
            StatusOverlay.RunMacro(buttons[LaunchOption.LAUNCH_LOGIN]["label"], lambda: LauncherSuites.LogIn())
        case LaunchOption.DAILIES:
            Logger.Log("Launch Mode selected: Launch + Enter + BP", LogLevel.INFO)
            StatusOverlay.RunMacro(buttons[LaunchOption.DAILIES]["label"], lambda: LauncherSuites.PlayGameDailies())
        case LaunchOption.DAILIES_ENERGY:
            Logger.Log("Launch Mode selected: Launch + Enter + DoDailiesEnergyPreset", LogLevel.INFO)
            if not PresetStageChosen(stageChosen):
                # Cancelling the picker must not leave the user with no window at all
                LaunchFlow.ShowMenu()
                return
            StatusOverlay.RunMacro(buttons[LaunchOption.DAILIES_ENERGY]["label"],
                                   lambda: LauncherSuites.PlayGameDailiesEnergyPreset())
        case LaunchOption.DAILIES_MILIASTRA:
            Logger.Log("Launch Mode selected: Launch + Enter + BP + Miliastra", LogLevel.INFO)
            StatusOverlay.RunMacro(buttons[LaunchOption.DAILIES_MILIASTRA]["label"],
                                   lambda: LauncherSuites.PlayGameDailiesMiliastra())
        case LaunchOption.EVERYTHING:
            Logger.Log("Launch Mode selected: Launch + Enter + DoDailiesEnergyPreset + Miliastra", LogLevel.INFO)
            if not PresetStageChosen(stageChosen):
                LaunchFlow.ShowMenu()
                return
            StatusOverlay.RunMacro(buttons[LaunchOption.EVERYTHING]["label"], lambda: LauncherSuites.PlayGameEverything())
        case _:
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

        {"name": "DoDailiesHK", "default": "~F7", "opt": "P0 T1",
         "func": _Run("Do dailies", _Macro("suites.MacroSuites", "MacroSuites", "DoDailies"))},
        {"name": "DoDailiesMiliastraHK", "default": "~NumpadAdd", "opt": "P0 T1",
         "func": _Run("Do dailies and Miliastra", _Macro("suites.MacroSuites", "MacroSuites", "DoDailiesMiliastra"))},
        {"name": "DoDailiesEnergyHK", "default": "~F11", "opt": "P0 T1",
         "func": _Run("Do dailies and resin", _Macro("suites.MacroSuites", "MacroSuites", "DoDailiesEnergy"))},
        {"name": "DoDailiesEnergyPresetHK", "default": "~Alt & F11", "opt": "P0 T1",
         "func": _Run("Do preset stage", _Macro("suites.MacroSuites", "MacroSuites", "DoDailiesEnergyPreset"))},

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
    from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
    from gi_automaton.suites.MacroSuites import MacroSuites
    from gi_automaton.testing.Tests import TestFunction

    IniValidator.MakeHotkey(HotkeyDefs())
    DevMode.RegisterHotkeys(_Run("Test function", TestFunction))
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
            "savFile": True,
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

        # ==========================================
        # Launching after everything has been set up
        # ==========================================

        # IMPORTANT: Decide must be called AFTER hotkey definitions to allow reloading !!!
        #            With more complex LaunchOptions the more needed it is to be allow reloading
        AppBootstrap.FinishStartup()
        PrepareStageSelect()
        LaunchFlow.Decide()
    except SystemExit:
        pass
    except Exception as error:
        # An AHK auto-execute error stops the section and shows AHK's error dialog; the hotkeys already set
        # up keep working. AHK always had a tray icon to exit from: without ours yet, exit after the dialog.
        Logger.LogException(error)
        GlobalReport.ShowError(error, Locale.Get("app.unhandled_error.heading"))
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
