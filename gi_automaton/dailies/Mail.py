from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import UI_TIMEOUT_MS, BackToScreen, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back
from gi_automaton.utils.reporting.Report import GlobalReport, Report

# How long the mailbox gets to show "Claim all" after its entry is clicked, and how long each click waits for it
MAILBOX_OPEN_MS = 6000
MAILBOX_RETRY_MS = 1500


class Mail:
    MAIL_EX = PixelDef("0xE6455F", Position.L, AspectRatio.U, "Mail.MAIL_EX", {
        Resolution.FHD: [154, 580, Offset.NONE],
        Resolution.QHD: [204, 774, Offset.NONE],
    })
    CLAIM_ALL = PixelDef("0xFFCC33", Position.L, AspectRatio.U, "Mail.CLAIM_ALL", {
        Resolution.FHD: [221, 1012, Offset.NONE],
        Resolution.QHD: [294, 1350, Offset.NONE],
    })

    @classmethod
    def _CheckMail(cls):
        Logger.Log("+++ CheckMail Start", LogLevel.DEBUG)

        if not IsInScreen(Game.UI.IN_GAME, 500):
            return cls._ReportFailed("report.game_not_shown")
        if Game.UI.PAIMON_ICON_EX.Wait(50, 0, LoggerModule.LOG_WAIT):
            # Open Paimon Menu
            if not SendKeyUntil("esc", Game.PaimonMenu.RETURN_ICON, UI_TIMEOUT_MS, 2):
                return cls._ReportFailed("report.screen_not_opened")

            if cls.MAIL_EX.Wait(700, 0, LoggerModule.LOG_WAIT):
                return True
            else:
                Back.Once()
        GlobalReport.AddItem("nothing", Report.MAIL, Report.NOTHING_TO_CLAIM)
        return False

    @staticmethod
    def _ReportFailed(reason: str) -> bool:
        Logger.Log("Mail not claimed: " + Locale.Get(reason), LogLevel.ERROR)
        GlobalReport.AddItem("failed", Report.MAIL, Locale.Get(reason))
        return False

    @classmethod
    def ClaimAllMail(cls):
        StatusOverlay.Step(Locale.Get("mail.step_opening"))
        if cls._CheckMail():
            Logger.Log("+++ ClaimAllMail Start", LogLevel.DEBUG)
            StatusOverlay.Step(Locale.Get("mail.step_claiming"))

            # Opens the mailbox and waits until the "Claim all" button is visible
            if ClickUntil(cls.MAIL_EX, cls.CLAIM_ALL, MAILBOX_RETRY_MS, timeout=MAILBOX_OPEN_MS, raiseOnTimeout=False):
                Click(cls.CLAIM_ALL, 300)
                GlobalReport.AddItem("done", Report.MAIL)
            elif cls.MAIL_EX.Wait(50, 0, LoggerModule.LOG_WAIT):
                # the mark is still there: the mailbox never opened
                cls._ReportFailed("report.screen_not_opened")
            else:
                GlobalReport.AddItem("nothing", Report.MAIL, Report.NOTHING_TO_CLAIM)
            StatusOverlay.Step(Locale.Get("step.back_to_game"))
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
