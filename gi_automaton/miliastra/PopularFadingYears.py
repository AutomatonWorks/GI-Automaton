from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.hotkeys.Key import Key


class PopularFadingYears:
    ID = 7701518234

    EXIT_GAME = PixelDef("0xFF3232", Position.L, AspectRatio.U, "PopularFadingYears.EXIT_GAME", {
        Resolution.FHD: [255, 900, Offset.NONE],
        Resolution.QHD: [340, 1200, Offset.NONE],
    })

    @classmethod
    def DoActions(cls):
        Logger.Log("Doing actions for Popular Stage: The Fading of Years.", LogLevel.INFO)
        if cls.EXIT_GAME.Wait(60000, 20, LoggerModule.LOG_WAIT):
            SendKey(Key.MWPartySlot4)
