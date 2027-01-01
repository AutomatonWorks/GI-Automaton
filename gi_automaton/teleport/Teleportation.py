from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, SendKey, ZoomIn, ZoomOut
from automaton_commons.screen.capture.LibScreen import GetGameCenter
from automaton_commons.screen.input.GameInput import Send
from automaton_commons.screen.navigation.ScreenNav import (
    LOAD_TIMEOUT_MS,
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    OpenByKey,
    ScreenNavError,
    WaitGone,
    WaitSettled,
)
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import App, Nation
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.ui_navigation.Bag import Bag
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.ui_navigation.TrainIcon import TrainIcon
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep
from yorha.vision.PixelGroup import AnyOf

# Lobby keys; each one is also the tail of its "navigation.label.*" string
LOBBY_TEYVAT = "teyvat"
LOBBY_TEAPOT = "teapot"
LOBBY_MILIASTRA = "miliastra"

# How long "Already in ..." or "Couldn't reach ..." stays in the status overlay before the trip ends
ALREADY_THERE_MS = 2000
# Walks back from whatever an interact prompt offers, so placing the Teapot does not pick it instead
STEP_BACK_TIMEOUT_MS = 5000
PROMPT_VARIATION = 10
# Placing the Teapot again after "cannot deploy here", each time a bit further back
DEPLOY_TRIES = 7
# A deployed Teapot closes the Bag right away; "Cannot deploy here" leaves it open
DEPLOY_CHECK_MS = 1000
MOVE_BACK_MORE_MS = 1000
# How long a freshly opened map gets to show Teyvat's Abyss and Theater pills
TEYVAT_MAP_CHECK_MS = 500
# How long a click on a map spot waits for its teleport panel before clicking again
PANEL_RETRY_MS = 2000
WAYPOINT_TRIES = 4
# How long a freshly opened map gets to list the train before the trip goes through Snezhnaya
TRAIN_CHECK_MS = 1500
# Along the train's carpet, away from the double door
TRAIN_DIRECTION = 322.75


