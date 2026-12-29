import re
import traceback

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, ClickWhile, GridCell, SendKey, SendKeyUntil
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import SendText
from automaton_commons.screen.navigation.ScreenNav import (
    LOAD_TIMEOUT_MS,
    SETTLE_MS,
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    OpenByKey,
    ScreenNavError,
    WaitGone,
    WaitSettled,
)
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import Nation
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.ui_navigation.Navigation import Confirm
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep, TickCount
from yorha.vision.PixelGroup import AllOf, AnyOf

# How long a button gets to clear after a click before it is clicked again, and the cap on the whole retry
BUTTON_CLEAR_MS = 3000
BUTTON_RETRY_CAP_MS = 10000
# Level up screens dismissed in one wait: one that never closes must not hold it forever
MAX_LEVEL_UPS = 10
# The room panel gets this long to draw before it is clicked; it has no anchor to wait for
ROOM_PANEL_SETTLE_MS = 800
# The collection page: how long each click waits for it, and how long it has to load
COLLECTION_RETRY_MS = 2000
COLLECTION_OPEN_MS = 20000
# How long the EXP ring of the level screen gets to finish drawing
EXP_RING_MS = 1000


class Miliastra:

    PAIMON_ICON = PixelDef("0xF9F59C", Position.L, AspectRatio.U, "MWCommon.PAIMON_ICON", {
        Resolution.FHD: [130, 87, Offset.NONE],
        Resolution.QHD: [173, 117, Offset.NONE],
    })
    # Areas: on 16:9 these red marks sit 10 px further left than on 21:9
    BP_ICON = PixelDef("0xE6455F", Position.R, AspectRatio.U, "Miliastra.BP_ICON", {
        Resolution.FHD: [2015, 17, 2043, 35, Offset.NONE],
        Resolution.QHD: [2714, 23, 2751, 47, Offset.NONE],
    })
    PS_ICON = PixelDef("0xE6455F", Position.R, AspectRatio.U, "Miliastra.PS_ICON", {
        Resolution.FHD: [2260, 17, 2287, 35, Offset.NONE],
        Resolution.QHD: [3040, 23, 3077, 47, Offset.NONE],
    })
    ROOM_DOOR = PixelDef("0x2A3644", Position.R, AspectRatio.U, "Miliastra.ROOM_DOOR", {
        Resolution.FHD: [2415, 315, Offset.NONE],
        Resolution.QHD: [3250, 430, Offset.NONE],
    })
    LOBBY_DOOR = PixelDef("0xFAFBFC", Position.L, AspectRatio.U, "Miliastra.LOBBY_DOOR", {
        Resolution.FHD: [157, 35, Offset.NONE],
        Resolution.QHD: [215, 65, Offset.NONE],
    })

    class PopularMW:
        STAR = PixelDef("0xFAFBFC", Position.L, AspectRatio.U, "PopularMW.STAR", {
            Resolution.FHD: [148, 48, Offset.NONE],
            Resolution.QHD: [190, 60, Offset.NONE],
        })
        SEARCH = PixelDef("0xFAFBFC", Position.L, AspectRatio.U, "PopularMW.SEARCH", {
            Resolution.FHD: [170, 69, Offset.NONE],
            Resolution.QHD: [227, 92, Offset.NONE],
        })
        SEARCH_BTN = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "PopularMW.SEARCH_BTN", {
            Resolution.FHD: [2230, 40, Offset.NONE],
            Resolution.QHD: [3015, 50, Offset.NONE],
        })
        SEARCH_BOX = PixelDef("", Position.C, AspectRatio.U, "PopularMW.SEARCH_BOX", {
            Resolution.FHD: [1500, 150, Offset.NONE],
            Resolution.QHD: [1940, 190, Offset.NONE],
        })
        COLLECTION = PixelDef("0xFBF9F4", Position.L, AspectRatio.U, "PopularMW.COLLECTION", {
            Resolution.FHD: [190, 962, Offset.NONE],
            Resolution.QHD: [240, 1285, Offset.NONE],
        })
        CLAIM_DAILY = PixelDef("", Position.C, AspectRatio.U, "PopularMW.CLAIM_DAILY", {
            Resolution.FHD: [1915, 420, Offset.NONE],
            Resolution.QHD: [2570, 570, Offset.NONE],
        })
        # Green check mark of the daily point, only there once it is claimed
        DAILY_CLAIMED = PixelDef("0x6DC453", Position.C, AspectRatio.U, "PopularMW.DAILY_CLAIMED", {
            Resolution.FHD: [1897, 410, 1938, 452, Offset.NONE],
            Resolution.QHD: [2545, 560, 2595, 612, Offset.NONE],
        })
        CLAIM_OUTFIT = PixelDef("0xE6455F", Position.C, AspectRatio.U, "PopularMW.CLAIM_OUTFIT", {
            Resolution.FHD: [1120, 800, 1950, 830, Offset.NONE],
            Resolution.QHD: [1507, 1067, 2613, 1108, Offset.NONE],
        })
        # The whole tab bar: events add and remove tabs, so the outfit tab has no fixed place
        TAB_ALERT = PixelDef("0xE6455F", Position.C, AspectRatio.U, "PopularMW.TAB_ALERT", {
            Resolution.FHD: [1095, 8, 1545, 60, Offset.NONE],
            Resolution.QHD: [1460, 10, 2060, 80, Offset.NONE],
        })
        # Both ends of the dark pill with the points (8/20), the same on every outfit
        OUTFIT_PILL_LEFT = PixelDef("0x263584", Position.C, AspectRatio.U, "PopularMW.OUTFIT_PILL_LEFT", {
            Resolution.FHD: [771, 908, Offset.NONE],
            Resolution.QHD: [1041, 1210, Offset.NONE],
        })
        OUTFIT_PILL_RIGHT = PixelDef("0x263584", Position.C, AspectRatio.U, "PopularMW.OUTFIT_PILL_RIGHT", {
            Resolution.FHD: [802, 915, Offset.NONE],
            Resolution.QHD: [1083, 1220, Offset.NONE],
        })
        OUTFIT_PAGE = AllOf(OUTFIT_PILL_LEFT, OUTFIT_PILL_RIGHT)
        WEEKLY_ALERT = PixelDef("0xE6455F", Position.L, AspectRatio.U, "PopularMW.WEEKLY_ALERT", {
            Resolution.FHD: [230, 787, Offset.NONE],
            Resolution.QHD: [306, 1049, Offset.NONE],
        })
        WEEKLY_ICON = PixelDef("", Position.L, AspectRatio.U, "PopularMW.WEEKLY_ICON", {
            Resolution.FHD: [192, 815, Offset.NONE],
            Resolution.QHD: [256, 1087, Offset.NONE],
        })
        # Yellow circle of Claim on the "cannot modify the selected Set" hint
        SET_HINT_CLAIM = PixelDef("0xFFCB32", Position.C, AspectRatio.U, "PopularMW.SET_HINT_CLAIM", {
            Resolution.FHD: [1316, 743, 1343, 770, Offset.NONE],
            Resolution.QHD: [1770, 992, 1804, 1026, Offset.NONE],
        })
        BADGE_TO_ICON_DX = -35
        BADGE_TO_ICON_DY = 38

    class Collection:
        MANAGE = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "Collection.MANAGE", {
            Resolution.FHD: [2100, 40, Offset.NONE],
            Resolution.QHD: [2850, 50, Offset.NONE],
        })
        FIRST_STAGE = PixelDef("", Position.C, AspectRatio.U, "Collection.FIRST_STAGE", {
            Resolution.FHD: [750, 300, Offset.NONE],
            Resolution.QHD: [965, 515, Offset.NONE],
        })

        class Reset:
            # Total checkbox of the first row; y 390 was the Total column header, which re-sorts the table
            SAVE_DATA = PixelDef("", Position.C, AspectRatio.U, "Reset.SAVE_DATA", {
                Resolution.FHD: [1930, 367, Offset.NONE],
                Resolution.QHD: [2590, 489, Offset.NONE],
            })
            # Blue fill of that checkbox once ticked
            SAVE_DATA_TICKED = PixelDef("0x4E81FE", Position.C, AspectRatio.U, "Reset.SAVE_DATA_TICKED", {
                Resolution.FHD: [1912, 350, 1948, 384, Offset.NONE],
                Resolution.QHD: [2566, 466, 2614, 512, Offset.NONE],
            })
            DELETE_DATA = PixelDef("", Position.C, AspectRatio.U, "Reset.DELETE_DATA", {
                Resolution.FHD: [2070, 1020, Offset.NONE],
                Resolution.QHD: [2770, 1355, Offset.NONE],
            })
            CONFIRM_DELETE = PixelDef("", Position.C, AspectRatio.U, "Reset.CONFIRM_DELETE", {
                Resolution.FHD: [1400, 755, Offset.NONE],
                Resolution.QHD: [1785, 1000, Offset.NONE],
            })

    class Room:
        CREATE_ROOM = PixelDef("", Position.C, AspectRatio.U, "Room.CREATE_ROOM", {
            Resolution.FHD: [1790, 130, Offset.NONE],
            Resolution.QHD: [2400, 170, Offset.NONE],
        })
        QUIT_ROOM = PixelDef("", Position.R, AspectRatio.U, "Room.QUIT_ROOM", {
            Resolution.FHD: [2410, 56, Offset.NONE],
            Resolution.QHD: [3230, 60, Offset.NONE],
        })
        CONFIRM_QUIT = PixelDef("", Position.C, AspectRatio.U, "Room.CONFIRM_QUIT", {
            Resolution.FHD: [1500, 760, Offset.NONE],
            Resolution.QHD: [1975, 1000, Offset.NONE],
        })
        GROUP_1 = PixelDef("", Position.L, AspectRatio.U, "Room.GROUP_1", {
            Resolution.FHD: [810, 300, Offset.NONE],
            Resolution.QHD: [1210, 410, Offset.NONE],
        })
        START_GAME = PixelDef("0xFFCC33", Position.R, AspectRatio.U, "Room.START_GAME", {
            Resolution.FHD: [1790, 936, Offset.NONE],
            Resolution.QHD: [2400, 1248, Offset.NONE],
        })

    class InGame:
        QUIT_GAME = PixelDef("0xFFFFFF", Position.L, AspectRatio.U, "InGame.QUIT_GAME", {
            Resolution.FHD: [135, 44, Offset.NONE],
            Resolution.QHD: [176, 57, Offset.NONE],
        })
        RETURN_LOBBY = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "InGame.RETURN_LOBBY", {
            Resolution.FHD: [1900, 1000, Offset.NONE],
            Resolution.QHD: [2600, 1380, Offset.NONE],
        })
        RETURN_ROOM = PixelDef("0xFAFBFC", Position.R, AspectRatio.U, "InGame.RETURN_ROOM", {
            Resolution.FHD: [2300, 1000, Offset.NONE],
            Resolution.QHD: [3100, 1380, Offset.NONE],
        })

    class LevelUp:
        RING_LEFT = PixelDef("0x1F1E30", Position.C, AspectRatio.U, "LevelUp.RING_LEFT", {
            Resolution.FHD: [1146, 396, Offset.NONE],
            Resolution.QHD: [1541, 528, Offset.NONE],
        })
        RING_RIGHT = PixelDef("0x1F1E30", Position.C, AspectRatio.U, "LevelUp.RING_RIGHT", {
            Resolution.FHD: [1376, 380, Offset.NONE],
            Resolution.QHD: [1848, 507, Offset.NONE],
        })
        BLANK_AREA = PixelDef("", Position.L, AspectRatio.U, "LevelUp.BLANK_AREA", {
            Resolution.FHD: [100, 540, Offset.NONE],
            Resolution.QHD: [133, 720, Offset.NONE],
        })

    class BP:
        MISSION = PixelDef("0xE6455F", Position.C, AspectRatio.U, "BP.MISSION", {
            Resolution.FHD: [1356, 27, Offset.NONE],
            Resolution.QHD: [1815, 24, Offset.NONE],
        })
        CLAIM = PixelDef("", Position.R, AspectRatio.U, "BP.CLAIM", {
            Resolution.FHD: [2300, 1034, Offset.NONE],
            Resolution.QHD: [3129, 1359, Offset.NONE],
        })
        REWARDS = PixelDef("0xE6455F", Position.C, AspectRatio.U, "BP.REWARDS", {
            Resolution.FHD: [1260, 27, Offset.NONE],
            Resolution.QHD: [1690, 24, Offset.NONE],
        })

    class WonderlandLevel:
        STAR = PixelDef("0x2E2E3D", Position.C, AspectRatio.U, "WonderlandLevel.STAR", {
            Resolution.FHD: [1280, 47, Offset.NONE],
            Resolution.QHD: [1715, 60, Offset.NONE],
        })
        WEEKLY_LIMIT = PixelDef("0xFAFBFC", Position.C, AspectRatio.U, "WonderlandLevel.WEEKLY_LIMIT", {
            Resolution.FHD: [1220, 727, Offset.NONE],
            Resolution.QHD: [1640, 969, Offset.NONE],
        })
        INTERFACE_PREVIEW = PixelDef("0xFAFBFC", Position.C, AspectRatio.U, "WonderlandLevel.INTERFACE_PREVIEW", {
            Resolution.FHD: [1293, 668, Offset.ONE.Neg()],
            Resolution.QHD: [1736, 890, Offset.ONE.Neg()],
        })
        # At 96% of the EXP ring, dark until the EXP gets there
        RING_END_EMPTY = PixelDef("0x0D0C10", Position.C, AspectRatio.U, "WonderlandLevel.RING_END_EMPTY", {
            Resolution.FHD: [1240, 235, Offset.NONE],
            Resolution.QHD: [1667, 314, Offset.NONE],
        })
        EXP_AREA = PixelDef("", Position.C, AspectRatio.U, "WonderlandLevel.EXP_AREA", {
            Resolution.FHD: [1186, 602, 1374, 638, Offset.NONE],
            Resolution.QHD: [1595, 803, 1845, 850, Offset.NONE],
        })

    # Whether the last look at the level screen found the account at the level cap
    levelCapped = False

    # =======================================
    # Enter and leave MW
    # =======================================
    @classmethod
    def EnterMiliastra(cls):
        Logger.Log("+=+=+ EnterMiliastra +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_entering"))

        try:
            # TP to public lobby
            if IsInScreen(AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT), 500):
                OpenByKey(Key.Map, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
            if IsInScreen(MapNavigation.MAP_ICON, 1000):
                MapNavigation.OpenMapMenu()
                MapNavigation.ClickOnMapMenuOption(Nation.MW_LOBBY)

                ClickWhile(Confirm.OPTIONS_2, Confirm.OPTIONS_2, 2000, 0, 5000, 200)
                Logger.Log("== Waiting for MW to load", LogLevel.DEBUG)
                WaitSettled(Miliastra.PAIMON_ICON, LOAD_TIMEOUT_MS)
        except Exception as e:
            Logger.Log(f"Message: {e}\n", LogLevel.ERROR)
            Logger.Log("Error Stack: " + traceback.format_exc() + "\n", LogLevel.ERROR)
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)

    @classmethod
    def LeaveMiliastra(cls):
        Logger.Log("+=+=+ LeaveMiliastra +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_leaving"))

        if IsInScreen(Miliastra.PAIMON_ICON, 20000) and SendKeyUntil("esc", Game.PaimonMenu.RETURN_ICON, UI_TIMEOUT_MS, 2):
            Sleep(SETTLE_MS)
            if ClickUntil(Game.PaimonMenu.RETURN_TO_TEYVAT, Confirm.OPTIONS_2, 1500, 0, UI_TIMEOUT_MS, raiseOnTimeout=False):
                Sleep(SETTLE_MS)
                Click(Confirm.OPTIONS_2)
                WaitGone(Miliastra.PAIMON_ICON, LOAD_TIMEOUT_MS)
                WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)

    # =======================================
    # MW Stage Room functions
    # =======================================
    # Opens Popular, searches the GUID and opens its first result. True when the stage page (START_GAME) is up.
    @classmethod
    def OpenPopularStageByGuid(cls, GUID, paimonWait, firstStageDelay):
        if not IsInScreen(Miliastra.PAIMON_ICON, paimonWait):
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
            return False
        # Right after loading into the lobby the game drops keys
        if not SendKeyUntil(Key.MWPopular, Miliastra.PopularMW.STAR):
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
            return False
        if not ClickUntil(cls.PopularMW.SEARCH_BTN, cls.PopularMW.SEARCH, 1000, 0, UI_TIMEOUT_MS, raiseOnTimeout=False):
            return False
        Click(cls.PopularMW.SEARCH_BOX, 100)
        Sleep(200)
        SendText(str(GUID))
        SendKey("enter")
        # The search results have no anchor to wait for, so the first click keeps its delay
        Sleep(firstStageDelay)
        return ClickUntil(cls.Collection.FIRST_STAGE, cls.Room.START_GAME, 2000, 0, 6000, raiseOnTimeout=False)

    # Clicks a button until it clears. One that never clears is logged, not raised, as the callers carry on.
    @classmethod
    def ClickWhileShown(cls, button, clickDelay=0):
        try:
            return ClickWhile(button, button, 1000, 0, BUTTON_RETRY_CAP_MS, clickDelay, 0, retryMs=BUTTON_CLEAR_MS)
        except RuntimeError as err:
            Logger.Log(str(err), LogLevel.WARN)
            return False

    # True only when START_GAME was pressed and went away.
    @classmethod
    def QuickStartGame(cls, GUID):
        Logger.Log("+=+=+ Quick starting MW stage +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_quick_start"))
        if not cls.OpenPopularStageByGuid(GUID, 1000, 400):
            return False
        return cls.ClickWhileShown(cls.Room.START_GAME, 50)

    @classmethod
    def CreateRoom(cls, GUID):
        Logger.Log("+=+=+ Creating MW Room +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_creating_room"))
        if cls.OpenPopularStageByGuid(GUID, 20000, 1000):
            Click(cls.Room.CREATE_ROOM, 700)
            Click(cls.Room.GROUP_1, 1000)

    @classmethod
    def CreateRoomPreferredStage(cls):
        Logger.Log("+=+=+ Creating MW Room preferred stage +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_creating_room_preferred"))
        if not IsInScreen(Miliastra.PAIMON_ICON, 20000):
            return
        if not SendKeyUntil(Key.MWPopular, Miliastra.PopularMW.STAR):
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
            return
        if ClickUntil(cls.PopularMW.COLLECTION, Miliastra.Collection.MANAGE, COLLECTION_RETRY_MS, 0, COLLECTION_OPEN_MS,
                      raiseOnTimeout=False):
            Click(cls.Collection.FIRST_STAGE, 500)
            Click(cls.Room.CREATE_ROOM, 500)
            Click(cls.Room.GROUP_1, 500)
            SendKey(Key.MWInteract)
        else:
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

    @classmethod
    def OpenRoom(cls, delay=20000):
        Logger.Log("+=+=+ Opening the existing room +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_opening_room"))
        if cls.ROOM_DOOR.Wait(delay, 0, LoggerModule.LOG_WAIT):
            Logger.Log("Room door found, opening it", LogLevel.DEBUG)
            Sleep(1000)
            SendKey(Key.MWRoom)
            return True
        else:
            Logger.Log("Room door NOT found", LogLevel.DEBUG)
            return False

    # True when the interact key was pressed at the lobby door.
    @classmethod
    def StartMWStage(cls, delay=20000):
        Logger.Log("+=+=+ Starting stage +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_starting_stage"))
        if cls.LOBBY_DOOR.Wait(delay, 0, LoggerModule.LOG_WAIT):
            Logger.Log("Lobby door found, pressing F", LogLevel.DEBUG)
            Sleep(300)
            SendKey(Key.MWInteract)
            return True
        Logger.Log("Lobby door NOT found, stage not started", LogLevel.DEBUG)
        return False

    @classmethod
    def QuitRoom(cls):
        Logger.Log("+=+=+ Closing the room +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_closing_room"))
        Sleep(ROOM_PANEL_SETTLE_MS)
        if ClickUntil(cls.Room.QUIT_ROOM, Confirm.OPTIONS_2, 1500, 0, UI_TIMEOUT_MS, raiseOnTimeout=False):
            Click(Confirm.OPTIONS_2, SETTLE_MS)
        IsInScreen(Miliastra.PAIMON_ICON, 2000)

    @classmethod
    def IsLevelUpScreen(cls):
        return (cls.LevelUp.RING_LEFT.Wait(50, 0, LoggerModule.LOG_WAIT)
                and cls.LevelUp.RING_RIGHT.Wait(50, 0, LoggerModule.LOG_WAIT))

    @classmethod
    def WaitDismissingLevelUp(cls, pixel, delay):
        deadline = TickCount() + delay
        levelUps = 0
        while TickCount() < deadline:
            if pixel.Wait(200, 0, LoggerModule.LOG_WAIT):
                return True
            if cls.IsLevelUpScreen():
                Logger.Log("Wonderland level up screen detected, dismissing it", LogLevel.INFO)
                Click(cls.LevelUp.BLANK_AREA, 600)
                levelUps += 1
                if levelUps <= MAX_LEVEL_UPS:
                    deadline = TickCount() + delay
        return False

    @classmethod
    def ReturnToLobby(cls, delay=20000):
        Logger.Log("+=+=+ Going back to the lobby +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_returning_lobby"))
        if cls.WaitDismissingLevelUp(cls.InGame.RETURN_LOBBY, delay):
            Logger.Log("Return to lobby button found, clicking it", LogLevel.DEBUG)
            cls.ClickWhileShown(cls.InGame.RETURN_LOBBY, 200)
        else:
            Logger.Log(f"Return to lobby button NOT found after {delay} ms", LogLevel.DEBUG)

    @classmethod
    def ReturnToRoom(cls, delay=20000):
        Logger.Log("+=+=+ Going back to the room +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_returning_room"))
        if cls.WaitDismissingLevelUp(cls.InGame.RETURN_ROOM, delay):
            cls.ClickWhileShown(cls.InGame.RETURN_ROOM, 200)
        cls.LOBBY_DOOR.Wait(delay, 0, LoggerModule.LOG_WAIT)
        Sleep(250)

    # =======================================
    # Achievement and weekly limit management
    # =======================================
    @classmethod
    def ResetLastAchievements(cls, amount):
        Logger.Log(f"+=+=+ Resetting the last {amount} achievements +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_resetting_achievements").format(amount=amount))

        if not cls.WaitDismissingLevelUp(Miliastra.PAIMON_ICON, 20000):
            Logger.Log("Lobby NOT detected, achievements not reset", LogLevel.DEBUG)
            return
        Sleep(2000)
        if not SendKeyUntil(Key.MWPopular, Miliastra.PopularMW.STAR):
            Logger.Log("Popular MW screen NOT detected, achievements not reset", LogLevel.DEBUG)
            return
        if not ClickUntil(cls.PopularMW.COLLECTION, Miliastra.Collection.MANAGE, COLLECTION_RETRY_MS, 0, COLLECTION_OPEN_MS,
                          raiseOnTimeout=False):
            Logger.Log("Wonderland collection screen NOT detected, achievements not reset", LogLevel.DEBUG)
            return
        Click(cls.Collection.MANAGE, 300)
        Sleep(300)
        SendKey(Key.MWInteract)
        for index in range(1, amount + 1):
            if not cls.TickSaveDataRow(index):
                Logger.Log(f"Save data row {index} did NOT get ticked, nothing deleted", LogLevel.WARN)
                return
        Click(cls.Collection.Reset.DELETE_DATA, 300)
        Click(cls.Collection.Reset.CONFIRM_DELETE, 300)
        Click(cls.Collection.Reset.CONFIRM_DELETE, 300)

    # Ticks the Total checkbox of a row, one retry. True once it shows ticked.
    @classmethod
    def TickSaveDataRow(cls, index):
        rowStep = Offset.ACHIEVEMENT_ROW.Get()
        checkbox = GridCell(cls.Collection.Reset.SAVE_DATA.GetCoords(), 1, index, 0, rowStep)
        ticked = GridCell(cls.Collection.Reset.SAVE_DATA_TICKED.Get(), 1, index, 0, rowStep)
        return ClickUntil(checkbox, ticked, 1000, 30, 2000, raiseOnTimeout=False)

    @classmethod
    def IsExpFarmOver(cls, delay=20000):
        Logger.Log("+=+=+ Checking if we reached weekly exp limit +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_weekly_limit"))
        if IsInScreen(Miliastra.PAIMON_ICON, 20000):
            SendKeyUntil(Key.MWGameplayGuide, cls.WonderlandLevel.STAR)

        if cls.WonderlandLevel.STAR.Wait(delay, 0, LoggerModule.LOG_WAIT):
            limitReached = cls.IsWeeklyLimitShown()
            Logger.Log("Weekly exp limit reached: " + ("yes" if limitReached else "no"), LogLevel.DEBUG)
            Miliastra.levelCapped = (not limitReached) and cls.IsLevelCapShown()
            isOver = limitReached or Miliastra.levelCapped
            if isOver:
                Lock.UpdateLock(Lock.MILIASTRA_WEEKLY_EXP)
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
            return isOver

    # Only the level cap keeps the EXP full: on any other level it starts over at the next one.
    @classmethod
    def IsLevelCapShown(cls):
        deadline = TickCount() + EXP_RING_MS
        while cls.WonderlandLevel.RING_END_EMPTY.Wait(50, 30, LoggerModule.LOG_WAIT):
            if TickCount() >= deadline:
                return False
            Sleep(100)
        area = cls.WonderlandLevel.EXP_AREA.Get()
        left, top = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        result = LibOCR.Scan(left, top, right - left, bottom - top, r"\d+\s*/\s*\d+")
        text = result.text if result else ""
        exp = re.search(r"(\d+)\s*/\s*(\d+)", text)
        isCapped = (exp is not None) and (exp.group(1) == exp.group(2))
        Logger.Log(f"EXP ring is full, EXP reads '{text}', level cap: " + ("yes" if isCapped else "no"), LogLevel.DEBUG)
        return isCapped

    @classmethod
    def IsWeeklyLimitShown(cls):
        deadline = TickCount() + 2000
        limitHits = 0
        while TickCount() < deadline:
            if cls.WonderlandLevel.INTERFACE_PREVIEW.Wait(50, 0, LoggerModule.LOG_WAIT):
                return False
            if cls.WonderlandLevel.WEEKLY_LIMIT.Wait(50, 0, LoggerModule.LOG_WAIT):
                limitHits += 1
                if limitHits >= 3:
                    return True
            else:
                limitHits = 0
            Sleep(150)
        return False
