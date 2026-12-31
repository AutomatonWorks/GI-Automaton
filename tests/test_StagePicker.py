"""The stage picker's data and hooks: tables, open days, trounce claims, and what a pick leaves in the state."""

from pathlib import Path

import pytest
from PySide6.QtGui import QPixmap

import gi_automaton
import gi_automaton.gui.StageSelectLogic as StageSelectLogicModule
import gi_automaton.utils.calendar.DomainDays as DomainDaysModule
from automaton_commons.i18n.Locale import Locale
from automaton_commons.types import StageDatabaseCore
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_gui.screens.stages.StageAmountPanel import SpritePieces
from gi_automaton.gui.StageSelectLogic import StageSelectHooks
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTables import TROUNCE_DOMAINS
from gi_automaton.types.StageTeams import CURRENT_TEAM, HIGHEST_TEAM, StageTeams
from gi_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.utils.calendar.DomainDays import DomainDays
from gi_automaton.utils.locks.Lock import Lock

IMAGES = Path(gi_automaton.__file__).parent / ".img"
COUNTS = {StageType.ARTIFACTS: 23, StageType.WEAPON_MATERIALS: 24, StageType.TALENT_MATERIALS: 24,
          StageType.TROUNCE_DOMAINS: 14}
MONDAY, SUNDAY = 0, 6


