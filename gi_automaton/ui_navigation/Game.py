import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import (
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    ScreenNavError,
    WaitGone,
)
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.GameCore import GameCore
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.screen.Offset import Offset
from gi_automaton.utils.calendar.StygianOutbreak import StygianOutbreak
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

    # Values of the account's end_location
    LOCATION_STYGIAN = 1
    LOCATION_TRAIN = 2
    LOCATION_MILIASTRA = 3
    # Right after a teleport the game drops keys
    ARRIVAL_MS = 1500
    ARRIVAL_RETRY_MS = 1000
    ARRIVAL_TRIES = 10
    # Loading in or out of Miliastra shows the HUD, hides it for a few seconds and shows it again
    HUD_BACK_MS = 10000
    # Value of the account's end_screen that exists only at Stygian
    SCREEN_BATTLE_PREPARATION = 3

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

    @staticmethod
    def EndLocationChoice() -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read("end_location", 0), 3)

    # Goes to the account's place on the map. A place it cannot reach is a failed item, the end screen still opens.
    # False then.
    @classmethod
    def EndLocation(cls, location: int) -> bool:
        # Both import Game, so they are imported here
        from gi_automaton.miliastra.Miliastra import Miliastra
        from gi_automaton.teleport.Teleportation import Teleportation

        trips = {
            cls.LOCATION_STYGIAN: ("stygian", Teleportation.ToStygianOnslaught),
            cls.LOCATION_TRAIN: ("train", lambda: Teleportation.ToTrain(mustFace=False)),
        }
        # The map teleports straight out of Miliastra, so only a run that stays has to leave it
        if location not in trips:
            cls._LeaveMiliastra()
            return True
        place, teleport = trips[location]
        try:
            reached = teleport()
        except RuntimeError as err:
            Logger.Log(str(err), LogLevel.ERROR)
            reached = False
        if reached:
            Sleep(cls.ARRIVAL_MS)
            return True
        cls._ReportUnreached(place)
        try:
            BackToScreen(AnyOf(Game.UI.IN_GAME, Miliastra.PAIMON_ICON), 10, 500, 300)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)
        cls._LeaveMiliastra()
        return False

    @staticmethod
    def _ReportUnreached(place: str) -> None:
        GlobalReport.AddItem("failed", Locale.Get("navigation.couldnt_reach").format(
            place=Locale.Get("navigation.label." + place)))

    @classmethod
    def _OpenPopularWonderlands(cls) -> str:
        # Miliastra imports Game, so it is imported here
        from gi_automaton.miliastra.Miliastra import Miliastra

        if (not IsInScreen(Miliastra.PAIMON_ICON, 1000)) and IsInScreen(Game.UI.IN_GAME, 1000):
            Miliastra.EnterMiliastra()
            Sleep(cls.ARRIVAL_MS)
        if not IsInScreen(Miliastra.PAIMON_ICON, cls.HUD_BACK_MS):
            cls._ReportUnreached("miliastra")
            return "InGame"
        if cls.OpenFrom(Miliastra.PAIMON_ICON, Key.MWPopular) and IsInScreen(Miliastra.PopularMW.STAR, UI_TIMEOUT_MS):
            return "Miliastra Popular Wonderlands"
        return "InGame Miliastra"

    @classmethod
    def _OpenBattlePreparation(cls) -> str:
        # Stygian imports Game, so it is imported here
        from gi_automaton.ui_navigation.Stygian import Stygian

        try:
            opened = Stygian.OpenBattlePreparation()
        except RuntimeError as err:
            Logger.Log(str(err), LogLevel.ERROR)
            opened = False
        if opened:
            return "Stygian Battle Preparation"
        cls._ReportUnreached("battle_preparation")
        return "Stygian"

    # Pressed again only while the world is still up: a second press would close the screen it opened.
    @classmethod
    def OpenFrom(cls, world, key: str) -> bool:
        IsInScreen(world, cls.HUD_BACK_MS)
        for attempt in range(1, cls.ARRIVAL_TRIES + 1):
            Logger.Log(f"End screen: pressing {key}, try {attempt}", LogLevel.DEBUG)
            SendKey(key)
            if WaitGone(world, cls.ARRIVAL_RETRY_MS) and (not IsInScreen(world, cls.ARRIVAL_RETRY_MS)):
                return True
        Logger.Log("End screen: the world is still up, it did not open", LogLevel.ERROR)
        return False

    # The account's end screen: 0 bag, 1 events, 2 map, 3 Stygian Battle Preparation
    @staticmethod
    def EndScreenChoice() -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read("end_screen", 1), 3)

    @staticmethod
    def EndsInStygian() -> bool:
        return (str(AccountSettings.Read("end_in_stygian", 0)).strip() == "1") and StygianOutbreak.IsRunning()

    @classmethod
    def OpenEndScreen(cls) -> str:
        return cls.EndLikeARun(cls.EndLocationChoice(), cls.EndScreenChoice())

    # The active account's Outbreak switch goes before the place and screen given
    @classmethod
    def EndLikeARun(cls, location: int, endScreen: int) -> str:
        if cls.EndsInStygian():
            Logger.Log("The Disturbance Outbreak runs -> ending in Stygian.", LogLevel.DEBUG)
            if str(AccountSettings.Read("condense_before_stygian", 0)).strip() == "1":
                # CraftingBench imports Game, so it is imported here
                from gi_automaton.dailies.CraftingBench import CraftingBench

                CraftingBench.CondenseBeforeEnd()
            if location == cls.LOCATION_STYGIAN:
                endScreen = cls.SCREEN_BATTLE_PREPARATION
            elif cls.EndLocation(cls.LOCATION_STYGIAN):
                return cls._OpenBattlePreparation()
        return cls.EndAt(location, endScreen)

    @classmethod
    def EndAt(cls, location: int, endScreen: int) -> str:
        # Teyvat's screens do not open there, so Miliastra has an end screen of its own
        if location == cls.LOCATION_MILIASTRA:
            return cls._OpenPopularWonderlands()

        reached = cls.EndLocation(location)
        if endScreen == cls.SCREEN_BATTLE_PREPARATION:
            if reached and (location == cls.LOCATION_STYGIAN):
                return cls._OpenBattlePreparation()
            endScreen = 1

        if endScreen == 1:
            # Advantages: Event Information, Low CPU usage
            cls.OpenFrom(Game.UI.IN_GAME, Key.Events)
            return "Event Screen"
        if endScreen == 2:
            # Advantages: Direct TP Access, Battery in view, Low CPU usage
            cls.OpenFrom(Game.UI.IN_GAME, Key.Map)
            return "Map"
        # Advantages: Materials in view
        cls.OpenFrom(Game.UI.IN_GAME, Key.Bag)
        return "Bag"
