import threading

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ActivateGame
from automaton_commons.utils.diagnostics.DevMode import DevMode
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import Nation
from gi_automaton.gui import GameConf
from gi_automaton.gui.ConfigPayload import ConfigBlock
from gi_automaton.gui.MacroMenu import SectionsJson
from yorha import Sleep

# How long "Couldn't reach ..." stays in the status overlay
UNREACHED_MS = 2000


def _Teleportation():
    from gi_automaton.teleport.Teleportation import Teleportation
    return Teleportation


def _ToKath():
    from gi_automaton.movement.dailies.KathMovement import KathMovement
    return KathMovement.ToKath()


def _OpenCraftingBench():
    from gi_automaton.dailies.CraftingBench import CraftingBench
    return CraftingBench.OpenCraftingBenchFromAnywhere()


# Both only walk there from the train's arrival: opening is up to the other macros.
def _TrainKath():
    from gi_automaton.movement.dailies.KathMovement import KathMovement
    if not KathMovement.ToNationKath(Nation.TRAIN):
        _SayUnreached("train_kath")


def _TrainForge():
    from gi_automaton.movement.dailies.CraftingBenchMovement import CraftingBenchMovement
    if not CraftingBenchMovement.ToNationCraftingBench(Nation.TRAIN):
        _SayUnreached("train_forge")


def _GoToStage():
    from gi_automaton.suites.MacroSuites import MacroSuites
    MacroSuites.GoToStage()


def _SayUnreached(place: str):
    StatusOverlay.Step(Locale.Get("navigation.couldnt_reach").format(place=Locale.Get("navigation.label." + place)))
    Sleep(UNREACHED_MS)


# Asks where to end, starting from the active account's choices, and saves nothing.
def _AskEndScreen():
    from gi_automaton.ui_navigation.Game import Game
    strings = GuiBridge.Strings()
    label = Locale.Get("navigation.label.end_screen")
    reply = GuiBridge.RequestWhileShown("show_options", {
        "title": label, "settings": GameConf.EndSettings(strings), "strings": strings,
        "values": {"end_location": Game.EndLocationChoice(), "end_screen": Game.EndScreenChoice()},
    })
    if (reply == "") or (not reply.get("ok")):
        return
    values = reply["values"]
    ActivateGame()
    _Run(label, lambda: _EndScreen(values["end_location"], values["end_screen"]))()


# Ends like a run; the report window opens only when a place was not reached.
def _EndScreen(location: int, endScreen: int):
    from gi_automaton.ui_navigation.Game import Game
    Game.REPORT.Clear()
    Game.EndLikeARun(location, endScreen)
    if Game.REPORT.message:
        Game.REPORT.EndReport()


def _LeaveStygian():
    from gi_automaton.ui_navigation.Stygian import Stygian
    Stygian.LeaveForTrip()


def _Run(label: str, action):
    def Trip():
        _LeaveStygian()
        action()

    return lambda: StatusOverlay.RunMacro(label, Trip)


# NavigationMenu: Genshin-only teleport launcher. Structurally identical to MacroMenu (titled grids of
# buttons dispatched by id), so it reuses the same Python macro screen via show_macro, just with its own
# title/heading and no HELP button (help False, which "navigation"). There is no ZZZ counterpart.
#
# To add a destination: add ONE (label, action) line to the right section.

