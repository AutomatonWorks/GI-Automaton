from automaton_commons.LibCommon import Click, ClickUntil, ClickWhile, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import UI_TIMEOUT_MS, BackToScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.LoginCore import LoginCore
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.reporting.Report import GlobalReport
from yorha import ScreenHeight, ScreenWidth
from yorha.vision.PixelGroup import AllOf, AnyOf


class LoginManager(LoginCore):
    EMAIL_SETTLE_MS = 300

    # Title screen
    LOGOUT_ICON = PixelDef("0x222222", Position.R, AspectRatio.U, "Login.LOGOUT_ICON", {
        Resolution.FHD: [2402, 982, -72],
        Resolution.WUXGA: [2402, 1102, -72],
        Resolution.QHD: [3230, 1310, -96],
        Resolution.WQXGA: [3230, 1470, -96],
    })
    SWITCH_CONFIRM = PixelDef("0x393B40", Position.C, AspectRatio.U, "Login.SWITCH_CONFIRM", {
        Resolution.FHD: [1415, 615, Offset.NONE],
        Resolution.WUXGA: [1430, 683, Offset.NONE],
        Resolution.QHD: [1900, 820, Offset.NONE],
        Resolution.WQXGA: [1920, 911, Offset.NONE],
    })
    SWITCH_DIALOG_BACKGROUND = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.SWITCH_DIALOG_BACKGROUND", {
        Resolution.FHD: [1145, 615, Offset.NONE],
        Resolution.WUXGA: [1130, 683, Offset.NONE],
        Resolution.QHD: [1540, 820, Offset.NONE],
        Resolution.WQXGA: [1520, 911, Offset.NONE],
    })
    SWITCH_DIALOG = AllOf(SWITCH_DIALOG_BACKGROUND, SWITCH_CONFIRM)
    OK_CLEAR_LOGIN = PixelDef("0x393B40", Position.C, AspectRatio.U, "Login.OK_CLEAR_LOGIN", {
        Resolution.FHD: [1430, 710, Offset.NONE],
        Resolution.WUXGA: [1430, 783, Offset.NONE],
        Resolution.QHD: [1900, 940, Offset.NONE],
        Resolution.WQXGA: [1920, 1044, Offset.NONE],
    })
    CLEAR_LOGIN_OPTIONS = PixelDef("0xF9FAFC", Position.C, AspectRatio.U, "Login.CLEAR_LOGIN_OPTIONS", {
        Resolution.FHD: [1528, 592, Offset.NONE],
        Resolution.WUXGA: [1572, 658, Offset.NONE],
        Resolution.QHD: [2050, 790, Offset.NONE],
        Resolution.WQXGA: [2087, 878, Offset.NONE],
    })
    CLEAR_LOGIN_DIALOG = AllOf(CLEAR_LOGIN_OPTIONS, OK_CLEAR_LOGIN)
    SAVED_LOGIN_BOX = PixelDef("0xC1C2C7", Position.C, AspectRatio.U, "Login.SAVED_LOGIN_BOX", {
        Resolution.FHD: [1582, 360, Offset.NONE],
        Resolution.WUXGA: [1615, 400, Offset.NONE],
        Resolution.QHD: [2122, 480, Offset.NONE],
        Resolution.WQXGA: [2167, 533, Offset.NONE],
    })
    LOGIN_CLOSE = PixelDef("0xC1C2C7", Position.C, AspectRatio.U, "Login.LOGIN_CLOSE", {
        Resolution.FHD: [1570, 308, Offset.NONE],
        Resolution.WUXGA: [1602, 342, Offset.NONE],
        Resolution.QHD: [2107, 411, Offset.NONE],
        Resolution.WQXGA: [2150, 457, Offset.NONE],
    })
    LOGIN_SOCIAL_ICON = PixelDef("0x1878F2", Position.C, AspectRatio.U, "Login.LOGIN_SOCIAL_ICON", {
        Resolution.FHD: [1228, 742, Offset.NONE],
        Resolution.WUXGA: [1222, 825, Offset.NONE],
        Resolution.QHD: [1650, 990, Offset.NONE],
        Resolution.WQXGA: [1642, 1100, Offset.NONE],
    })
    LOGIN_FORM = AllOf(LOGIN_CLOSE, LOGIN_SOCIAL_ICON)
    ANOTHER_ACCOUNT = PixelDef("", Position.C, AspectRatio.U, "Login.ANOTHER_ACCOUNT", {
        Resolution.FHD: [1280, 707, Offset.NONE],
        Resolution.WUXGA: [1280, 786, Offset.NONE],
        Resolution.QHD: [1720, 943, Offset.NONE],
        Resolution.WQXGA: [1720, 1048, Offset.NONE],
    })
    EMAIL_HEADER = PixelDef("", Position.C, AspectRatio.U, "Login.EMAIL_HEADER", {
        Resolution.FHD: [1040, 352, Offset.NONE],
        Resolution.WUXGA: [1013, 392, Offset.NONE],
        Resolution.QHD: [1400, 470, Offset.NONE],
        Resolution.WQXGA: [1364, 522, Offset.NONE],
    })
    EMAIL_FIELD = PixelDef("", Position.C, AspectRatio.U, "Login.EMAIL_FIELD", {
        Resolution.FHD: [1280, 440, Offset.NONE],
        Resolution.WUXGA: [1280, 489, Offset.NONE],
        Resolution.QHD: [1720, 587, Offset.NONE],
        Resolution.WQXGA: [1720, 652, Offset.NONE],
    })
    EMAIL_FOCUSED = PixelDef("0xEAD6A0", Position.C, AspectRatio.U, "Login.EMAIL_FOCUSED", {
        Resolution.FHD: [1280, 409, Offset.NONE],
        Resolution.WUXGA: [1280, 454, Offset.NONE],
        Resolution.QHD: [1720, 545, Offset.NONE],
        Resolution.WQXGA: [1720, 606, Offset.NONE],
    })
    PASSWORD_FIELD = PixelDef("", Position.C, AspectRatio.U, "Login.PASSWORD_FIELD", {
        Resolution.FHD: [1280, 524, Offset.NONE],
        Resolution.WUXGA: [1280, 582, Offset.NONE],
        Resolution.QHD: [1720, 698, Offset.NONE],
        Resolution.WQXGA: [1720, 776, Offset.NONE],
    })
    PASSWORD_FOCUSED = PixelDef("0xEAD6A0", Position.C, AspectRatio.U, "Login.PASSWORD_FOCUSED", {
        Resolution.FHD: [1280, 493, Offset.NONE],
        Resolution.WUXGA: [1280, 548, Offset.NONE],
        Resolution.QHD: [1720, 657, Offset.NONE],
        Resolution.WQXGA: [1720, 730, Offset.NONE],
    })
    START_GAME = PixelDef("", Position.C, AspectRatio.U, "Login.START_GAME", {
        Resolution.FHD: [1280, 671, Offset.NONE],
        Resolution.WUXGA: [1280, 746, Offset.NONE],
        Resolution.QHD: [1720, 895, Offset.NONE],
        Resolution.WQXGA: [1720, 994, Offset.NONE],
    })
    START_SAVED_GAME = PixelDef("", Position.C, AspectRatio.U, "Login.START_SAVED_GAME", {
        Resolution.FHD: [1280, 629, Offset.NONE],
        Resolution.WUXGA: [1280, 699, Offset.NONE],
        Resolution.QHD: [1720, 839, Offset.NONE],
        Resolution.WQXGA: [1720, 932, Offset.NONE],
    })

    # Assumed to be the notice ZZZ shows, same place and text: no Genshin capture has it yet.
    LOGIN_NOTICE = PixelDef("", Position.C, AspectRatio.U, "Login.LOGIN_NOTICE", {
        Resolution.FHD: [1031, 63, 1529, 102, Offset.NONE],
        Resolution.QHD: [1388, 84, 2052, 136, Offset.NONE],
    })

    class Logout:
        # Paimon menu "Return to Title Screen" button (bottom-left of menu)
        EXIT_BUTTON = PixelDef("0xD3BC8E", Position.L, AspectRatio.U, "Logout.EXIT_BUTTON", {
            Resolution.FHD: [100, 1027, Offset.NONE],
            Resolution.QHD: [135, 1370, Offset.NONE],
        })
        # Confirmation popup that appears after clicking EXIT_BUTTON
        EXIT_CONFIRM = PixelDef("0xFF5C5C", Position.C, AspectRatio.U, "Logout.EXIT_CONFIRM", {
            Resolution.FHD: [1017, 540, Offset.NONE],
            Resolution.QHD: [1367, 720, Offset.NONE],
        })

    class EULA:
        POPUP = PixelDef("", Position.C, AspectRatio.U, "EULA.POPUP", {
            Resolution.FHD: [1280, 400, Offset.NONE],
            Resolution.QHD: [1720, 520, Offset.NONE],
        })
        AGREE = PixelDef("", Position.C, AspectRatio.U, "EULA.AGREE", {
            Resolution.FHD: [1280, 700, Offset.NONE],
            Resolution.QHD: [1720, 910, Offset.NONE],
        })
        ACCEPT = PixelDef("", Position.C, AspectRatio.U, "EULA.ACCEPT", {
            Resolution.FHD: [1280, 800, Offset.NONE],
            Resolution.QHD: [1720, 1040, Offset.NONE],
        })

    class Terms:
        POPUP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "ToS.TERMS_POPUP", {
            Resolution.FHD: [1280, 870, Offset.NONE],
            Resolution.QHD: [1720, 1170, Offset.NONE],
        })
        AGREE = PixelDef("", Position.C, AspectRatio.U, "ToS.TERMS_AGREE", {
            Resolution.FHD: [900, 490, Offset.NONE],
            Resolution.QHD: [1215, 655, Offset.NONE],
        })
        ACCEPT = PixelDef("0x393B40", Position.C, AspectRatio.U, "ToS.TERMS_ACCEPT", {
            Resolution.FHD: [1500, 815, Offset.NONE],
            Resolution.QHD: [2000, 1090, Offset.NONE],
        })

        DIALOG = AllOf(POPUP, ACCEPT)

    class Puzzle:
        POPUP = PixelDef("0x5381FD", Position.C, AspectRatio.U, "Login.PUZZLE_POPUP", {
            Resolution.FHD: [1280, 200, Offset.NONE],
            Resolution.QHD: [1720, 380, Offset.NONE],
        })

    @classmethod
    def IsInLoginScreen(cls, delay):
        Logger.Log("+=+=+ Checking IsInLoginScreen +=+=+", LogLevel.DEBUG)
        ready = AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX, cls.CLEAR_LOGIN_DIALOG, cls.SWITCH_DIALOG, cls.LOGOUT_ICON)
        return ready.Wait(delay, 0, LoggerModule.LOG_WAIT)

    @classmethod
    def InGameScreen(cls):
        from gi_automaton.ui_navigation.Game import Game

        return Game.UI.IN_GAME

    @classmethod
    def LeaveToLoginScreen(cls):
        from gi_automaton.ui_navigation.Game import Game

        if not SendKeyUntil("Esc", Game.PaimonMenu.RETURN_ICON, 3000, 2):
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
            return
        # The menu slides in and drops clicks until it settles: click until the popup asks to confirm.
        ClickUntil(cls.Logout.EXIT_BUTTON, cls.Logout.EXIT_CONFIRM, 1000, 0, UI_TIMEOUT_MS)
        ClickWhile(cls.Logout.EXIT_CONFIRM, cls.Logout.EXIT_CONFIRM, settleMs=250)
        cls.IsInLoginScreen(20000)

    @classmethod
    def IsLoginReloaded(cls):
        return AnyOf(cls.SAVED_LOGIN_BOX, cls.LOGIN_FORM).Wait(50, 0, LoggerModule.LOG_WAIT)

    @classmethod
    def SwitchSavedAccount(cls):
        reloadScreen = AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX)
        if not reloadScreen.Wait(50):
            confirm = AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX, cls.SWITCH_DIALOG, cls.CLEAR_LOGIN_DIALOG)
            if not confirm.Wait(50):
                if not cls.LOGOUT_ICON.Wait(UI_TIMEOUT_MS):
                    raise RuntimeError("Account switcher is unavailable on the title screen")
                # Retrying the title click can enter the current account during a transition.
                Click(cls.LOGOUT_ICON)
                confirm.WaitError(10000)
            if confirm.matched is cls.SWITCH_DIALOG:
                # The saved account's Start Game button shares the OK button's location and colour.
                ClickWhile(cls.SWITCH_CONFIRM, cls.SWITCH_DIALOG, timeout=UI_TIMEOUT_MS, retryMs=1000)
                confirm = AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX, cls.CLEAR_LOGIN_DIALOG)
                confirm.WaitError(UI_TIMEOUT_MS)
            if confirm.matched is cls.CLEAR_LOGIN_DIALOG:
                ClickWhile(cls.OK_CLEAR_LOGIN, cls.CLEAR_LOGIN_DIALOG, timeout=UI_TIMEOUT_MS, retryMs=1000)
            reloadScreen.WaitError(UI_TIMEOUT_MS)

        if reloadScreen.matched is cls.SAVED_LOGIN_BOX:
            ClickWhile(cls.ANOTHER_ACCOUNT, cls.SAVED_LOGIN_BOX, timeout=UI_TIMEOUT_MS, retryMs=1000)
            cls.LOGIN_FORM.WaitError(UI_TIMEOUT_MS)

    @classmethod
    def LoginBox(cls):
        return cls.LOGIN_FORM

    @classmethod
    def FocusEmailField(cls):
        cls.LOGIN_FORM.WaitError(UI_TIMEOUT_MS)
        Click(cls.EMAIL_HEADER)
        ClickUntil(cls.EMAIL_FIELD, cls.EMAIL_FOCUSED, 250, 20, UI_TIMEOUT_MS)
        cls.LOGIN_FORM.WaitError(50)

    @classmethod
    def FocusPasswordField(cls):
        super().FocusPasswordField()
        cls.LOGIN_FORM.WaitError(50)
        if not cls.PASSWORD_FOCUSED.Wait(250, 20):
            ClickUntil(cls.PASSWORD_FIELD, cls.PASSWORD_FOCUSED, 250, 20, UI_TIMEOUT_MS)
        cls.LOGIN_FORM.WaitError(50)

    @classmethod
    def BeginLogin(cls):
        ready = AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX, cls.PuzzlePopup(), cls.TermsPopup(), cls.LOGOUT_ICON)
        return ready.Wait(cls.LOGIN_SCREEN_MS)

    @classmethod
    def PuzzlePopup(cls):
        return cls.Puzzle.POPUP

    @classmethod
    def TermsPopup(cls):
        return cls.Terms.DIALOG

    @classmethod
    def ClickStartGame(cls):
        if cls.LOGIN_FORM.Wait(50):
            Click(cls.START_GAME)

    @classmethod
    def ClickTermsAccept(cls):
        Click(cls.Terms.AGREE, 300)
        Click(cls.Terms.ACCEPT, 300)

    @classmethod
    def AdvanceLogin(cls):
        if cls.SAVED_LOGIN_BOX.Wait(50):
            Click(cls.START_SAVED_GAME)
        elif not cls.LOGIN_FORM.Wait(50):
            Click([ScreenWidth() // 2, (ScreenHeight() // 2) + 300])