@pytest.fixture
def claimed(monkeypatch):
    """The locks held; no test here reads the real files."""
    held = set()
    monkeypatch.setattr(Locale, "Get", staticmethod(lambda key: Lang_en.STRINGS[key]))
    monkeypatch.setattr(Lock, "LockedOf", classmethod(lambda cls, ids, summary="": [id_ for id_ in ids if id_ in held]))
    monkeypatch.setattr(StageDatabaseCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(AccountSettings, "Read", staticmethod(lambda key, default="", account="": default))
    return held


@pytest.fixture
def stageDB(claimed):
    return StageDatabase()


def _Today(monkeypatch, day):
    monkeypatch.setattr(DomainDays, "Today", staticmethod(lambda: day))


# ---- tables ----
def test_EveryStageHasItsArt(stageDB):
    assert {typeID: stageDB.CountByTypeID(typeID) for typeID in COUNTS} == COUNTS
    missing = [stage.image for typeID in COUNTS for stage in stageDB.GetByTypeID(typeID).values()
               if not (IMAGES / f"{stage.image}.png").is_file()]
    assert missing == []


def test_TheArtSplitsIntoItsIconsOnly(qapp, stageDB):
    wrong = {}
    for typeID in COUNTS:
        icons = 2 if typeID == StageType.ARTIFACTS else 1
        for stage in stageDB.GetByTypeID(typeID).values():
            pieces = SpritePieces(QPixmap(str(IMAGES / f"{stage.image}.png")))
            if len(pieces) != icons:
                wrong[stage.image] = len(pieces)
    assert wrong == {}


def test_ArtifactsAreListedNewestFirst(stageDB):
    names = stageDB.GetAllNamesByTypeID(StageType.ARTIFACTS)
    assert names[0] == stageDB.GetNameByID(StageType.ARTIFACTS, 23)
    assert names[-1] == stageDB.GetNameByID(StageType.ARTIFACTS, 1)


def test_TheOtherDomainsLeaveOutTheOwn(stageDB):
    others = stageDB.GetOtherDomains(StageType.WEAPON_MATERIALS, 2)
    assert len(others) == 7
    assert stageDB.GetDomain(StageType.WEAPON_MATERIALS, 2) == "Cecilia Garden"
    assert "Cecilia Garden" not in others


# ---- open days ----
# 2026-12-28 is a Monday
@pytest.mark.parametrize(("serverNow", "day"), [
    ("20261228035959", SUNDAY), ("20261228040000", MONDAY), ("20261229030000", MONDAY), ("20261227120000", SUNDAY),
])
def test_TheDayStartsAtTheServerReset(monkeypatch, serverNow, day):
    monkeypatch.setattr(DomainDaysModule.ServerTime, "ToServer", lambda stamp, account="": serverNow)
    assert DomainDays.Today() == day


def test_SundayOpensEverySeries(monkeypatch):
    _Today(monkeypatch, SUNDAY)
    assert all(DomainDays.IsOpen(rotation) for rotation in range(3))
    _Today(monkeypatch, 4)
    assert [DomainDays.IsOpen(rotation) for rotation in range(3)] == [False, True, False]


def test_AClosedStageSaysWhenItOpens(monkeypatch, stageDB):
    _Today(monkeypatch, MONDAY)
    stages = stageDB.GetByTypeID(StageType.TALENT_MATERIALS)
    assert stageDB.ExtraJson(stages[1]) == {"status": "Today", "label": "Freedom"}
    assert stageDB.ExtraJson(stages[2]) == {"unavailable": "Only open on Tue, Fri, Sun",
                                            "label": "Resistance (Tue/Fri/Sun)"}


# ---- trounce claims ----
@pytest.mark.parametrize(("claims", "cost", "note"), [
    (0, 30, "3 of 3 left at 30 resin"), (2, 30, "1 of 3 left at 30 resin"), (3, 60, ""), (5, 60, ""),
])
def test_TheFirstThreeClaimsAreCheaper(claimed, stageDB, claims, cost, note):
    claimed.update(Lock.BOSSES[:claims])
    trounce = StageType.TROUNCE_DOMAINS
    assert stageDB.GetEnergyRange(trounce) == [cost, cost]
    assert (stageDB.GetDefaultEnergy(trounce), stageDB.EnergyNote(trounce)) == (cost, note)
    assert stageDB.EnergyNote(StageType.ARTIFACTS) == ""


def test_AClaimedBossIsUnavailable(claimed, stageDB):
    claimed.add(Lock.BOSSES[3])
    stages = stageDB.GetByTypeID(StageType.TROUNCE_DOMAINS)
    assert stageDB.ExtraJson(stages[4]) == {"unavailable": "Already claimed this week", "status": "Claimed"}
    assert stageDB.ExtraJson(stages[5]) == {}


def test_OnePickerLogsTheClaimsOnce(claimed, stageDB, monkeypatch):
    _Today(monkeypatch, MONDAY)
    summaries = []
    monkeypatch.setattr(Lock, "LockedOf", classmethod(lambda cls, ids, summary="": summaries.append(summary) or []))
    stageDB.EnergyPayloadJson()
    for typeID in COUNTS:
        stageDB.EnergyTypeJson(typeID)
        for stage in stageDB.GetByTypeID(typeID).values():
            stageDB.ExtraJson(stage)
    assert [summary for summary in summaries if summary != ""] == ["Trounce claims"]


def test_EveryBossHasItsLockAndName():
    ids = [Lock.Boss(key) for key, _name, _domain in TROUNCE_DOMAINS]
    assert ids == list(Lock.BOSSES)
    assert [lockDef.id for lockDef in Lock.DEFINITIONS if lockDef.group == "Trounce"] == ids
    names = [Lang_en.STRINGS[f"gui.config_menu.lock_name.{id_}"] for id_ in ids]
    assert names == [name for _key, name, _domain in TROUNCE_DOMAINS]


# ---- picker flow ----
@pytest.fixture
def picker(monkeypatch, claimed):
    """StageSelectHooks with the confirmation answered by `answers`, and the details it showed."""
    monkeypatch.setattr(StageDatabase, "_instance", None)
    monkeypatch.setattr(StageTypeDatabase, "_instance", None)
    monkeypatch.setattr(StageSelectLogicModule, "SaveState", lambda: None)
    monkeypatch.setattr(StageSelectLogicModule.ImageLoader, "Get", lambda name: name)
    shown = []
    answers = [True]
    monkeypatch.setattr(StageSelectLogicModule.GuiBridge, "Confirm",
                        lambda *args: shown.append(args[-1]) or answers[0])
    return answers, shown


def _Read(resin, condensed):
    gameState = State.GetInstance()
    gameState.SetOcrResin(resin)
    gameState.SetCondensedResin(condensed)
    StageSelectHooks.BeforePick(False)
    return gameState


@pytest.mark.parametrize(("read", "resin", "condensed"), [((173, 2), 160, 2), ((None, None), 20, 0), ((7, 0), 0, 0)])
def test_ThePickerStartsAtWhatWasRead(picker, read, resin, condensed):
    gameState = _Read(*read)
    assert StageSelectHooks.DefaultAmount(StageType.ARTIFACTS) == resin
    assert gameState.GetCondensedRuns() == condensed
    extra = StageTypeDatabase.GetInstance().ExtraJson(StageTypeDatabase.GetInstance().GetById(StageType.ARTIFACTS))
    assert extra["runItem"]["count"] == condensed


def test_AConfirmedPickFillsTheState(monkeypatch, picker):
    monkeypatch.setattr(AccountSettings, "Read", staticmethod(lambda key, default="", account="": "1-23:3,2-1:99"))
    gameState = _Read(173, 2)
    StageSelectHooks.OnPicked({"itemCount": 1})
    assert StageSelectHooks.ProcessSelection(StageType.ARTIFACTS, 23, 110)
    assert (gameState.GetStageTypeID(), gameState.GetStageID(), gameState.GetTeamPreset()) == (1, 23, 3)
    assert (gameState.GetResin(), gameState.GetRuns(), gameState.GetCondensedRuns()) == (100, [40, 40, 20], 1)
    assert picker[1][0]["rows"][-1] == {"label": "Runs", "value": "4 (1 condensed, 40, 40, 20)"}


def test_OnlyCondensedLeavesNoResinRuns(picker):
    gameState = _Read(0, 3)
    StageSelectHooks.OnPicked({"itemCount": 3})
    assert StageSelectHooks.ProcessSelection(StageType.ARTIFACTS, 1, 0)
    assert (gameState.GetResin(), gameState.GetRuns(), gameState.GetCondensedRuns()) == (0, [], 3)


def test_ACancelledBossPutsTheResinBack(picker):
    picker[0][0] = False
    gameState = _Read(173, 0)
    assert not StageSelectHooks.ProcessSelection(StageType.TROUNCE_DOMAINS, 1, 30)
    assert gameState.GetRuns() == [30]
    assert StageSelectHooks.DefaultAmount(StageType.ARTIFACTS) == 160


def test_AStageWithoutATeamPlaysWithTheCurrentOne(monkeypatch, claimed):
    saved = f"1-1:{CURRENT_TEAM},1-2:{HIGHEST_TEAM},1-3:{HIGHEST_TEAM + 1},11-4:5"
    monkeypatch.setattr(AccountSettings, "Read", staticmethod(lambda key, default="", account="": saved))
    assert [StageTeams.TeamFor(1, stageID) for stageID in range(1, 5)] == [0, HIGHEST_TEAM, 0, 0]
