from types import SimpleNamespace

import pytest

from gi_automaton.Constants import Nation
from gi_automaton.dailies import Katherine as KatherineModule
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.movement import WorldMovement as WorldMovementModule
from gi_automaton.movement.Legs import Legs
from gi_automaton.teleport.Anchor import Anchor
from gi_automaton.teleport.Teleportation import Teleportation
from gi_automaton.types import DailyNation as DailyNationModule
from gi_automaton.ui_navigation.Bag import Bag

Katherine = KatherineModule.Katherine
DailyNation = DailyNationModule.DailyNation
WorldMovement = WorldMovementModule.WorldMovement


def test_TheTrainIsAStopForTheBenchAndKatheryne():
    assert Legs.Has(Nation.TRAIN, Legs.START, "CraftingBench")
    assert Legs.Has(Nation.TRAIN, Legs.START, "Kath")
    assert Legs.Has(Nation.TRAIN, "CraftingBench", "Kath")


@pytest.mark.parametrize("place", ["CraftingBench", "Kath"])
def test_TheTrainCanBeChosen(monkeypatch, place):
    monkeypatch.setattr(DailyNationModule, "Locale", SimpleNamespace(Get=lambda key: Lang_en.STRINGS.get(key, key)))
    assert [Nation.TRAIN, "Train"] in DailyNation.Choices(place)


def test_TheTrainIsNotLookedForAmongTheNations(monkeypatch):
    monkeypatch.setattr(Teleportation, "ToTrain", staticmethod(lambda: "train"))
    monkeypatch.setattr(Teleportation, "ToNation", staticmethod(lambda _nation: "nation"))
    assert Anchor.Teleport(Nation.TRAIN) == "train"
    assert Anchor.Teleport(Nation.SNEZHNAYA) == "nation"


@pytest.mark.parametrize(("showsAfter", "reached", "steps"), [(0, True, 0), (3, True, 3), (6, True, 6), (7, False, 6)])
def test_StepsStopAtThePrompt(monkeypatch, showsAfter, reached, steps):
    done = []
    monkeypatch.setattr(WorldMovementModule, "SendKey", lambda *_args: done.append("step"))
    monkeypatch.setattr(WorldMovementModule, "Sleep", lambda _ms: None)
    monkeypatch.setattr(WorldMovementModule.Logger, "Log", lambda *_args: None)
    prompt = SimpleNamespace(Wait=lambda *_args: len(done) >= showsAfter)
    assert WorldMovement.StepUntilPrompt("d", prompt, 6) is reached
    assert len(done) == steps


# The HUD goes at the given look, one look every 1.5 s
@pytest.mark.parametrize(("goneAtLook", "promptStays", "opened", "presses"), [
    (1, True, True, 1), (3, True, True, 3), (3, False, True, 1), (99, True, False, 3), (99, False, False, 1),
])
def test_TheInteractKeyIsOnlyPressedAgainWhileThePromptIsThere(monkeypatch, goneAtLook, promptStays, opened, presses):
    done, looks = [], []

    def Gone(*_args):
        looks.append(1)
        return len(looks) >= goneAtLook

    monkeypatch.setattr(WorldMovementModule, "Key", SimpleNamespace(Interact="f"))
    monkeypatch.setattr(WorldMovementModule, "SendKey", done.append)
    monkeypatch.setattr(WorldMovementModule, "WaitGone", Gone)
    monkeypatch.setattr(WorldMovementModule, "TickCount", lambda: len(looks) * 1500)
    monkeypatch.setattr(WorldMovementModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(Bag, "DIALOGUE_BOX", SimpleNamespace(Wait=lambda *_args: promptStays or (not done)))
    assert WorldMovement.Interact() is opened
    assert done == ["f"] * presses


@pytest.mark.parametrize("answers", [True, False])
def test_KatheryneOpensOnlyWhenSheAnswers(monkeypatch, answers):
    monkeypatch.setattr(KatherineModule, "Locale", SimpleNamespace(Get=str))
    monkeypatch.setattr(KatherineModule, "Sleep", lambda _ms: None)
    monkeypatch.setattr(KatherineModule.WorldMovement, "Interact", classmethod(lambda _cls: answers))
    monkeypatch.setattr(KatherineModule.Logger, "Log", lambda *_args: None)
    monkeypatch.setattr(KatherineModule.StatusOverlay, "Step", lambda *_args: None)
    monkeypatch.setattr(Katherine.Menu, "OPTIONS", SimpleNamespace(Wait=lambda *_args: True))
    assert Katherine.OpenKath() is answers
