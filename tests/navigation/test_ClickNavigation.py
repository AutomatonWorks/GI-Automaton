from gi_automaton.dailies import BattlePass as BattlePassModule
from gi_automaton.dailies import Mail as MailModule
from gi_automaton.teleport import Teleportation as TeleportationModule
from gi_automaton.ui_navigation import MapNavigation as MapNavigationModule

Mail = MailModule.Mail
BattlePass = BattlePassModule.BattlePass
Teleportation = TeleportationModule.Teleportation
MapNavigation = MapNavigationModule.MapNavigation


def _Recorder(calls, name, result=True):
    def record(*args, **kwargs):
        calls.append((name, args, kwargs))
        return result
    return record


def _QuietOverlay(monkeypatch, module):
    monkeypatch.setattr(module.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(module.Locale, "Get", lambda key: key)
    monkeypatch.setattr(module.Logger, "Log", lambda *args: None)
    monkeypatch.setattr(module.GlobalReport, "AddItem", lambda *args: None)


def test_MailOpensTheMailboxThenClaimsOnceTheButtonShows(monkeypatch):
    calls = []
    _QuietOverlay(monkeypatch, MailModule)
    monkeypatch.setattr(Mail, "_CheckMail", classmethod(lambda cls: True))
    monkeypatch.setattr(MailModule, "ClickUntil", _Recorder(calls, "until"))
    monkeypatch.setattr(MailModule, "Click", _Recorder(calls, "click"))
    monkeypatch.setattr(MailModule, "BackToScreen", _Recorder(calls, "back"))

    Mail.ClaimAllMail()

    assert [call[0] for call in calls] == ["until", "click", "back"]
    assert calls[0][1][:2] == (Mail.MAIL_EX, Mail.CLAIM_ALL)
    assert calls[1][1][0] is Mail.CLAIM_ALL


def test_MailSkipsTheClaimWhenTheButtonNeverShows(monkeypatch):
    calls = []
    _QuietOverlay(monkeypatch, MailModule)
    monkeypatch.setattr(Mail, "_CheckMail", classmethod(lambda cls: True))
    monkeypatch.setattr(Mail.MAIL_EX, "Wait", lambda *args: True)
    monkeypatch.setattr(MailModule, "ClickUntil", _Recorder(calls, "until", False))
    monkeypatch.setattr(MailModule, "Click", _Recorder(calls, "click"))
    monkeypatch.setattr(MailModule, "BackToScreen", _Recorder(calls, "back"))

    Mail.ClaimAllMail()

    assert [call[0] for call in calls] == ["until", "back"]


def test_MailDoesNotLookForTheEntryWhenThePaimonMenuNeverOpens(monkeypatch):
    class Lit:
        def Wait(self, *args):
            return True

    _QuietOverlay(monkeypatch, MailModule)
    monkeypatch.setattr(MailModule, "IsInScreen", lambda pixels, delay: True)
    monkeypatch.setattr(MailModule.Game.UI, "PAIMON_ICON_EX", Lit())
    monkeypatch.setattr(MailModule, "SendKeyUntil", lambda *args: False)
    monkeypatch.setattr(Mail, "MAIL_EX", None)

    assert Mail._CheckMail() is False


def test_ClaimAllWaitsForTheRedDotToClearInsteadOfSleeping(monkeypatch):
    calls = []
    _QuietOverlay(monkeypatch, BattlePassModule)
    monkeypatch.setattr(BattlePassModule, "SendKey", _Recorder(calls, "key"))
    monkeypatch.setattr(BattlePassModule, "WaitGone", _Recorder(calls, "gone"))
    monkeypatch.setattr(BattlePassModule, "Sleep", _Recorder(calls, "sleep"))

    BattlePass._ClaimLevelRewards()

    assert [call[0] for call in calls] == ["key", "gone"]
    assert calls[1][1][0] is BattlePass.GNOSTIC_EX


def test_TeleportToConfirmsUntilTheButtonGoes(monkeypatch):
    calls = []
    monkeypatch.setattr(MapNavigationModule, "Click", _Recorder(calls, "click"))
    monkeypatch.setattr(MapNavigationModule, "ClickWhile", _Recorder(calls, "while"))
    monkeypatch.setattr(MapNavigation, "TpPossible", classmethod(lambda cls, delay=0: True))

    MapNavigation.TeleportTo([10, 20])

    assert [call[0] for call in calls] == ["click", "while"]
    assert calls[1][1] == (MapNavigation.Teleport.CONFIRM, MapNavigation.Teleport.CONFIRM)


def test_PillClickWaitsForThePanelAndAMissSkipsTheTeleport(monkeypatch):
    calls = []
    monkeypatch.setattr(TeleportationModule, "ClickUntil", _Recorder(calls, "until", False))
    monkeypatch.setattr(Teleportation, "_OpenTeyvatMap", staticmethod(lambda: None))
    monkeypatch.setattr(Teleportation, "_TeleportFromPanel", staticmethod(_Recorder(calls, "panel")))

    Teleportation.ToSpiralAbyss()

    assert [call[0] for call in calls] == ["until"]
    assert calls[0][1][:2] == (MapNavigation.ABYSS_PILL, MapNavigation.Teleport.CONFIRM)


def test_AWaypointInAListIsClickedAgainWhenItsPanelStaysAway(monkeypatch):
    calls = []
    shown = iter([False, True])
    monkeypatch.setattr(TeleportationModule.Logger, "Log", lambda *args: None)
    monkeypatch.setattr(TeleportationModule, "Click", calls.append)
    monkeypatch.setattr(TeleportationModule, "ZoomIn", lambda _amount: calls.append("zoom"))
    monkeypatch.setattr(TeleportationModule, "IsInScreen", lambda *args: next(shown))

    assert Teleportation._ClickWaypointInList("waypoint")
    clicks = ["waypoint", MapNavigation.Teleport.FIRST_OPTION]
    assert calls == [*clicks, "zoom", *clicks]
