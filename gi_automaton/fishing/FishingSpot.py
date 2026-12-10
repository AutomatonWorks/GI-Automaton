from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.types.PixelGroup import AllOf
from automaton_commons.utils import Logger as LoggerModule
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.keyhints.TwoOptionDialog import TwoOptionDialog
from gi_automaton.utils.Key import Key

# Leaving and re-entering fishing mode at the spot the character stands on. QHD measured on full 3440x1440
# captures; FHD is derived, and the thin exit ring may need re-measuring there.


class FishingSpot:

    # Cream arrow between the F key box and the "Fishing" prompt. Markers are cream only: white and dark pixels
    # match the world too often. Only checked in the open world (the stop-fishing dialog is cream there too).
    PROMPT = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "FishingSpot.PROMPT", {
        Resolution.FHD: [1566, 539, Offset.NONE],
        Resolution.QHD: [2101, 719, Offset.NONE],
    })

    # Start Fishing in the Prepare to Fish panel: two points of the cream button. Its right end only lands once
    # the panel finished sliding in.
    START_PILL = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "FishingSpot.START_PILL", {
        Resolution.FHD: [1940, 1014, Offset.NONE],
        Resolution.QHD: [2614, 1352, Offset.NONE],
    })
    START_PILL_END = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "FishingSpot.START_PILL_END", {
        Resolution.FHD: [2250, 1014, Offset.NONE],
        Resolution.QHD: [3027, 1352, Offset.NONE],
    })
    START_PANEL = AllOf(START_PILL, START_PILL_END)
    START_BUTTON = PixelDef("", Position.R, AspectRatio.U, "FishingSpot.START_BUTTON", {
        Resolution.FHD: [2067, 1014, Offset.NONE],
        Resolution.QHD: [2783, 1352, Offset.NONE],
    })

    # Fishing mode: the cream ring of the exit icon that replaces Paimon (top and left of the ring; the left
    # alone also matches the Paimon menu)
    EXIT_RING_TOP = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "FishingSpot.EXIT_RING_TOP", {
        Resolution.FHD: [129, 20, Offset.NONE],
        Resolution.QHD: [172, 27, Offset.NONE],
    })
    EXIT_RING_LEFT = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "FishingSpot.EXIT_RING_LEFT", {
        Resolution.FHD: [105, 43, Offset.NONE],
        Resolution.QHD: [140, 57, Offset.NONE],
    })
    FISHING_HUD = AllOf(EXIT_RING_TOP, EXIT_RING_LEFT)

    SCREEN_TIMEOUT_MS = 5000
    # One look: PixelColor.Wait(0) waits forever, it is not a single check
    CHECK_ONCE_MS = 1
    PROMPT_CHECK_MS = 1000
    # How long the start of the macro looks for Prepare to Fish and for the open world
    START_CHECK_MS = 1000
    JUMP_ATTEMPTS = 3
    # Start Fishing only takes clicks this long after its ring shows (user, 2026-11-22)
    START_CLICKABLE_MS = 250
    FISHING_HUD_TIMEOUT_MS = 3000
    START_ATTEMPTS = 3
    WORLD_TIMEOUT_MS = 20000
    VARIATION = 10

    # Esc asks whether to stop fishing; Confirm puts the rod away.
    @classmethod
    def Leave(cls):
        StatusOverlay.Step(Locale.Get("fishing.step_leaving_spot"))
        SendKey("Esc")
        if not TwoOptionDialog.PANEL.Wait(cls.SCREEN_TIMEOUT_MS, TwoOptionDialog.PIXEL_VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("FishingSpot: no exit dialog after Esc.", LogLevel.ERROR)
            return False
        Click(TwoOptionDialog.CONFIRM_BUTTON)
        if not IsInScreen(Game.UI.IN_GAME, cls.WORLD_TIMEOUT_MS):
            Logger.Log("FishingSpot: not back in the open world after leaving fishing.", LogLevel.ERROR)
            return False
        Logger.Log("Fishing: left the fishing spot, back in the open world.", LogLevel.INFO)
        return True

    # From wherever the player started the macro: Prepare to Fish open, standing at the spot, or already fishing.
    @classmethod
    def EnsureFishing(cls):
        if cls.START_PANEL.Wait(cls.START_CHECK_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("Fishing: starting from Prepare to Fish.", LogLevel.INFO)
            return cls._Start()
        if IsInScreen(Game.UI.IN_GAME, cls.START_CHECK_MS):
            Logger.Log("Fishing: starting from the open world at the fishing spot.", LogLevel.INFO)
            return cls.Enter()
        Logger.Log("Fishing: starting with the rod already out.", LogLevel.INFO)
        return True

    # F opens Prepare to Fish with the last bait; Start Fishing takes the rod out. The Fishing prompt hides while
    # the character plays an idle animation, and a jump cancels that.
    @classmethod
    def Enter(cls):
        StatusOverlay.Step(Locale.Get("fishing.step_back_to_spot"))
        if (not cls.PROMPT.Wait(cls.PROMPT_CHECK_MS, cls.VARIATION, LoggerModule.LOG_WAIT)) and (not cls._JumpForPrompt()):
            Logger.Log(f"FishingSpot: no Fishing prompt after {cls.JUMP_ATTEMPTS} jumps.", LogLevel.ERROR)
            return False
        SendKey(Key.Interact)
        if not cls.START_PANEL.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("FishingSpot: Prepare to Fish did not open after F.", LogLevel.ERROR)
            return False
        return cls._Start()

    @classmethod
    def _Start(cls):
        if not cls._ClickStart():
            Logger.Log(f"FishingSpot: Prepare to Fish stayed open after {cls.START_ATTEMPTS} clicks on Start Fishing.",
                       LogLevel.ERROR)
            return False
        return True

    # Done once the fishing HUD shows. The button may ignore a click while the panel slides in, so it is clicked
    # again only while the panel is still there: a click once fishing started would cast.
    @classmethod
    def _ClickStart(cls):
        for _ in range(cls.START_ATTEMPTS):
            Click(cls.START_BUTTON, cls.START_CLICKABLE_MS)
            if cls.FISHING_HUD.Wait(cls.FISHING_HUD_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
                Logger.Log("Fishing: rod out, fishing.", LogLevel.INFO)
                return True
            if not cls.START_PANEL.Wait(cls.CHECK_ONCE_MS, cls.VARIATION, False):
                Logger.Log("FishingSpot: Prepare to Fish closed but the fishing HUD did not show.", LogLevel.ERROR)
                return False
        return False

    @classmethod
    def _JumpForPrompt(cls):
        for _ in range(cls.JUMP_ATTEMPTS):
            SendKey(Key.Jump)
            if cls.PROMPT.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
                return True
        return False
