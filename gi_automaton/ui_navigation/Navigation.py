from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset


class Back:
    # Top right X button
    NORMAL = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "Back.NORMAL", {
        Resolution.FHD: [2411, 31, Offset.NONE],
        Resolution.QHD: [3240, 40, Offset.NONE],
    })
    MILIASTRA = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "Back.MILIASTRA", {
        Resolution.FHD: [2411, 31, Offset.NONE],
        Resolution.QHD: [3240, 40, Offset.NONE],
    })

    # Specific functions only for the most used BACK's
    @classmethod
    def WaitForBackNormalButton(cls, delay=20000):
        return cls.NORMAL.Wait(delay, 0, LoggerModule.LOG_WAIT)

    @staticmethod
    def Once():
        Logger.Log("Pressing back button once", LogLevel.VERYVERBOSE)
        SendKey("esc")


# AHK names 1_OPTIONS and 2_OPTIONS are not valid Python identifiers
class Confirm:
    # Example: Rewards from forging
    OPTIONS_1 = PixelDef("0x313131", Position.C, AspectRatio.U, "Confirm.1_OPTIONS", {
        Resolution.FHD: [1143, 904, Offset.NONE],
        Resolution.QHD: [1537, 1205, Offset.NONE],
    })

    # Example: Confirming Kath rewards
    OPTIONS_2 = PixelDef("0x313131", Position.C, AspectRatio.U, "Confirm.2_OPTIONS", {
        Resolution.FHD: [1330, 742, Offset.NONE],
        Resolution.QHD: [1787, 1010, Offset.NONE],
    })

    # BOTTOM OF THE SCREEN
    # - bottom right
    BOTTOM_RIGHT = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "Confirm.BOTTOM_RIGHT", {
        Resolution.FHD: [2300, 1000, Offset.NONE],
        Resolution.QHD: [3000, 1350, Offset.NONE],
    })


class Cancel:
    MW_2_OPTIONS = PixelDef("0xFAFBFC", Position.C, AspectRatio.U, "Cancel.MW_2_OPTIONS", {
        Resolution.FHD: [1000, 880, Offset.NONE],
        Resolution.QHD: [1300, 1144, Offset.NONE],
    })
