from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ActivateGame
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.Constants import Nation
from gi_automaton.gui.ConfigPayload import ConfigBlock
from gi_automaton.gui.MacroMenu import SectionsJson


def _Teleportation():
    from gi_automaton.teleport.Teleportation import Teleportation
    return Teleportation


def _ToKath():
    from gi_automaton.movement.dailies.KathMovement import KathMovement
    return KathMovement.ToKath()


def _OpenCraftingBench():
    from gi_automaton.dailies.CraftingBench import CraftingBench
    return CraftingBench.OpenCraftingBenchFromAnywhere()


def _Run(label: str, action):
    return lambda: StatusOverlay.RunMacro(label, action)


# NavigationMenu: Genshin-only teleport launcher. Structurally identical to MacroMenu (titled grids of
# buttons dispatched by id), so it reuses the same Python macro screen via show_macro, just with its own
# title/heading and no HELP button (help False, which "navigation"). There is no ZZZ counterpart.
#
# To add a destination: add ONE (label, action) line to the right section.

class NavigationMenu:

    _showing = False

    @classmethod
    def Sections(cls) -> list[dict]:
        teyvat = Locale.Get("navigation.label.teyvat")
        teapot = Locale.Get("navigation.label.teapot")
        miliastra = Locale.Get("navigation.label.miliastra")
        katheryne = Locale.Get("navigation.label.katheryne")
        nodKrai = Locale.Get("navigation.label.nod_krai")
        craftingTable = Locale.Get("navigation.label.crafting_table")
        abyss = Locale.Get("navigation.label.abyss")
        theater = Locale.Get("navigation.label.theater")
        stygian = Locale.Get("navigation.label.stygian")
        return [
            {"title": Locale.Get("navigation.section.lobbies"), "cols": 3, "items": [
                (teyvat, _Run(teyvat, lambda: _Teleportation().TeyvatVisit())),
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

    # Open the Python navigation menu (blocking) and teleport where the user picks.
    @classmethod
    def Show(cls) -> None:
        if not GuiBridge.IsConnected():
            Logger.Log("GUI host not connected; cannot open the navigation menu.", LogLevel.WARN)
            return
        if cls._showing:
            return
        cls._showing = True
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
            "sections": SectionsJson(cls.Sections()),
            "title": Locale.Get("gui.navigation.title"),
            "heading": Locale.Get("gui.navigation.heading"),
            "help": False,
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
