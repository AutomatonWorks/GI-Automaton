from automaton_commons.LibCommon import Click, SendKey, ZoomIn, ZoomOut
from automaton_commons.screen.LibScreen import GetGameCenter
from automaton_commons.screen.ScreenNav import BackToScreen, IsInScreen, OpenByKey, ScreenNavError
from automaton_commons.types.PixelGroup import AnyOf
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.Constants import App, Nation
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.ui_navigation.Bag import Bag
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.ui_navigation.Navigation import Confirm
from gi_automaton.utils.Key import Key
from gi_automaton.utils.Report import GlobalReport
from yorha import Sleep


class Teleportation:

    @staticmethod
    def TeyvatVisit():
        Logger.Log("+=+=+ TeyvatVisit +=+=+", LogLevel.DEBUG)

        if IsInScreen(Game.UI.IN_TEAPOT, 50):
            Teleportation.TeapotVisit()
            return
        elif IsInScreen(Miliastra.PAIMON_ICON, 50):
            Miliastra.LeaveMiliastra()
            return
        elif IsInScreen(Game.UI.IN_GAME, 50):
            Logger.Log("Already in Teyvat.", LogLevel.DEBUG)
            return

        Logger.Log("Unknown Lobby/Place.", LogLevel.DEBUG)

    @staticmethod
    def TeapotVisit():
        Logger.Log("+=+=+ TeapotVisit +=+=+", LogLevel.DEBUG)

        # When using this within Miliastra, will leave MW first
        if IsInScreen(Miliastra.PAIMON_ICON, 250):
            Logger.Log("In Miliastra -> Changing to Teyvat.", LogLevel.DEBUG)
            Miliastra.LeaveMiliastra()
            Sleep(2000)

        if IsInScreen(Game.UI.IN_TEAPOT, 250):
            Logger.Log("In Teapot -> Changing to Teyvat.", LogLevel.DEBUG)
            destination = "Teyvat"
        elif IsInScreen(Game.UI.IN_GAME, 250):
            Logger.Log("In Teyvat -> Changing to Teapot.", LogLevel.DEBUG)
            destination = "Teapot"
        else:
            Logger.Log("Neither in Teyvat nor in Teapot.", LogLevel.DEBUG)
            raise ScreenNavError("Can't visit the Teapot: not in Teyvat nor in the Teapot")

        Bag.OpenGadgetMenu()
        teapotPos = Bag.FindFirst5star()

        if teapotPos:
            # Within Gadget Menu
            Click(teapotPos)
            Click(Confirm.BOTTOM_RIGHT)

            # Outside Gadget Menu
            if IsInScreen(Game.UI.IN_GAME, 2000) and Bag.DIALOGUE_BOX.Wait(500):
                SendKey(Key.Interact)
                Sleep(3000)
                if destination == "Teyvat":
                    if IsInScreen(Game.UI.IN_GAME, 20000):
                        Logger.Log("Reached " + destination + ".", LogLevel.DEBUG)
                        return
                elif destination == "Teapot":
                    if IsInScreen(Game.UI.IN_TEAPOT, 20000):
                        Logger.Log("Reached " + destination + ".", LogLevel.DEBUG)
                        return
        Logger.Log(destination + " cant be accessed.", LogLevel.DEBUG)
        if destination == "Teapot":
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)

    @staticmethod
    def MiliastraVisit():
        Logger.Log("+=+=+ MiliastraVisit +=+=+", LogLevel.DEBUG)

        if IsInScreen(Miliastra.PAIMON_ICON, 250):
            Logger.Log("In Miliastra -> Changing to Teyvat.", LogLevel.DEBUG)
            destination = "Teyvat"
        elif IsInScreen(Game.UI.IN_GAME, 250):
            Logger.Log("In Teyvat -> Changing to Miliastra.", LogLevel.DEBUG)
            destination = "Miliastra"
        else:
            Logger.Log("Neither in Teyvat nor in Miliastra.", LogLevel.DEBUG)
            raise ScreenNavError("Can't visit Miliastra: not in Teyvat nor in Miliastra")

        if destination == "Miliastra":
            Miliastra.EnterMiliastra()
            if IsInScreen(Miliastra.PAIMON_ICON, 250):
                Logger.Log("Reached " + destination + ".", LogLevel.DEBUG)
                return
        elif destination == "Teyvat":
            Miliastra.LeaveMiliastra()
            if IsInScreen(Game.UI.IN_GAME, 250):
                Logger.Log("Reached " + destination + ".", LogLevel.DEBUG)
                return

        Logger.Log(destination + " cant be accessed.", LogLevel.DEBUG)
        try:
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)

    @staticmethod
    def ToNation(selectedNation):
        Logger.Log("+=+=+ Teleporting to a Nation +=+=+", LogLevel.DEBUG)
        OpenByKey(MapNavigation.MAP_KEY, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(selectedNation)
        ZoomIn(App.ZOOM_MAX_AMOUNT)
        Click(MapNavigation.KATH_WAYPOINTS.get(selectedNation, GetGameCenter()))
        if selectedNation not in MapNavigation.KATH_SINGLE_OPTION:
            Click(MapNavigation.Teleport.FIRST_OPTION, 600)
        if not MapNavigation.TpPossible():
            Logger.Log("Teleport not possible in this Nation.", LogLevel.DEBUG)
            return False
        SendKey(Key.Interact)
        IsInScreen(Game.UI.IN_GAME, 20000)
        Sleep(1000)
        return True

    @staticmethod
    def ToSpiralAbyss():
        Logger.Log("+=+=+ Teleporting to Spiral Abyss +=+=+", LogLevel.DEBUG)
        OpenByKey(MapNavigation.MAP_KEY, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
        Click(MapNavigation.Teleport.Abyss_1, 300)
        if MapNavigation.TpPossible():
            Click(MapNavigation.Teleport.CONFIRM, 500)

    @staticmethod
    def ToImaginariumTheater():
        Logger.Log("+=+=+ Teleporting to Imaginarium Theater +=+=+", LogLevel.DEBUG)

        # When using this within Miliastra, will leave MW first
        if IsInScreen(Miliastra.PAIMON_ICON, 250):
            Logger.Log("In Miliastra -> Changing to Teyvat.", LogLevel.DEBUG)
            Miliastra.LeaveMiliastra()
            Sleep(2000)

        OpenByKey(MapNavigation.MAP_KEY, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
        Click(MapNavigation.Teleport.IT_1, 300)
        if MapNavigation.TpPossible():
            Click(MapNavigation.Teleport.CONFIRM, 500)

    @staticmethod
    def ToStygianOnslaught():
        Logger.Log("+=+=+ Teleporting to Stygian Onslaught +=+=+", LogLevel.DEBUG)
        OpenByKey(MapNavigation.MAP_KEY, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
        ZoomOut()
        Click(MapNavigation.Teleport.Stygian_1, 300)
        if MapNavigation.TpPossible():
            Click(MapNavigation.Teleport.CONFIRM, 500)