class NavigationMenu:

    _showing = False
    # The hotkey can fire again from another thread while the menu is open.
    _showingLock = threading.Lock()

    @classmethod
    # currentLobby is a Teleportation.LOBBY_* key; its button is disabled. None (a menu is open) disables none.
    def Sections(cls, currentLobby: str | None = None) -> list[dict]:
        teyvat = Locale.Get("navigation.label.teyvat")
        teapot = Locale.Get("navigation.label.teapot")
        miliastra = Locale.Get("navigation.label.miliastra")
        katheryne = Locale.Get("navigation.label.katheryne")
        nodKrai = Locale.Get("navigation.label.nod_krai")
        craftingTable = Locale.Get("navigation.label.crafting_table")
        abyss = Locale.Get("navigation.label.abyss")
        theater = Locale.Get("navigation.label.theater")
        stygian = Locale.Get("navigation.label.stygian")
        train = Locale.Get("navigation.label.train")
        trainKath = Locale.Get("navigation.label.train_kath")
        trainForge = Locale.Get("navigation.label.train_forge")
        endScreen = Locale.Get("navigation.label.end_screen")
        stage = Locale.Get("navigation.label.stage")
        here = Locale.Get("navigation.label." + currentLobby) if currentLobby else None
        note = Locale.Get("navigation.currently_in").format(place=here) if here else Locale.Get("navigation.in_a_menu")
        sections = [
            {"title": Locale.Get("navigation.section.lobbies"), "cols": 4, "disabled": (here,),
             "note": note, "items": [
                (teyvat, _Run(teyvat, lambda: _Teleportation().TeyvatVisit())),
                (train, _Run(train, lambda: _Teleportation().ToTrain())),
                (teapot, _Run(teapot, lambda: _Teleportation().TeapotVisit())),
                (miliastra, _Run(miliastra, lambda: _Teleportation().MiliastraVisit())),
            ]},
            {"title": Locale.Get("navigation.section.places"), "cols": 3, "items": [
                (katheryne, _Run(katheryne, _ToKath)),
                (nodKrai, _Run(nodKrai, lambda: _Teleportation().ToNation(Nation.NOD_KRAI))),
                (craftingTable, _Run(craftingTable, _OpenCraftingBench)),
            ]},
            {"title": Locale.Get("navigation.section.endgame"), "cols": 3, "items": [
                (abyss, _Run(abyss, lambda: _Teleportation().ToSpiralAbyss())),
                (theater, _Run(theater, lambda: _Teleportation().ToImaginariumTheater())),
                (stygian, _Run(stygian, lambda: _Teleportation().ToStygianOnslaught())),
            ]},
        ]
        if DevMode.IsEnabled():
            sections.append({"title": Locale.Get("navigation.section.dev"), "cols": 3, "items": [
                (trainKath, _Run(trainKath, _TrainKath)),
                (trainForge, _Run(trainForge, _TrainForge)),
                (endScreen, _AskEndScreen),
                (stage, _Run(stage, _GoToStage)),
            ]})
        return sections

    # Open the Python navigation menu (blocking) and teleport where the user picks.
    @classmethod
    def Show(cls) -> None:
        if not GuiBridge.IsConnected():
            Logger.Log("GUI host not connected; cannot open the navigation menu.", LogLevel.WARN)
            return
        # Same guard as MacroMenuCore.Show: a press while this menu, or a window a running trip waits on,
        # is open brings that window back in front of the game instead.
        with cls._showingLock:
            alreadyShowing = cls._showing or GuiBridge.WaitingOnWindow()
            if not alreadyShowing:
                cls._showing = True
        if alreadyShowing:
            GuiBridge.ActivateHostWindow()
            return
        try:
            reply = GuiBridge.RequestWhileShown("show_macro", cls._Payload())
        finally:
            cls._showing = False

        if GuiBridge.JsonStr(reply, "type") != "macro_chosen":
            return
        id_ = GuiBridge.JsonStr(reply, "id")
        Logger.Log("Navigation chosen: " + id_, LogLevel.DEBUG)
        cls._Start(id_)

    # ---- internals ------------------------------------------------------------

    @classmethod
    def _Payload(cls) -> dict:
        return {
            "sections": SectionsJson(cls.Sections(_Teleportation().CurrentLobby())),
            "title": Locale.Get("gui.navigation.title"),
            "heading": Locale.Get("gui.navigation.heading"),
            "which": "navigation",
            "config": ConfigBlock(),
        }

    @classmethod
    def _Start(cls, id_: str) -> None:
        ActivateGame()
        for section in cls.Sections():
            for item in section["items"]:
                if item[0].lower() == id_.lower():
                    item[1]()
                    return
        raise RuntimeError("This destination isn't implemented yet: " + id_)
