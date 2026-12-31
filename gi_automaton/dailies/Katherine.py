from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.dailies.KathMovement import KathMovement
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Bag import Bag
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back, Confirm
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.locks.Lock import Lock
from yorha import Sleep, TickCount


class Katherine:
    OPTIONS_TIMEOUT_MS = 15000

    class Menu:
        # Cream arrow between the F key box and the selected option, its column as wide as its swing
        OPTIONS = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Katherine.OPTIONS", {
            Resolution.FHD: [1686, 315, 1695, 645, Offset.KATH],
            Resolution.QHD: [2262, 420, 2273, 860, Offset.KATH],
        })
        DAILIES = PixelDef("0xFFCC32", Position.C, AspectRatio.U, "Katherine.DAILIES", {
            Resolution.FHD: [1750, 300, 1850, 450, Offset.KATH],
            Resolution.QHD: [2360, 430, 2500, 580, Offset.KATH],
        })
        EXPEDITION = PixelDef("0xFFCC32", Position.C, AspectRatio.U, "Katherine.EXPEDITION", {
            Resolution.FHD: [1750, 451, 1850, 600, Offset.KATH],
            Resolution.QHD: [2360, 630, 2500, 780, Offset.KATH],
        })

    class Expeditions:
        CLAIM = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "Expeditions.CLAIM_BUTTON", {
            Resolution.FHD: [200, 1000, Offset.NONE],
            Resolution.QHD: [195, 1350, Offset.NONE],
        })
        DISPATCH_AGAIN = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Expeditions.CONFIRM_BUTTON", {
            Resolution.FHD: [1507, 1020, Offset.NONE],
            Resolution.QHD: [2000, 1330, Offset.NONE],
        })

    @classmethod
    def OpenKathFromAnywhere(cls):
        Logger.Log("+=+=+ OpenKathFromAnywhere +=+=+", LogLevel.DEBUG)
        inFrontOfKath = Bag.DIALOGUE_BOX.Wait(250)
        if not inFrontOfKath:
            StatusOverlay.Step(Locale.Get("katherine.step_walking"))
        if (not inFrontOfKath) and (not KathMovement.ToKath()):
            return False
        return cls.OpenKath()

    @classmethod
    def OpenKath(cls):
        Logger.Log("+=+=+ OpenKath +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("katherine.step_opening"))
        if not WorldMovement.Interact():
            return False
        start = TickCount()
        while not cls.Menu.OPTIONS.Wait(100, 0, False):
            if (TickCount() - start) >= cls.OPTIONS_TIMEOUT_MS:
                Logger.Log("Katheryne's options did not show", LogLevel.ERROR)
                return False
            SendKey(Key.Jump)
        Sleep(200)
        return True

    @classmethod
    def DoKath(cls):
        Logger.Log("+=+=+ DoKath +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("katherine.step_checking"))
        # Determine what's available
        dayResult = cls.Menu.DAILIES.Wait()
        expResult = cls.Menu.EXPEDITION.Wait()
        Logger.Log("Kath Dailies: " + ("Found" if dayResult else "Not Found"), LogLevel.DEBUG)
        Logger.Log("Kath Expeditions: " + ("Found" if expResult else "Not Found"), LogLevel.DEBUG)

        if dayResult:
            cls._ClaimDailies(dayResult)
            Lock.UpdateLock(Lock.KATH_DAILIES)
        if expResult:
            if IsInScreen(Game.UI.IN_GAME, 100):
                cls.OpenKath()
            expOk = cls._ClaimExpeditions(expResult)
            if expOk:
                Lock.UpdateLock(Lock.KATH_EXPEDITIONS)
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            return bool(dayResult or expOk)
        if dayResult:
            return True
        # If dailies and expeditions are NOT available, you end here.
        if not IsInScreen(Game.UI.IN_GAME, 100):
            cls._ExitKath()
            return True
        return False

    @staticmethod
    def _ExitKath():
        StatusOverlay.Step(Locale.Get("katherine.step_leaving"))
        Sleep(200)
        SendKey("esc")
        for _ in range(5):
            Sleep(100)
            SendKey(Key.Jump)
        # The farewell can still be typing during those
        for _ in range(10):
            if IsInScreen(Game.UI.IN_GAME, 500):
                break
            SendKey(Key.Jump)

    @staticmethod
    def _ClaimDailies(foundDailies):
        Logger.Log("Found dailies Kath button", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("katherine.step_dailies"))
        # Click the kath expedition button
        Click(foundDailies, 200)
        # Discard reward screens
        Click(Confirm.OPTIONS_2, 700)
        while not IsInScreen(Game.UI.IN_GAME, 800):
            Click(Confirm.OPTIONS_2, 200)

    @classmethod
    def _ClaimExpeditions(cls, foundExpedition):
        Logger.Log("+=+=+ ClaimExpeditions +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("katherine.step_expeditions"))
        # Click the kath expedition button
        Logger.Log("Found expedition Kath button", LogLevel.DEBUG)
        Click(foundExpedition)
        if Back.NORMAL.Wait(1000, 0, LoggerModule.LOG_WAIT):
            # Claim and dispatch again
            Logger.Log("Claiming and dispatch expeditions", LogLevel.DEBUG)
            Click(cls.Expeditions.CLAIM, 200)
            Click(cls.Expeditions.DISPATCH_AGAIN, 800)
            return True
        return False
