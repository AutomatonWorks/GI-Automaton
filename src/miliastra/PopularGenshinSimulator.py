from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils import Logger as LoggerModule
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.Key import Key
from yorha import Sleep


class PopularGenshinSimulator:
    ID = 16290317737

    GREEN_WHEEL = PixelDef("0x90C821", Position.R, AspectRatio.U, "PopularGenshinSimulator.GREEN_WHEEL", {
        Resolution.FHD: [2325, 675, Offset.NONE],
        Resolution.QHD: [3100, 900, Offset.NONE],
    })

    @classmethod
    def DoActions(cls):
        Logger.Log("Doing actions for Popular Stage: Genshin Simulator.", LogLevel.INFO)
        while not cls.GREEN_WHEEL.Wait(500, 20, LoggerModule.LOG_WAIT):
            Sleep(500)
            SendKey(Key.MWInteract)
        WorldMovement.WalkUntilDialogue("s", 10000, 500, 100)
        SendKey(Key.MWInteract)
