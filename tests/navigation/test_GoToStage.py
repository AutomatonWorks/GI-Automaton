"""The dev button "Stage select": resin first, then the stage picker, then the teleport to what was picked."""

from types import SimpleNamespace

import pytest

import gi_automaton.movement.WorldMovement as WorldMovementModule
import gi_automaton.suites.MacroSuites as MacroSuitesModule
from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.types import StageDatabaseCore
from gi_automaton.Constants import DomainOptions
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.suites.MacroSuites import MacroSuites
from gi_automaton.teleport.Teleportation import Teleportation
from gi_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.ui_navigation.DomainList import DomainList
from gi_automaton.ui_navigation.Handbook import Handbook


@pytest.fixture
def done(monkeypatch):
    """The steps taken, with the resin read as (53, unread)."""
    steps = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageDatabaseCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(MacroSuitesModule.Locale, "Get", lambda key: Lang_en.STRINGS[key])
    monkeypatch.setattr(MacroSuitesModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: steps.append("back"))
    monkeypatch.setattr(Handbook, "OpenOnDomains", lambda: steps.append("domains"))
    monkeypatch.setattr(Handbook, "ReadResinBar", lambda: (53, None))
    monkeypatch.setattr(DomainList, "OpenOnMap",
                        lambda option, name, otherNames: steps.append((option, name, name in otherNames, len(otherNames))))
    return steps


def _Pick(monkeypatch, steps, typeID=StageType.ARTIFACTS, stageID=2, isConfirmed=True):
    def RunStageSelect():
        gameState = State.GetInstance()
        steps.append(("picker", gameState.GetOcrResin(), gameState.GetCondensedResin()))
        gameState.SetStageTypeID(typeID)
        gameState.SetStageID(stageID)
        return isConfirmed

    monkeypatch.setattr(StageSelectCore, "RunStageSelect", RunStageSelect)


PICKER = ("picker", 53, None)


@pytest.mark.parametrize(("typeID", "stageID", "target"), [
    (StageType.ARTIFACTS, 2, (DomainOptions.ARTIFACTS, "Midsummer Courtyard", False, 22)),
    (StageType.WEAPON_MATERIALS, 5, (DomainOptions.WEAPON_MATERIALS, "Hidden Palace of Lianshan Formula", False, 7)),
    (StageType.TALENT_MATERIALS, 1, (DomainOptions.TALENT_MATERIALS, "Forsaken Rift", False, 7)),
    (StageType.TROUNCE_DOMAINS, 9, (DomainOptions.TROUNCE_DOMAIN, "The Realm of Beginnings", False, 13)),
])
def test_ThePickedDomainIsTeleportedTo(monkeypatch, done, typeID, stageID, target):
    _Pick(monkeypatch, done, typeID, stageID)
    monkeypatch.setattr(Teleportation, "_ArriveFromPanel", lambda: done.append("teleport") or True)
    monkeypatch.setattr(WorldMovement, "WalkToPrompt", lambda: done.append("walk") or True)
    MacroSuites.GoToStage()
    assert done == ["domains", PICKER, "domains", target, "teleport", "walk"]


def test_AClosedPickerGoesBackToTheGame(monkeypatch, done):
    _Pick(monkeypatch, done, isConfirmed=False)
    MacroSuites.GoToStage()
    assert done == ["domains", PICKER, "back"]


def test_AnUnreachedDomainIsAnError(monkeypatch, done):
    _Pick(monkeypatch, done)
    monkeypatch.setattr(Teleportation, "_ArriveFromPanel", lambda: False)
    with pytest.raises(RuntimeError, match="Midsummer Courtyard"):
        MacroSuites.GoToStage()


def test_ADoorWithoutPromptIsAnError(monkeypatch, done):
    _Pick(monkeypatch, done)
    monkeypatch.setattr(Teleportation, "_ArriveFromPanel", lambda: True)
    monkeypatch.setattr(WorldMovement, "WalkToPrompt", lambda: False)
    with pytest.raises(RuntimeError, match="Midsummer Courtyard"):
        MacroSuites.GoToStage()


@pytest.mark.parametrize("shows", [True, False])
def test_ForwardIsReleasedWithAndWithoutPrompt(monkeypatch, shows):
    keys = []
    monkeypatch.setattr(WorldMovementModule, "Key", SimpleNamespace(MoveForward="w"))
    monkeypatch.setattr(WorldMovementModule, "Send", keys.append)
    monkeypatch.setattr(WorldMovementModule, "IsInScreen", lambda *args: shows)
    monkeypatch.setattr(WorldMovementModule.Logger, "Log", lambda *args: None)
    assert WorldMovement.WalkToPrompt() is shows
    assert [key.split()[-1] for key in keys] == ["down}", "up}"]
