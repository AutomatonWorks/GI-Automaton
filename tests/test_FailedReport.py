"""A claim that could not be made is a failed item, which the report window draws in red."""

from types import SimpleNamespace

import pytest

from gi_automaton.dailies import BattlePass as BattlePassModule
from gi_automaton.dailies import CraftingBench as BenchModule
from gi_automaton.dailies import Mail as MailModule
from gi_automaton.dailies.BattlePass import BattlePass
from gi_automaton.dailies.Mail import Mail
from gi_automaton.i18n import Lang_en
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.reporting.Report import GlobalReport

NOT_SHOWN = "the game screen did not show up"
NOT_OPENED = "its screen did not open"


@pytest.fixture
def report(monkeypatch):
    GlobalReport.Clear()
    for module in (BattlePassModule, MailModule):
        monkeypatch.setattr(module, "IsInScreen", lambda *_args: True)
        monkeypatch.setattr(module, "BackToScreen", lambda *_args: True)
        monkeypatch.setattr(module, "SendKeyUntil", lambda *_args: True)
        monkeypatch.setattr(module.StatusOverlay, "Step", lambda *_args: None)
        monkeypatch.setattr(module.Locale, "Get", Lang_en.Lang_en.STRINGS.__getitem__)
        monkeypatch.setattr(module.Logger, "Log", lambda *_args: None)
    yield GlobalReport.message
    GlobalReport.Clear()


def _Failed(name, detail):
    return [{"status": "failed", "name": name, "detail": detail}]


@pytest.mark.parametrize(("module", "claim", "name"), [
    (BattlePassModule, BattlePass.ClaimBattlePass, "BattlePass"),
    (MailModule, Mail.ClaimAllMail, "Mail"),
])
def test_WithoutTheGameScreenAClaimFails(report, monkeypatch, module, claim, name):
    monkeypatch.setattr(module, "IsInScreen", lambda *_args: False)
    claim()
    assert report == _Failed(name, NOT_SHOWN)


def test_ABattlePassThatDoesNotOpenFails(report, monkeypatch):
    monkeypatch.setattr(Game, "BattlePassEXChecker", lambda: True)
    monkeypatch.setattr(BattlePassModule, "Key", SimpleNamespace(BattlePass="F4"))
    monkeypatch.setattr(BattlePassModule, "SendKeyUntil", lambda *_args: False)
    BattlePass.ClaimBattlePass()
    assert report == _Failed("BattlePass", NOT_OPENED)


@pytest.mark.parametrize("opens", [True, False])
def test_OnlyAMailboxThatNeverOpenedFails(report, monkeypatch, opens):
    clicked = []
    monkeypatch.setattr(Game.UI.PAIMON_ICON_EX, "Wait", lambda *_args: True)
    monkeypatch.setattr(Mail.MAIL_EX, "Wait", lambda *_args: not (clicked and opens))
    monkeypatch.setattr(MailModule, "ClickUntil", lambda *args, **_kwargs: bool(clicked.append(args)))
    Mail.ClaimAllMail()
    empty = [{"status": "nothing", "name": "Mail", "detail": "nothing to claim"}]
    assert report == (empty if opens else _Failed("Mail", NOT_OPENED))


def test_ClaimedMailIsDone(report, monkeypatch):
    monkeypatch.setattr(Mail, "_CheckMail", lambda: True)
    monkeypatch.setattr(MailModule, "ClickUntil", lambda *args, **kwargs: True)
    monkeypatch.setattr(MailModule, "Click", lambda *args: None)
    Mail.ClaimAllMail()
    assert report == [{"status": "done", "name": "Mail", "detail": ""}]
    assert GlobalReport.Dump() == "Report:\n[OK] Mail"


@pytest.mark.parametrize(("resin", "crafted", "status"), [
    (120, 2, "done"),
    (120, 0, "failed"),
    (20, 0, "nothing"),
])
def test_ResinDistinguishesAnUnconfirmedCraftFromNothingToCraft(report, monkeypatch, resin, crafted, status):
    readings = iter([resin, 1])
    monkeypatch.setattr(Game, "ReadNumber", lambda *args: next(readings))
    monkeypatch.setattr(BenchModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(BenchModule.Lock, "UpdateLock", lambda lock: None)
    monkeypatch.setattr(BenchModule.CraftingBench, "_CraftBatch", lambda count: crafted)
    BenchModule.CraftingBench.DoCraftingBench()
    detail = f"crafted {crafted} (resin {resin}, condensed 1/5)"
    assert report == [{"status": status, "name": "Resin", "detail": detail}]


@pytest.mark.parametrize(("nation", "walk", "status", "detail"), [
    (0, None, "nothing", "No crafting bench selected"),
    (1, False, "failed", "not reached"),
    (1, RuntimeError("no map"), "failed", "not reached"),
])
def test_CondensingBeforeTheEndNamesWhatStoppedIt(report, monkeypatch, nation, walk, status, detail):
    def Walk(_nation):
        if isinstance(walk, Exception):
            raise walk
        return walk

    monkeypatch.setattr(BenchModule.DailyNation, "Configured", lambda _place: nation)
    monkeypatch.setattr(BenchModule.CraftingBenchMovement, "ToNationCraftingBench", Walk)
    monkeypatch.setattr(BenchModule, "BackToScreen", lambda *args: True)
    BenchModule.CraftingBench.CondenseBeforeEnd()
    assert report == [{"status": status, "name": "Resin", "detail": detail}]
