from automaton_commons.LibCommon import Click, ClickUntil, ClickWhile, GridCell
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import UI_TIMEOUT_MS, WaitSettled
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import Nation
from gi_automaton.screen.Offset import Offset
from yorha import Sleep
from yorha.vision.PixelGroup import AnyOf

# How long a click waits for the map menu to open, and for the screen it clicked to go away, before clicking again
MENU_RETRY_MS = 1500
MENU_GONE_MS = 2000
# The menu is gone before the picked map has loaded, and a zoom or click in between is lost
MAP_LOAD_MS = 500

# =======================================
# Map Navigation Functions
# =======================================


class MapNavigation:

    # Bottom left icon of any map (Star, House, Teapot etc.)
    MAP_ICON = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MapNavigation.MAP_ICON", {
        Resolution.FHD: [2404, 986, 2411, 1016, Offset.NONE],
        Resolution.QHD: [3230, 1325, 3240, 1365, Offset.NONE],
    })
    FIRST_OPTION = PixelDef("", Position.R, AspectRatio.U, "MapNavigation.FIRST_OPTION", {
        Resolution.FHD: [2020, 179, Offset.NONE],
        Resolution.QHD: [2685, 238, Offset.NONE],
    })

    # Icon + text of the lines above the menu (Daily Commissions / Travelers' Tales); 0, 1 or 2 may be shown
    HEADER_LINE_1 = PixelDef("0xC0A880", Position.R, AspectRatio.U, "MapNavigation.HEADER_LINE_1", {
        Resolution.FHD: [1349, 95, 1403, 109, Offset.NONE],
        Resolution.QHD: [2538, 127, 2640, 145, Offset.NONE],
    })
    HEADER_LINE_2 = PixelDef("0xC0A880", Position.R, AspectRatio.U, "MapNavigation.HEADER_LINE_2", {
        Resolution.FHD: [1349, 133, 1403, 147, Offset.NONE],
        Resolution.QHD: [2538, 178, 2640, 196, Offset.NONE],
    })
    # Centre of the close X at the top right of the region menu (Mondstadt, Liyue...): only there while it is open
    MENU_CLOSE = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MapNavigation.MENU_CLOSE", {
        Resolution.FHD: [2442, 35, 2447, 38, Offset.NONE],
        Resolution.QHD: [3283, 46, 3289, 50, Offset.NONE],
    })

    # The Abyss and Theater pills at the top right of Teyvat's map; clicking one opens its teleport panel.
    # They slide sideways with the modes done, hence the long strips. Not on the Theater's or Miliastra's own
    # maps, where the map menu has to switch to Teyvat first.
    # Cyan at the bottom of the Abyss icon's diamond
    ABYSS_PILL = PixelDef("0x00F4FF", Position.R, AspectRatio.U, "MapNavigation.ABYSS_PILL", {
        Resolution.FHD: [1180, 55, 2455, 59, Offset.NONE],
        Resolution.QHD: [1600, 74, 3300, 78, Offset.NONE],
    })
    # Cyan band across the Theater icon's diamond
    THEATER_PILL = PixelDef("0x00CCFF", Position.R, AspectRatio.U, "MapNavigation.THEATER_PILL", {
        Resolution.FHD: [1180, 51, 2455, 54, Offset.NONE],
        Resolution.QHD: [1600, 68, 3300, 72, Offset.NONE],
    })

    class Teleport:
        CONFIRM = PixelDef("0xFFCC33", Position.L, AspectRatio.U, "Teleport.CONFIRM", {
            Resolution.FHD: [2036, 1009, Offset.LEFT],
            Resolution.QHD: [2743, 1349, Offset.LEFT],
        })
        # Tip of the pin on "Go to the train": the shooting range button pushes it to the right
        TRAIN_CONFIRM = PixelDef("0xFFCC33", Position.R, AspectRatio.U, "Teleport.TRAIN_CONFIRM", {
            Resolution.FHD: [2299, 1011, 2307, 1016, Offset.NONE],
            Resolution.QHD: [3066, 1348, 3074, 1355, Offset.NONE],
        })
        TRAIN_PANEL = AnyOf(CONFIRM, TRAIN_CONFIRM)

        FIRST_OPTION = PixelDef("", Position.R, AspectRatio.U, "Teleport.FIRST_OPTION", {
            Resolution.FHD: [1800, 735, Offset.NONE],
            Resolution.QHD: [2381, 976, Offset.NONE],
        })
        Stygian_1 = PixelDef("", Position.C, AspectRatio.U, "Teleport.Stygian_1", {
            Resolution.FHD: [1012, 1042, Offset.NONE],
            Resolution.QHD: [1364, 1388, Offset.NONE],
        })

    KATH_WAYPOINTS = {
        Nation.SUMERU: PixelDef("", Position.C, AspectRatio.U, "KathWaypoint.SUMERU", {
            Resolution.FHD: [1480, 790, Offset.NONE],
            Resolution.QHD: [1987, 1044, Offset.NONE],
        }),
        Nation.NATLAN: PixelDef("", Position.C, AspectRatio.U, "KathWaypoint.NATLAN", {
            Resolution.FHD: [1101, 465, Offset.NONE],
            Resolution.QHD: [1481, 619, Offset.NONE],
        }),
        Nation.SNEZHNAYA: PixelDef("", Position.C, AspectRatio.U, "KathWaypoint.SNEZHNAYA", {
            Resolution.FHD: [1422, 205, Offset.NONE],
            Resolution.QHD: [1911, 275, Offset.NONE],
        }),
    }

    KATH_SINGLE_OPTION = {
        Nation.INAZUMA: True,
        Nation.NATLAN: True,
    }

    @classmethod
    def OpenMapMenu(cls):
        Logger.Log("+=+=+ OpenMapMenu +=+=+", LogLevel.DEBUG)
        if WaitSettled(cls.MAP_ICON, UI_TIMEOUT_MS):
            ClickUntil(cls.MAP_ICON.Get().GetBottomRightCoords(), cls.MENU_CLOSE, MENU_RETRY_MS,
                       timeout=UI_TIMEOUT_MS, raiseOnTimeout=False)

    @classmethod
    def CountMapMenuHeaderLines(cls):
        # once the menu is open its header lines are drawn, so they need no wait of their own
        WaitSettled(cls.MENU_CLOSE, UI_TIMEOUT_MS)
        headerLines = 0
        if cls.HEADER_LINE_1.Wait(1, 0, LoggerModule.LOG_WAIT):
            headerLines = 1
            if cls.HEADER_LINE_2.Wait(1, 0, LoggerModule.LOG_WAIT):
                headerLines = 2
        return headerLines

    @classmethod
    def ClickOnMapMenuOption(cls, targetNation):
        Logger.Log("+=+=+ ClickOnMapMenuOption +=+=+", LogLevel.DEBUG)
        targetRow = ((targetNation - 1) // 2) + 1
        targetColumn = ((targetNation - 1) % 2) + 1
        groupGaps = 0
        if targetRow > 4:
            groupGaps += 1
        if targetRow > 7:
            groupGaps += 1
        headerLines = cls.CountMapMenuHeaderLines()
        Logger.Log(f"Target Row: {targetRow}, Target Column: {targetColumn}, Header lines: {headerLines}", LogLevel.VERBOSE)
        cell = GridCell(cls.FIRST_OPTION.GetCoords(), targetColumn, targetRow, Offset.MAP_MENU_X.Get(),
                        Offset.MAP_MENU_Y.Get())
        x = cell[0]
        y = cell[1] + (groupGaps * Offset.MAP_MENU_GROUP_GAP.Get()) + ((headerLines - 1) * Offset.MAP_MENU_HEADER_LINE.Get())
        Logger.Log(f"Clicking on Nation at coordinates: [{x}, {y}]", LogLevel.VERBOSE)
        # the X goes away with the menu, or dims under the confirm box of Miliastra
        ClickWhile([x, y], cls.MENU_CLOSE, timeout=UI_TIMEOUT_MS, retryMs=MENU_GONE_MS)
        Sleep(MAP_LOAD_MS)

    @classmethod
    def TpPossible(cls, delay=UI_TIMEOUT_MS):
        return WaitSettled(cls.Teleport.CONFIRM, delay)

    # Clicks a map location and confirms the teleport popup.
    # Named TeleportTo to avoid a clash with the nested Teleport class.
    @classmethod
    def TeleportTo(cls, location):
        Logger.Log("+=+=+ TeleportTo +=+=+", LogLevel.DEBUG)
        Click(location)
        if cls.TpPossible():
            ClickWhile(cls.Teleport.CONFIRM, cls.Teleport.CONFIRM, timeout=UI_TIMEOUT_MS, retryMs=MENU_GONE_MS)
            Logger.Log("Teleport confirmed", LogLevel.DEBUG)
        else:
            raise RuntimeError("Teleport confirmation button not found")
