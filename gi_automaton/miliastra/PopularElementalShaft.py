from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep


class PopularElementalShaft:
    ID = 7700864000

    QUIT_BUTTON = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "PopularElementalShaft.QUIT_BUTTON", {
        Resolution.FHD: [2372, 903, Offset.NONE],
        Resolution.QHD: [3190, 1205, Offset.NONE],
    })
    INSTRUCTIONS = PixelDef("0x3E4556", Position.C, AspectRatio.U, "PopularElementalShaft.INSTRUCTIONS", {
        Resolution.FHD: [1280, 230, Offset.NONE],
        Resolution.QHD: [1720, 375, Offset.NONE],
    })

    @classmethod
    def DoActions(cls):
        Logger.Log("Doing actions for Popular Stage: Elemental Shaft.", LogLevel.INFO)
        if cls.QUIT_BUTTON.Wait(60000, 0, LoggerModule.LOG_WAIT):
            if cls.INSTRUCTIONS.Wait(500, 0, LoggerModule.LOG_WAIT):
                Logger.Log("Skipping instructions", LogLevel.INFO)
                Sleep(500)
                SendKey("esc")
            if IsInScreen(Miliastra.InGame.QUIT_GAME, 60000):
                Sleep(200)
                SendKey(Key.MWPartySlot1)
