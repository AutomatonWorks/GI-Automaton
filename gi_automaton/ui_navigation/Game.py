import re

from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.GameCore import GameCore
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton.Constants import Ini
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep
from yorha.vision.PixelGroup import AllOf, AnyOf

# ================================================
# Functions that happen while you are "In Game"
# or want to return to it.
#
# "In Game" means where you can move the character.
# ================================================


class Game(GameCore):
    REPORT = GlobalReport

    class UI:
        # Cream arrow between the F key box and the selected interact prompt. It sits higher or lower with the
        # number of prompts listed (one: y 710, two: 661) and slides x 2097..2112 about once a second, so this is
        # a column down the list as wide as its swing (internal-tools/GI_PromptDumper.py recordings).
        INTERACT_PROMPT = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "UI.INTERACT_PROMPT", {
            Resolution.FHD: [1562, 420, 1575, 660, Offset.NONE],
            Resolution.QHD: [2096, 560, 2113, 880, Offset.NONE],
        })
        PAIMON_ICON = PixelDef("0xFAEEE0", Position.L, AspectRatio.U, "UI.PAIMON_ICON", {
            Resolution.FHD: [117, 61, Offset.NONE],
            Resolution.QHD: [155, 84, Offset.NONE],
        })
        # Yellow mouse icon of the "Switch to aiming mode" prompt, only there in third person shooter mode
        AIMING_PROMPT = PixelDef("0xFFE92C", Position.R, AspectRatio.U, "UI.AIMING_PROMPT", {
            Resolution.FHD: [2446, 631, Offset.NONE],
            Resolution.QHD: [3289, 842, Offset.NONE],
        })
        CHARACTER_ICON = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "UI.CHARACTER_ICON", {
            Resolution.FHD: [2415, 35, Offset.NONE],
            Resolution.QHD: [3250, 45, Offset.NONE],
        })
        PAIMON_ICON_EX = PixelDef("0xE6455F", Position.L, AspectRatio.U, "UI.PAIMON_ICON_EX", {
            Resolution.FHD: [163, 28, Offset.NONE],
            Resolution.QHD: [217, 38, Offset.NONE],
        })
        BP_EX_1 = PixelDef("0xE6455F", Position.R, AspectRatio.U, "UI.BP_EX_1", {
            Resolution.FHD: [2202, 28, Offset.NONE],
            Resolution.QHD: [2962, 38, Offset.NONE],
        })
        BP_EX_2 = PixelDef("0xE6455F", Position.R, AspectRatio.U, "UI.BP_EX_2", {
            Resolution.FHD: [2121, 28, Offset.NONE],
            Resolution.QHD: [2855, 38, Offset.NONE],
        })
        TEAPOT_ICON = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "UI.TEAPOT_ICON", {
            Resolution.FHD: [1985, 41, Offset.NONE],
            Resolution.QHD: [2580, 53, Offset.NONE],
        })
        # AHK name 1P_ICON is not a valid Python identifier
        P1_ICON = PixelDef("0x006699", Position.L, AspectRatio.U, "UI.1P_ICON", {
            Resolution.FHD: [430, 44, Offset.NONE],
            Resolution.QHD: [573, 59, Offset.NONE],
        })

        FORGE_TITLE = PixelDef("0xD3BC8E", Position.L, AspectRatio.U, "UI.FORGE_TITLE", {
            Resolution.FHD: [145, 55, Offset.NONE],
            Resolution.QHD: [188, 72, Offset.NONE],
        })

        DIALOGUE_AUTO_ICON = PixelDef("0x3B4253", Position.L, AspectRatio.U, "UI.DIALOGUE_AUTO_ICON", {
            Resolution.FHD: [214, 48, Offset.NONE],
            Resolution.QHD: [285, 64, Offset.NONE],
        })
        DIALOGUE_LOG_ICON = PixelDef("0x3F4657", Position.L, AspectRatio.U, "UI.DIALOGUE_LOG_ICON", {
            Resolution.FHD: [359, 49, Offset.NONE],
            Resolution.QHD: [478, 65, Offset.NONE],
        })
        DIALOGUE_EYE_ICON = PixelDef("0x3F4657", Position.L, AspectRatio.U, "UI.DIALOGUE_EYE_ICON", {
            Resolution.FHD: [425, 46, Offset.NONE],
            Resolution.QHD: [566, 61, Offset.NONE],
        })
        DIALOGUE_SPEAKER_ICON = PixelDef("0x3F4657", Position.L, AspectRatio.U, "UI.DIALOGUE_SPEAKER_ICON", {
            Resolution.FHD: [501, 46, Offset.NONE],
            Resolution.QHD: [668, 61, Offset.NONE],
        })

        DIALOGUE_CONTINUE_MARK = PixelDef("0xFFCC32", Position.C, AspectRatio.U, "UI.DIALOGUE_CONTINUE_MARK", {
            Resolution.FHD: [1174, 953, 1406, 1032, Offset.NONE],
            Resolution.QHD: [1565, 1270, 1875, 1376, Offset.NONE],
        })

        IN_GAME = AllOf(PAIMON_ICON, CHARACTER_ICON)
        IN_DIALOGUE = AnyOf(DIALOGUE_AUTO_ICON, DIALOGUE_LOG_ICON, DIALOGUE_EYE_ICON, DIALOGUE_SPEAKER_ICON,
                            DIALOGUE_CONTINUE_MARK)
        IN_TEAPOT = AllOf(TEAPOT_ICON, P1_ICON)

    class PaimonMenu:
        RETURN_ICON = PixelDef("0xECE5D8", Position.L, AspectRatio.U, "PaimonMenu.RETURN_ICON", {
            Resolution.FHD: [112, 56, Offset.NONE],
            Resolution.QHD: [150, 75, Offset.NONE],
        })
        RETURN_TO_TEYVAT = PixelDef("", Position.R, AspectRatio.U, "PaimonMenu.RETURN_TO_TEYVAT", {
            Resolution.FHD: [2296, 1020, Offset.NONE],
            Resolution.QHD: [3086, 1353, Offset.NONE],
        })

    @staticmethod
    def ReadNumber(areaDef, pattern):
        area = areaDef.Get()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        result = LibOCR.Scan(topLeft[0], topLeft[1], bottomRight[0] - topLeft[0], bottomRight[1] - topLeft[1], pattern)
        if result:
            digits = re.search(r"\d+", result.text)
            if digits:
                return int(digits.group(0))
        return -1

    @staticmethod
    def BattlePassEXChecker():
        Logger.Log("+=+=+ Checking BattlePassEXChecker +=+=+", LogLevel.DEBUG)

        if IsInScreen(Game.UI.IN_TEAPOT, 50):
            bpEXPos = Game.UI.BP_EX_1
        else:
            bpEXPos = Game.UI.BP_EX_2

        if bpEXPos.Wait(101, 0, LoggerModule.LOG_WAIT):
            Logger.Log("BP is active and has an EX mark", LogLevel.DEBUG)
            return True
        Logger.Log("BP is active but couldn't find the pixel or there's no EX/NEW! mark", LogLevel.DEBUG)
        return False

    @staticmethod
    def _LeaveMiliastra() -> None:
        # Miliastra imports Game, so it is imported here
        from gi_automaton.miliastra.Miliastra import Miliastra

        if IsInScreen(Miliastra.PAIMON_ICON, 1000):
            Miliastra.LeaveMiliastra()
            Sleep(2000)

    @classmethod
    def PrepareNextStep(cls) -> None:
        cls._LeaveMiliastra()

    @classmethod
    def OpenEndScreen(cls) -> str:
        # Miliastra imports Game, so it is imported here
        from gi_automaton.miliastra.Miliastra import Miliastra

        confIniFile = FileHelper.GetConfFileLocation()
        endScreen = IniValidator.ValidateNumberOption(
            SettingsCache.Read(confIniFile, Ini.Config.Section.GAME, "end_screen", 0), 100)

        if endScreen < 100:
            cls._LeaveMiliastra()

        # MILIASTRA
        match endScreen:
            case 100:
                # Advantages: None - Just the default
                if (not IsInScreen(Miliastra.PAIMON_ICON, 1000)) and IsInScreen(Game.UI.IN_GAME, 1000):
                    Miliastra.EnterMiliastra()
                return "InGame Miliastra"
            # TEYVAT
            case 1:
                # Advantages: Direct TP Access, Battery in view, Low CPU usage
                SendKey(Key.Map)
                return "Map"
            case 2:
                # Advantages: Event Information, Low CPU usage
                SendKey(Key.Events)
                return "Events"
            case _:
                # Advantages: None - Just the default
                return "InGame"
