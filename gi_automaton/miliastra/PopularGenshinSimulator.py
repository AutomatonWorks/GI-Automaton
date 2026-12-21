from automaton_commons.LibCommon import SendKey, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.hotkeys.Key import Key

# The interact key is pressed once a second, for up to a minute, until the wheel shows
INTERACT_RETRY_MS = 1000
INTERACT_ATTEMPTS = 60


class PopularGenshinSimulator:
    ID = 16290317737

    GREEN_WHEEL = PixelDef("0x90C821", Position.R, AspectRatio.U, "PopularGenshinSimulator.GREEN_WHEEL", {
        Resolution.FHD: [2325, 675, Offset.NONE],
        Resolution.QHD: [3100, 900, Offset.NONE],
    })

    @classmethod
    def DoActions(cls):
        Logger.Log("Doing actions for Popular Stage: Genshin Simulator.", LogLevel.INFO)
        wheelShown = cls.GREEN_WHEEL.Wait(500, 20, LoggerModule.LOG_WAIT)
        if not (wheelShown or SendKeyUntil(Key.MWInteract, cls.GREEN_WHEEL, INTERACT_RETRY_MS, INTERACT_ATTEMPTS, 20)):
            Logger.Log("Green wheel NOT found, leaving the Genshin Simulator actions", LogLevel.WARN)
            return
        WorldMovement.WalkUntilDialogue("s", 10000, 500, 100)
        SendKey(Key.MWInteract)
