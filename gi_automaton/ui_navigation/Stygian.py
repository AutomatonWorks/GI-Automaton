from automaton_commons.LibCommon import ClickUntil, ClickWhile, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import Send
from automaton_commons.screen.navigation.ScreenNav import (
    LOAD_TIMEOUT_MS,
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    WaitSettled,
)
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep
from yorha.vision.PixelGroup import AllOf, AnyOf

# How long a click on the challenge screen gets to show its effect before it is repeated
CLICK_RETRY_MS = 1500
WALK_TIMEOUT_MS = 8000
PROMPT_VARIATION = 10


# Stygian Onslaught, from its flower in the world up to the team screen a battle starts from
class Stygian:

    # Left edge of the Normal / Perilous Challenge button
    MODE_BUTTON = PixelDef("0xDFD9CD", Position.R, AspectRatio.U, "Stygian.MODE_BUTTON", {
        Resolution.FHD: [1128, 173, Offset.NONE],
        Resolution.QHD: [1530, 230, Offset.NONE],
    })
    MODE_SWITCH = PixelDef("", Position.R, AspectRatio.U, "Stygian.MODE_SWITCH", {
        Resolution.FHD: [1300, 189, Offset.NONE],
        Resolution.QHD: [1760, 252, Offset.NONE],
    })
    # The difficulty bar is cream in Normal Challenge and purple in Perilous Challenge
    NORMAL_BAR = PixelDef("0xDFD9CD", Position.R, AspectRatio.U, "Stygian.NORMAL_BAR", {
        Resolution.FHD: [2118, 176, Offset.NONE],
        Resolution.QHD: [2850, 235, Offset.NONE],
    })
    DIFFICULTY_ARROW = PixelDef("", Position.R, AspectRatio.U, "Stygian.DIFFICULTY_ARROW", {
        Resolution.FHD: [2231, 189, Offset.NONE],
        Resolution.QHD: [3001, 252, Offset.NONE],
    })
    LIST_FIRST = PixelDef("0x404959", Position.R, AspectRatio.U, "Stygian.LIST_FIRST", {
        Resolution.FHD: [2005, 259, Offset.NONE],
        Resolution.QHD: [2700, 345, Offset.NONE],
    })
    LIST_FOURTH = PixelDef("0x404959", Position.R, AspectRatio.U, "Stygian.LIST_FOURTH", {
        Resolution.FHD: [2005, 475, Offset.NONE],
        Resolution.QHD: [2700, 633, Offset.NONE],
    })
    # The picked entry is lighter, so one of the two always has this colour
    DIFFICULTY_LIST = AnyOf(LIST_FIRST, LIST_FOURTH)
    HARD = PixelDef("", Position.R, AspectRatio.U, "Stygian.HARD", {
        Resolution.FHD: [2005, 403, Offset.NONE],
        Resolution.QHD: [2700, 537, Offset.NONE],
    })

    HP_BAR = PixelDef("0x96D722", Position.C, AspectRatio.U, "Stygian.HP_BAR", {
        Resolution.FHD: [1145, 1010, Offset.NONE],
        Resolution.QHD: [1540, 1347, Offset.NONE],
    })
    # Rim of the leave button, where Teyvat's HUD has Paimon
    LEAVE_ICON = PixelDef("0xEFE7D7", Position.L, AspectRatio.U, "Stygian.LEAVE_ICON", {
        Resolution.FHD: [104, 42, 105, 45, Offset.NONE],
        Resolution.QHD: [139, 57, 140, 59, Offset.NONE],
    })
    IN_ARENA = AllOf(HP_BAR, LEAVE_ICON)
    # Exit button of the box Esc opens in the arena
    EXIT = PixelDef("0x4A5366", Position.C, AspectRatio.U, "Stygian.EXIT", {
        Resolution.FHD: [1400, 767, Offset.NONE],
        Resolution.QHD: [1880, 1022, Offset.NONE],
    })

    TITLE_ICON = PixelDef("0xD3BC8E", Position.L, AspectRatio.U, "Stygian.TITLE_ICON", {
        Resolution.FHD: [148, 30, Offset.NONE],
        Resolution.QHD: [198, 40, Offset.NONE],
    })
    PRESET_TEAMS = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "Stygian.PRESET_TEAMS", {
        Resolution.FHD: [1886, 1001, Offset.NONE],
        Resolution.QHD: [2542, 1335, Offset.NONE],
    })
    # The challenge screen has both too (its Match button), but it cannot open from the arena
    PREPARATION = AllOf(TITLE_ICON, PRESET_TEAMS)

    # From in front of the flower: Hard in Normal Challenge, into the arena and up to the team screen. True once it is up.
    @classmethod
    def OpenBattlePreparation(cls) -> bool:
        Logger.Log("+=+=+ OpenBattlePreparation +=+=+", LogLevel.DEBUG)
        return cls._OpenChallenge() and cls._PickHard() and cls._EnterArena() and cls._OpenTeams()

    # The game keeps the battles done so far
    @classmethod
    def LeaveArena(cls) -> bool:
        Logger.Log("+=+=+ LeaveArena +=+=+", LogLevel.DEBUG)
        if not SendKeyUntil("esc", cls.EXIT, UI_TIMEOUT_MS, 2):
            return False
        try:
            ClickWhile(cls.EXIT, cls.EXIT, timeout=UI_TIMEOUT_MS, retryMs=CLICK_RETRY_MS)
        except RuntimeError as err:
            Logger.Log(str(err), LogLevel.ERROR)
            return False
        return WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)

    # Before a trip: the map does not open from the arena or its team screen. Does nothing anywhere else.
    @classmethod
    def LeaveForTrip(cls) -> None:
        if not IsInScreen(AnyOf(cls.IN_ARENA, cls.PREPARATION), 100):
            return
        BackToScreen(AnyOf(Game.UI.IN_GAME, cls.IN_ARENA), 10, 500, 300)
        if IsInScreen(cls.IN_ARENA, 100):
            cls.LeaveArena()

    @classmethod
    def _OpenChallenge(cls) -> bool:
        return Game.OpenFrom(Game.UI.IN_GAME, Key.Interact) and WaitSettled(cls.MODE_BUTTON, LOAD_TIMEOUT_MS)

    @classmethod
    def _PickHard(cls) -> bool:
        if not IsInScreen(cls.NORMAL_BAR, 500):
            Logger.Log("Perilous Challenge is on -> switching to Normal Challenge.", LogLevel.DEBUG)
            if not ClickUntil(cls.MODE_SWITCH, cls.NORMAL_BAR, CLICK_RETRY_MS, timeout=UI_TIMEOUT_MS, raiseOnTimeout=False):
                return False
        if not ClickUntil(cls.DIFFICULTY_ARROW, cls.DIFFICULTY_LIST, CLICK_RETRY_MS, timeout=UI_TIMEOUT_MS,
                          raiseOnTimeout=False):
            return False
        return ClickWhile(cls.HARD, cls.DIFFICULTY_LIST, timeout=UI_TIMEOUT_MS, retryMs=CLICK_RETRY_MS)

    @classmethod
    def _EnterArena(cls) -> bool:
        if not (Game.OpenFrom(cls.MODE_BUTTON, Key.Interact) and WaitSettled(cls.IN_ARENA, LOAD_TIMEOUT_MS)):
            return False
        Sleep(Game.ARRIVAL_MS)
        return True

    @classmethod
    def _OpenTeams(cls) -> bool:
        Send("{" + Key.MoveForward + " down}")
        try:
            atPrompt = IsInScreen(Game.UI.INTERACT_PROMPT, WALK_TIMEOUT_MS, PROMPT_VARIATION)
        finally:
            Send("{" + Key.MoveForward + " up}")
        return atPrompt and Game.OpenFrom(cls.IN_ARENA, Key.Interact) and WaitSettled(cls.PREPARATION, UI_TIMEOUT_MS)
