from automaton_commons.LibCommon import MoveCameraY, SendKey, TestClick
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, OpenByKey
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import DomainOptions, Nation
from gi_automaton.movement.artifacts.SumeruDesertPyramid import SumeruDesertPyramid
from gi_automaton.movement.dailies.KathMovement import KathMovement
from gi_automaton.movement.Legs import Legs
from gi_automaton.suites.MacroSuites import MacroSuites
from gi_automaton.teleport.Teleportation import Teleportation
from gi_automaton.types.State import State
from gi_automaton.ui_navigation.DomainList import DomainList
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Handbook import Handbook
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep

# =======================================
# What the HOTKEY calls
# =======================================


def TestFunction():
    pass


def TestKathNations(nations=(
    Nation.MONDSTADT, Nation.INAZUMA,
    Nation.FONTAINE, Nation.NATLAN, Nation.NOD_KRAI, Nation.SNEZHNAYA
)):
    BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
    for target in nations:
        teleported = Teleportation.ToNation(target)
        hasRoute = Legs.Has(target, Legs.START, "Kath")
        reached = teleported and hasRoute and KathMovement.WalkToKath(target)
        Logger.Log(f"Kath test, nation {target}: teleported={teleported} route={hasRoute} reached={reached}", LogLevel.INFO)
        Sleep(1500)


def TestFirstArtifactSpotClaim():
    SumeruDesertPyramid.Teleport()

    # getting up to the right row of artifacts
    if IsInScreen(Game.UI.IN_GAME, 20000):
        Sleep(2000)
        SendKey("w", 8400)
        Sleep(500)
        SendKey("d", 2950)
        Sleep(1000)
        MoveCameraY(2000)
        MoveCameraY(2000)
        Sleep(1000)
        SendKey("t", 50)
        Sleep(3000)
        MoveCameraY(-2000)
        Sleep(2000)


# Tests the position of every Nation in the Map Menu
def TestClickOnNation():
    Logger.Log("11", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.MONDSTADT)
    Logger.Log("12", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.LIYUE)
    Logger.Log("21", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.INAZUMA)
    Logger.Log("22", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.SUMERU)
    Logger.Log("31", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.FONTAINE)
    Logger.Log("32", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.NATLAN)
    Logger.Log("41", LogLevel.DEBUG)
    MapNavigation.ClickOnMapMenuOption(Nation.NOD_KRAI)


def TestClickOnHandbookTab():
    OpenByKey(Key.Handbook, Handbook.CLOSE_BUTTON, Game.UI.IN_GAME, 5000, 50, 20000, 0, 10)
    Handbook.ClickOnExperienceTab()
    Sleep(1000)
    Handbook.ClickOnCommissionsTab()
    Sleep(1000)
    Handbook.ClickOnDomainsTab()
    Sleep(1000)
    Handbook.ClickOnEnemiesTab()
    Sleep(1000)
    Handbook.ClickOnGuideTab()
    Sleep(1000)
    Handbook.ClickOnEmbattleTab()


def TestReadResin():
    MacroSuites.ReadResin()
    gameState = State.GetInstance()
    Logger.Log(f"Resin test: original={gameState.GetOcrResin()} condensed={gameState.GetCondensedResin()}", LogLevel.INFO)


# Opens the map at a domain of every kind and only hovers over Teleport
def TestOpenDomainOnMap():
    for option, name in (
        (DomainOptions.ARTIFACTS, "Midsummer Courtyard"),
        (DomainOptions.WEAPON_MATERIALS, "Hidden Palace of Lianshan Formula"),
        (DomainOptions.TALENT_MATERIALS, "Forsaken Rift"),
        (DomainOptions.TROUNCE_DOMAIN, "The Realm of Beginnings"),
    ):
        Handbook.OpenOnDomains()
        DomainList.OpenOnMap(option, name)
        TestClick(MapNavigation.Teleport.CONFIRM)
        Sleep(1000)
        # The first Esc closes the panel, the second one the map, which takes 1.5 s
        BackToScreen(Handbook.CLOSE_BUTTON, 5, 2000, 300, variation=Handbook.VARIATION)


def TestClickOnDomainOptions():
    OpenByKey(Key.Handbook, Handbook.CLOSE_BUTTON, Game.UI.IN_GAME, 5000, 50, 20000, 0, 10)
    Handbook.ClickOnDomainsTab()
    for option in range(DomainOptions.TRAINING_GUIDE, DomainOptions.ENVISAGED_ECHOES + 1):
        Handbook.ClickOnDomainOption(option)
        Sleep(500)
