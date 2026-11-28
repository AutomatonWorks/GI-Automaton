from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.ScreenNav import BackToScreen, IsInScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils import Logger as LoggerModule
from automaton_commons.utils.Logger import Logger, LogLevel
from automaton_commons.utils.LoginCore import LoginCore
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.Report import GlobalReport
from yorha import ScreenHeight, ScreenWidth, Sleep


class LoginManager(LoginCore):
    # Title screen
    LOGOUT_ICON = PixelDef("0x222222", Position.R, AspectRatio.U, "Login.LOGOUT_ICON", {
        Resolution.FHD: [2403, 984, Offset.NONE],
        Resolution.QHD: [3230, 1310, Offset.NONE],
    })
    SWITCH_CONFIRM = PixelDef("0x393B40", Position.C, AspectRatio.U, "Login.SWITCH_CONFIRM", {
        Resolution.FHD: [1410, 570, Offset.NONE],
        Resolution.QHD: [1900, 820, Offset.NONE],
    })
    OK_CLEAR_LOGIN = PixelDef("0x393B40", Position.C, AspectRatio.U, "Login.OK_CLEAR_LOGIN", {
        Resolution.FHD: [1430, 710, Offset.NONE],
        Resolution.QHD: [1900, 940, Offset.NONE],
    })
    INPUT_LOGIN_BOX = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.INPUT_LOGIN_BOX", {
        Resolution.FHD: [1050, 500, Offset.NONE],
        Resolution.QHD: [1500, 610, Offset.NONE],
    })
    ANOTHER_ACCOUNT = PixelDef("", Position.C, AspectRatio.U, "Login.ANOTHER_ACCOUNT", {
        Resolution.FHD: [1280, 710, Offset.NONE],
        Resolution.QHD: [1720, 940, Offset.NONE],
    })
    START_GAME = PixelDef("0x393B40", Position.C, AspectRatio.U, "Login.START_GAME", {
        Resolution.FHD: [1280, 671, Offset.NONE],
        Resolution.QHD: [1720, 920, Offset.NONE],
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

    class Captcha:
        POPUP = PixelDef("0x5381FD", Position.C, AspectRatio.U, "Login.CAPTCHA_POPUP", {
            Resolution.FHD: [1280, 200, Offset.NONE],
            Resolution.QHD: [1720, 380, Offset.NONE],
        })

    @classmethod
    def IsInLoginScreen(cls, delay):
        Logger.Log("+=+=+ Checking IsInLoginScreen +=+=+", LogLevel.DEBUG)
        return cls.LOGOUT_ICON.Wait(delay, 0, LoggerModule.LOG_WAIT)

    @classmethod
    def IsInGame(cls, delay):
        from gi_automaton.ui_navigation.Game import Game

        return IsInScreen(Game.UI.IN_GAME, delay)

    @classmethod
    def LeaveToLoginScreen(cls):
        from gi_automaton.ui_navigation.Game import Game

        SendKey("Esc")
        if not IsInScreen(Game.PaimonMenu.RETURN_ICON, 1000):
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
            return
        Sleep(200)
        Click(cls.Logout.EXIT_BUTTON, 200)
        if cls.Logout.EXIT_CONFIRM.Wait(3000, 0, LoggerModule.LOG_WAIT):
            Click(cls.Logout.EXIT_CONFIRM)
        cls.IsInLoginScreen(20000)
        Sleep(2000)

    @classmethod
    def IsLoginReloaded(cls):
        return cls.INPUT_LOGIN_BOX.Wait(50, 0, LoggerModule.LOG_WAIT)

    @classmethod
    def SwitchSavedAccount(cls):
        Click(cls.LOGOUT_ICON, 200)
        if cls.SWITCH_CONFIRM.Wait(1000, 0, LoggerModule.LOG_WAIT):
            Click(cls.SWITCH_CONFIRM)
            Click(cls.ANOTHER_ACCOUNT, 300)
        elif cls.OK_CLEAR_LOGIN.Wait(1000, 0, LoggerModule.LOG_WAIT):
            Click(cls.OK_CLEAR_LOGIN)
            Click(cls.ANOTHER_ACCOUNT, 300)
        cls.WaitLogOutReload()

    @classmethod
    def LoginBox(cls):
        return cls.INPUT_LOGIN_BOX

    @classmethod
    def CaptchaPopup(cls):
        return cls.Captcha.POPUP

    @classmethod
    def TermsPopup(cls):
        return cls.Terms.POPUP

    @classmethod
    def ClickStartGame(cls):
        Click(cls.START_GAME, 300)

    @classmethod
    def ClickTermsAccept(cls):
        Click(cls.Terms.AGREE, 300)
        Click(cls.Terms.ACCEPT, 300)

    @classmethod
    def AdvanceLogin(cls):
        Click([ScreenWidth() // 2, (ScreenHeight() // 2) + 300])

    # The captcha can show up right after the credentials, before the terms.
    @classmethod
    def AfterSwitchLogin(cls):
        Sleep(2000)
        cls.IsLoginPuzzle()
