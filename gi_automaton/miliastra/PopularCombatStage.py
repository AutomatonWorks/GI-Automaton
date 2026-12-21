from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.screen.Offset import Offset
from yorha import Sleep


class PopularCombatStage:
    ID = 7699437229

    COLLAPSE = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "PopularCombatStage.COLLAPSE", {
        Resolution.FHD: [2350, 56, Offset.NONE],
        Resolution.QHD: [3055, 73, Offset.NONE],
    })
    CONF_QUIT = PixelDef("", Position.R, AspectRatio.U, "PopularCombatStage.CONF_QUIT", {
        Resolution.FHD: [1300, 600, Offset.NONE],
        Resolution.QHD: [1690, 780, Offset.NONE],
    })

    @classmethod
    def DoActions(cls):
        Logger.Log("Doing actions for Popular Combat Stage.", LogLevel.INFO)
        cls.COLLAPSE.Wait(60000, 0, LoggerModule.LOG_WAIT)
        SendKey("esc")
        if IsInScreen(Miliastra.InGame.QUIT_GAME, 60000):
            Sleep(500)
            SendKey("esc")
            Click(cls.CONF_QUIT, 500)
