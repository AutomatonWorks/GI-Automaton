from automaton_commons.LibCommon import Click, GridCell
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.ScreenNav import UI_TIMEOUT_MS, OpenByKey, ScreenNavError, WaitSettled
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.Key import Key
from yorha import Sleep


class Bag:

    BAG_ICON = PixelDef("0xD3BC8E", Position.C, AspectRatio.U, "Bag.BAG_ICON", {
        Resolution.FHD: [147, 56, Offset.NONE],
        Resolution.QHD: [197, 75, Offset.NONE],
    })

    # Top of the cream circle behind the Gadget tab: only there while Gadget is the selected tab
    GADGET_ICON = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Bag.GADGET_ICON", {
        Resolution.FHD: [1373, 21, Offset.NONE],
        Resolution.QHD: [1845, 28, Offset.NONE],
    })
    # The same circle top behind whichever tab is selected, along the tab row: it shows the row is drawn
    SELECTED_TAB = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Bag.SELECTED_TAB", {
        Resolution.FHD: [740, 20, 1828, 23, Offset.NONE],
        Resolution.QHD: [1000, 26, 2450, 30, Offset.NONE],
    })
    MAX_PER_QUICKSWAP_MENU = 4
    BAG_KEY_TRIES = 3
    BAG_OPEN_MS = 1500

    # Ordered as the first 5 star in any Bag, so what is being checked is the leftest star
    FIRST_5STAR = PixelDef("0xFFCC32", Position.C, AspectRatio.U, "Bag.FIRST_5STAR", {
        Resolution.FHD: [200, 230, Offset.NONE],
        Resolution.QHD: [264, 309, Offset.NONE],
    })

    DIALOGUE_BOX = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Bag.DIALOGUE_BOX", {
        Resolution.FHD: [1559, 530, 1573, 548, Offset.NONE],
        Resolution.QHD: [2095, 707, 2114, 731, Offset.NONE],
    })

    @classmethod
    def OpenGadgetMenu(cls):
        Logger.Log("+=+=+ OpenGadgetMenu +=+=+", LogLevel.DEBUG)

        # Right after a load (leaving Miliastra) the HUD is up before the game takes keys, so the press can be lost
        for attempt in range(1, cls.BAG_KEY_TRIES + 1):
            try:
                OpenByKey(Key.Bag, cls.BAG_ICON, Game.UI.IN_GAME, cls.BAG_OPEN_MS, 250, 250)
                break
            except ScreenNavError:
                if attempt == cls.BAG_KEY_TRIES:
                    raise
                Logger.Log("The Bag didn't open, pressing its key again.", LogLevel.DEBUG)
        # The tab row draws a moment after the Bag opens: read which tab is selected only once it is there
        if not WaitSettled(cls.SELECTED_TAB, UI_TIMEOUT_MS):
            Logger.Log("No selected tab showed in the Bag.", LogLevel.DEBUG)
        if not cls.GADGET_ICON.Wait():
            Logger.Log("Opening in Bag: Gadget Menu", LogLevel.DEBUG)
            Click(cls.GADGET_ICON)
            Sleep(500)
        else:
            Logger.Log("Already in Bag: Gadget Menu", LogLevel.DEBUG)

    @classmethod
    def FindFirst5star(cls):
        Logger.Log("+=+=+ FindFirst5star +=+=+", LogLevel.DEBUG)

        for position in range(1, cls.MAX_PER_QUICKSWAP_MENU + 2):
            Logger.Log(f"Checking Position Nr.{position}.", LogLevel.DEBUG)
            currentCheckedItem = GridCell(cls.FIRST_5STAR.Get(), position, 1, Offset.BAG_ITEM_SPACING_X.Get(), 0)
            if currentCheckedItem.Wait(25):
                return currentCheckedItem.GetCoords()
