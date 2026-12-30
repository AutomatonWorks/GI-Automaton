from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, WaitGone
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Sleep, TickCount


class BattlePass:
    GNOSTIC_EX = PixelDef("0xE6455F", Position.C, AspectRatio.U, "BattlePass.GNOSTIC_EX", {
        Resolution.FHD: [1217, 21, Offset.NONE],
        Resolution.QHD: [1635, 28, Offset.NONE],
    })
    MISSIONS_EX = PixelDef("0xE6455F", Position.C, AspectRatio.U, "BattlePass.MISSIONS_EX", {
        Resolution.FHD: [1314, 21, Offset.NONE],
        Resolution.QHD: [1764, 28, Offset.NONE],
    })
    # Underline below the selected tab
    GNOSTIC_TAB = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "BattlePass.GNOSTIC_TAB", {
        Resolution.FHD: [1184, 93, Offset.NONE],
        Resolution.QHD: [1591, 124, Offset.NONE],
    })
    MISSIONS_TAB = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "BattlePass.MISSIONS_TAB", {
        Resolution.FHD: [1280, 93, Offset.NONE],
        Resolution.QHD: [1720, 124, Offset.NONE],
    })
    THIRD_TAB = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "BattlePass.THIRD_TAB", {
        Resolution.FHD: [1373, 93, Offset.NONE],
        Resolution.QHD: [1845, 124, Offset.NONE],
    })
    TAB_ORDER = {"gnostic": 1, "missions": 2, "third": 3}
    TAB_VARIATION = 10
    # How long the X has to stay normal after Claim All to rule out a level up, and to call the animation over
    NO_LEVEL_UP_MS = 400
    LEVEL_UP_SETTLE_MS = 80
    LEVEL_UP_MAX_MS = 5000
    # How long the Gnostic Hymn red dot gets to clear after Claim All
    CLAIM_CLEAR_MS = 2000

    @classmethod
    def ClaimBattlePass(cls):
        Logger.Log("+++ BP Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("battlepass.step_checking"))

        if not IsInScreen(Game.UI.IN_GAME, 20000):
            Logger.Log("BP: The game screen did not show up, not checked", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.BATTLEPASS, Locale.Get("report.game_not_shown"))
            return
        # Check if there's a red dot on the battlepass icon
        if not Game.BattlePassEXChecker():
            GlobalReport.AddItem("nothing", Report.BATTLEPASS, Report.NOTHING_TO_CLAIM)
            return

        opened = SendKeyUntil(Key.BattlePass, Back.NORMAL)
        if opened:
            # The menu ignores keys while it slides in
            Sleep(300)
            Logger.Log("BP: Entered BP menu", LogLevel.DEBUG)
            cls._ClaimOpenPass()
        StatusOverlay.Step(Locale.Get("step.back_to_game"))
        BackToScreen(Game.UI.IN_GAME, 10, 500, 250)
        if opened:
            GlobalReport.AddItem("done", Report.BATTLEPASS)
        else:
            GlobalReport.AddItem("failed", Report.BATTLEPASS, Locale.Get("report.screen_not_opened"))

    @classmethod
    def _ClaimOpenPass(cls):
        # Click on the "Missions" tab ONLY if there's a red exclamation
        if cls.MISSIONS_EX.Wait(302, 0, LoggerModule.LOG_WAIT):
            gnosticPending = cls._ClaimMissions()
        else:
            gnosticPending = cls.GNOSTIC_EX.Wait(1003, 0, LoggerModule.LOG_WAIT)
        # If "Gnostic Hymn" has a red dot, click on "claim all"
        if gnosticPending:
            cls._ClaimLevelRewards()

    # Returns whether the missions gave a level and the "Gnostic Hymn" tab is open to claim it.
    @classmethod
    def _ClaimMissions(cls):
        StatusOverlay.Step(Locale.Get("battlepass.step_missions"))
        if not cls._GoToTab("missions"):
            return False
        Logger.Log("BP: Entered Missions tab", LogLevel.DEBUG)
        SendKey("f")
        if not cls._WaitLevelUp():
            Logger.Log("BP: No level up from the missions", LogLevel.DEBUG)
            return False
        if not cls._GoToTab("gnostic"):
            return False
        Logger.Log("BP: Gnostic Hymn rewards tab", LogLevel.DEBUG)
        return True

    # One Q or E from wherever the menu is, then waits for the underline to rest on `target`.
    @classmethod
    def _GoToTab(cls, target):
        current = cls._TabNow()
        if current == target:
            return True
        if current == "none":
            Logger.Log("BP: No tab underline found, not pressing anything", LogLevel.WARN)
            return False
        key = "e" if (cls.TAB_ORDER[target] > cls.TAB_ORDER[current]) else "q"
        SendKey(key)
        if cls._WaitTab(target, 1500):
            return True
        Logger.Log("BP: " + key.upper() + " did not reach the " + target + " tab", LogLevel.WARN)
        return False

    # The underline slides between tabs, so a tab only counts once it stays lit.
    @classmethod
    def _WaitTab(cls, target, timeout):
        deadline = TickCount() + timeout
        while TickCount() < deadline:
            if cls._TabNow() == target:
                Sleep(80)
                if cls._TabNow() == target:
                    return True
            Sleep(20)
        return False

    @classmethod
    def _TabNow(cls):
        for name, pixel in cls._Tabs().items():
            if pixel.Wait(1, cls.TAB_VARIATION, False):
                return name
        return "none"

    @classmethod
    def _Tabs(cls):
        return {"gnostic": cls.GNOSTIC_TAB, "missions": cls.MISSIONS_TAB, "third": cls.THIRD_TAB}

    # The level up animation dims the whole menu, X included, and clears by itself; Esc would leave the menu.
    # Watches the X until it has been back to its normal color for a moment. Returns whether it ever dimmed.
    @classmethod
    def _WaitLevelUp(cls):
        leveledUp = False
        normalSince = TickCount()
        deadline = TickCount() + cls.LEVEL_UP_MAX_MS
        while TickCount() < deadline:
            if not Back.NORMAL.Wait(1, 0, False):
                leveledUp = True
                normalSince = TickCount()
            elif (TickCount() - normalSince) >= (cls.LEVEL_UP_SETTLE_MS if leveledUp else cls.NO_LEVEL_UP_MS):
                return leveledUp
            Sleep(20)
        Logger.Log("BP: The level up animation did not clear", LogLevel.WARN)
        return False

    @classmethod
    def _ClaimLevelRewards(cls):
        Logger.Log("BP: Claiming all level rewards", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("battlepass.step_rewards"))
        SendKey("f")
        WaitGone(cls.GNOSTIC_EX, cls.CLAIM_CLEAR_MS)
