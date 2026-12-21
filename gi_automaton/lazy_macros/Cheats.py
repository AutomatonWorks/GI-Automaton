from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep


class Cheats:
    RED_CHAIN = PixelDef("", Position.C, AspectRatio.U, "Cheats.RED_CHAIN", {
        Resolution.FHD: [1860, 525, 1900, 560, Offset.NONE, "0xEB5546"],
        Resolution.QHD: [2500, 700, 2550, 750, Offset.NONE, "0xE45043"],
    })
    SPACE = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Cheats.SPACE", {
        Resolution.FHD: [1860, 580, 1900, 600, Offset.NONE],
        Resolution.QHD: [2500, 775, 2550, 800, Offset.NONE],
    })

    # Check is a character frozen
    @classmethod
    def _IsFrozen(cls):
        return cls.RED_CHAIN.Wait(1, 10, False) and cls.SPACE.Wait(1, 0, False)

    # Detect if frozen and spam space bar to unfreeze
    @classmethod
    def Unfreeze(cls):
        while cls._IsFrozen():
            SendKey(Key.Jump)
            Sleep(68)