class Teleportation:

    # The Teapot goes first since its HUD also passes for Teyvat's. None while a menu or a loading
    # screen hides all three.
    @staticmethod
    def CurrentLobby() -> str | None:
        if IsInScreen(Game.UI.IN_TEAPOT, 50):
            return LOBBY_TEAPOT
        if IsInScreen(Miliastra.PAIMON_ICON, 50):
            return LOBBY_MILIASTRA
        if IsInScreen(Game.UI.IN_GAME, 50):
            return LOBBY_TEYVAT
        return None

    # Backs out of any menu, then returns the lobby the trip starts from. None when there is nothing
    # to do: already at the target (said in the status overlay) or the game could not be reached.
    @staticmethod
    def _StartingLobby(target: str) -> str | None:
        inWorld = AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON)
        if not IsInScreen(inWorld, 250):
            Logger.Log("Not in a lobby -> going back to the game first.", LogLevel.DEBUG)
            try:
                BackToScreen(inWorld, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
                return None
        current = Teleportation.CurrentLobby()
        if current == target:
            Logger.Log("Already in " + target + ".", LogLevel.DEBUG)
            place = Locale.Get("navigation.label." + target)
            StatusOverlay.Step(Locale.Get("navigation.already_in").format(place=place))
            Sleep(ALREADY_THERE_MS)
            return None
        return current

    @staticmethod
    def TeyvatVisit():
        Logger.Log("+=+=+ TeyvatVisit +=+=+", LogLevel.DEBUG)
        current = Teleportation._StartingLobby(LOBBY_TEYVAT)
        if current == LOBBY_TEAPOT:
            Teleportation._TeapotGadget(LOBBY_TEYVAT)
        elif current == LOBBY_MILIASTRA:
            Miliastra.LeaveMiliastra()

    @staticmethod
    def TeapotVisit():
        Logger.Log("+=+=+ TeapotVisit +=+=+", LogLevel.DEBUG)
        current = Teleportation._StartingLobby(LOBBY_TEAPOT)
        if current is None:
            return
        # The gadget only works in Teyvat, so Miliastra is left first
        if current == LOBBY_MILIASTRA:
            Miliastra.LeaveMiliastra()
            WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)
        Teleportation._TeapotGadget(LOBBY_TEAPOT)

    # Places the Serenitea Pot gadget, which goes in from Teyvat and out from inside
    @staticmethod
    def _TeapotGadget(destination: str):
        for attempt in range(1, DEPLOY_TRIES + 1):
            placed = Teleportation._PlaceTeapot()
            if placed is None:
                break
            if placed:
                Teleportation._EnterTeapot(destination)
                return
            if attempt == DEPLOY_TRIES:
                break
            # "Cannot deploy here": back out and try a few steps further away
            Logger.Log("The Teapot could not be deployed here, moving back to try again.", LogLevel.DEBUG)
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
                return
            SendKey(Key.MoveBackward, MOVE_BACK_MORE_MS)
        Teleportation._TeapotFailed(destination)

    # True once the Teapot stands with its prompt up, False when it could not be deployed there, None when the
    # Bag holds no Teapot
    @staticmethod
    def _PlaceTeapot() -> bool | None:
        Teleportation._StepAwayFromPrompts()
        Bag.OpenGadgetMenu()
        teapotPos = Bag.FindFirst5star()
        if not teapotPos:
            return None
        # Within Gadget Menu: the Interact key places the selected gadget
        Click(teapotPos)
        SendKey(Key.Interact)
        if not WaitGone(Bag.BAG_ICON, DEPLOY_CHECK_MS):
            return False
        # Outside Gadget Menu: the deployed Teapot brings up its prompt
        return WaitSettled(Game.UI.IN_GAME, UI_TIMEOUT_MS) and WaitSettled(Bag.DIALOGUE_BOX, UI_TIMEOUT_MS)

    @staticmethod
    def _EnterTeapot(destination: str):
        SendKey(Key.Interact)
        # the HUD stays up for a moment after Interact, so wait for the loading screen before the arrival
        WaitGone(Game.UI.IN_GAME, UI_TIMEOUT_MS)
        arrival = Game.UI.IN_TEAPOT if (destination == LOBBY_TEAPOT) else Game.UI.IN_GAME
        if WaitSettled(arrival, LOAD_TIMEOUT_MS):
            Logger.Log("Reached " + destination + ".", LogLevel.DEBUG)
            return
        Teleportation._TeapotFailed(destination)

    @staticmethod
    def _TeapotFailed(destination: str):
        Logger.Log(destination + " cant be accessed.", LogLevel.DEBUG)
        if destination == LOBBY_TEAPOT:
            try:
                BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
            except ScreenNavError as navErr:
                GlobalReport.AddError(navErr)
        place = Locale.Get("navigation.label." + destination)
        StatusOverlay.Step(Locale.Get("navigation.couldnt_reach").format(place=place))
        Sleep(ALREADY_THERE_MS)

    @staticmethod
    def _StepAwayFromPrompts():
        if not Game.UI.INTERACT_PROMPT.Wait(50, PROMPT_VARIATION, False):
            return
        # Held down while the prompt is watched, released the moment it goes
        Send("{" + Key.MoveBackward + " down}")
        try:
            gone = WaitGone(Game.UI.INTERACT_PROMPT, STEP_BACK_TIMEOUT_MS, PROMPT_VARIATION)
        finally:
            Send("{" + Key.MoveBackward + " up}")
        if not gone:
            Logger.Log("An interact prompt is still showing after walking back.", LogLevel.DEBUG)

    @staticmethod
    def MiliastraVisit():
        Logger.Log("+=+=+ MiliastraVisit +=+=+", LogLevel.DEBUG)
        if Teleportation._StartingLobby(LOBBY_MILIASTRA) is None:
            return

        Miliastra.EnterMiliastra()
        if IsInScreen(Miliastra.PAIMON_ICON, 250):
            Logger.Log("Reached Miliastra.", LogLevel.DEBUG)
            return

        Logger.Log("Miliastra cant be accessed.", LogLevel.DEBUG)
        try:
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)

    @staticmethod
    def ToNation(selectedNation):
        Logger.Log("+=+=+ Teleporting to a Nation +=+=+", LogLevel.DEBUG)
        OpenByKey(Key.Map, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(selectedNation)
        ZoomIn(App.ZOOM_MAX_AMOUNT)
        waypoint = MapNavigation.KATH_WAYPOINTS.get(selectedNation, GetGameCenter())
        if selectedNation in MapNavigation.KATH_SINGLE_OPTION:
            Teleportation._ClickUntilPanel(waypoint)
        else:
            Teleportation._ClickWaypointInList(waypoint)
        if not MapNavigation.TpPossible():
            Logger.Log("Teleport not possible in this Nation.", LogLevel.DEBUG)
            return False
        SendKey(Key.Interact)
        WaitGone(MapNavigation.MAP_ICON, UI_TIMEOUT_MS)
        WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)
        return True

    # Opens the map on Teyvat. Teyvat's own map already is; the Theater and Miliastra need the map menu
    # to switch to it.
    @staticmethod
    def _OpenTeyvatMap():
        OpenByKey(Key.Map, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        if WaitSettled(AnyOf(MapNavigation.ABYSS_PILL, MapNavigation.THEATER_PILL), TEYVAT_MAP_CHECK_MS):
            return
        Logger.Log("Not on Teyvat's map -> switching through the map menu.", LogLevel.DEBUG)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
        WaitSettled(MapNavigation.MAP_ICON, UI_TIMEOUT_MS)

    # A waypoint among others opens a list first. The game can miss either click or the zoom before them,
    # so all are repeated.
    @staticmethod
    def _ClickWaypointInList(waypoint) -> bool:
        for attempt in range(1, WAYPOINT_TRIES + 1):
            Logger.Log(f"Clicking the waypoint, try {attempt}", LogLevel.DEBUG)
            Click(waypoint)
            Click(MapNavigation.Teleport.FIRST_OPTION)
            if IsInScreen(MapNavigation.Teleport.CONFIRM, PANEL_RETRY_MS):
                return True
            ZoomIn(App.ZOOM_MAX_AMOUNT)
        return False

    # Clicks a map spot until its teleport panel shows
    @staticmethod
    def _ClickUntilPanel(target, panel=MapNavigation.Teleport.CONFIRM) -> bool:
        return ClickUntil(target, panel, PANEL_RETRY_MS, timeout=UI_TIMEOUT_MS, raiseOnTimeout=False)

    # The selected point's panel teleports on the Interact key, no need to move to its button
    @staticmethod
    def _TeleportFromPanel():
        if MapNavigation.TpPossible():
            SendKey(Key.Interact)

    @staticmethod
    def ToSpiralAbyss():
        Logger.Log("+=+=+ Teleporting to Spiral Abyss +=+=+", LogLevel.DEBUG)
        Teleportation._OpenTeyvatMap()
        if Teleportation._ClickUntilPanel(MapNavigation.ABYSS_PILL):
            Teleportation._TeleportFromPanel()

    @staticmethod
    def ToImaginariumTheater():
        Logger.Log("+=+=+ Teleporting to Imaginarium Theater +=+=+", LogLevel.DEBUG)

        # When using this within Miliastra, will leave MW first
        if IsInScreen(Miliastra.PAIMON_ICON, 250):
            Logger.Log("In Miliastra -> Changing to Teyvat.", LogLevel.DEBUG)
            Miliastra.LeaveMiliastra()
            WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)

        Teleportation._OpenTeyvatMap()
        if Teleportation._ClickUntilPanel(MapNavigation.THEATER_PILL):
            Teleportation._TeleportFromPanel()

    # Stygian_1 is a spot on the map seen from Mondstadt, so the map menu is always needed to centre it there.
    # True once the world is back after the teleport.
    @staticmethod
    def ToStygianOnslaught() -> bool:
        Logger.Log("+=+=+ Teleporting to Stygian Onslaught +=+=+", LogLevel.DEBUG)
        OpenByKey(Key.Map, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        MapNavigation.OpenMapMenu()
        MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
        WaitSettled(MapNavigation.MAP_ICON, UI_TIMEOUT_MS)
        ZoomOut(App.ZOOM_MAX_AMOUNT)
        Teleportation._ClickUntilPanel(MapNavigation.Teleport.Stygian_1)
        return Teleportation._ArriveFromPanel()

    # Through the Handbook: option is its Domains entry, name the domain as the game writes it, otherNames
    # the other domains of that entry.
    # True once the character stands at its door, with the prompt up. The game puts it in front of the door, facing it.
    @staticmethod
    def ToDomain(option: int, name: str, otherNames=()) -> bool:
        from gi_automaton.ui_navigation.DomainList import DomainList
        from gi_automaton.ui_navigation.Handbook import Handbook

        Logger.Log(f"+=+=+ Teleporting to {name} +=+=+", LogLevel.DEBUG)
        Handbook.OpenOnDomains()
        DomainList.OpenOnMap(option, name, otherNames)
        return Teleportation._ArriveFromPanel() and WorldMovement.WalkToPrompt()

    # True once the world is back after the teleport
    @staticmethod
    def _ArriveFromPanel(panel=MapNavigation.Teleport.CONFIRM) -> bool:
        if not WaitSettled(panel, UI_TIMEOUT_MS):
            return False
        SendKey(Key.Interact)
        WaitGone(MapNavigation.MAP_ICON, UI_TIMEOUT_MS)
        return WaitSettled(Game.UI.IN_GAME, LOAD_TIMEOUT_MS)

    # The character arrives facing the way it did before, so it is turned the same way each time.
    # Only menus are dead right after the load, so the turn needs no wait.
    @staticmethod
    def ToTrain(mustFace: bool = True) -> bool:
        if not Teleportation._TeleportToTrain():
            return False
        try:
            WorldMovement.Face(TRAIN_DIRECTION)
        except RuntimeError as err:
            if mustFace:
                raise
            Logger.Log(str(err), LogLevel.ERROR)
        return True

    # The map always lists the train while in Snezhnaya, elsewhere only sometimes.
    @staticmethod
    def _TeleportToTrain() -> bool:
        Logger.Log("+=+=+ Teleporting to the train +=+=+", LogLevel.DEBUG)
        trainPanel = MapNavigation.Teleport.TRAIN_PANEL
        if Teleportation._OpenTrainPanel(TRAIN_CHECK_MS):
            return Teleportation._ArriveFromPanel(trainPanel)
        Logger.Log("The map does not list the train -> going to Snezhnaya first.", LogLevel.DEBUG)
        if not Teleportation.ToNation(Nation.SNEZHNAYA):
            return False
        Teleportation._OpenMapOnArrival()
        return Teleportation._OpenTrainPanel(UI_TIMEOUT_MS) and Teleportation._ArriveFromPanel(trainPanel)

    # The game drops keys right after a load, so the key is pressed again while the world is still up.
    @staticmethod
    def _OpenMapOnArrival() -> None:
        Sleep(Game.ARRIVAL_MS)
        IsInScreen(Game.UI.IN_GAME, Game.HUD_BACK_MS)
        for attempt in range(1, Game.ARRIVAL_TRIES + 1):
            if IsInScreen(Game.UI.IN_GAME, 1):
                Logger.Log(f"Opening the map after the teleport, try {attempt}", LogLevel.DEBUG)
                SendKey(Key.Map)
            if IsInScreen(MapNavigation.MAP_ICON, Game.ARRIVAL_RETRY_MS):
                return

    @staticmethod
    def _OpenTrainPanel(timeout: int) -> bool:
        OpenByKey(Key.Map, MapNavigation.MAP_ICON, AnyOf(Game.UI.IN_GAME, Game.UI.IN_TEAPOT, Miliastra.PAIMON_ICON), 5000, 25, 25)
        spot = TrainIcon.Wait(timeout)
        return (spot is not None) and Teleportation._ClickUntilPanel(spot, MapNavigation.Teleport.TRAIN_PANEL)
