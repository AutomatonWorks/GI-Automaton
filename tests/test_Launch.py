import pytest
from Fakes import (
    FAKE_OPTIONS,
    FAKE_TEAMS,
    FakeConfig,
)

from automaton_gui.screens.IniFile import IniApply
from automaton_gui.screens.Launch import (
    LaunchGUI,
    OpenLaunchGui,
)


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def test_ButtonGridMatchesOptions(qapp):
    window = LaunchGUI(FAKE_OPTIONS)
    assert len(window._buttons) == len(FAKE_OPTIONS)
    assert [b.text() for b in window._buttons] == [o.label for o in FAKE_OPTIONS]
    assert window._buttons[0].toolTip() == FAKE_OPTIONS[0].tip


def test_DoubleClickSelectsMode(qapp):
    picked = []
    window = LaunchGUI(FAKE_OPTIONS, onSelect=picked.append)
    window._buttons[3].click()
    assert picked == [FAKE_OPTIONS[3].id]


def test_TeamPreselectAndChange(qapp):
    changed = []
    window = LaunchGUI(
        FAKE_OPTIONS,
        FAKE_TEAMS,
        currentTeam=2,
        onTeamChange=changed.append,
    )
    assert window._teamCombo is not None
    assert window._teamCombo.currentData() == 2
    window._teamCombo.setCurrentIndex(2)
    assert changed == [FAKE_TEAMS[2].id]


def test_NoTeamDropdownWhenEmpty(qapp):
    window = LaunchGUI(FAKE_OPTIONS)
    assert window._teamCombo is None


def test_OpenLaunchGuiRepliesSelected(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window._buttons[3].click()
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[3].id})]


def test_DismissRepliesCancelled(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window.close()
    assert reply.replies == [("cancelled", {})]


def test_SelectThenCloseDoesNotCancel(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window._buttons[0].click()
    window.close()
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[0].id})]


@pytest.mark.parametrize("changeTo", [None, 2])
def test_ReplyCarriesTheTeam(qapp, changeTo):
    reply = FakeReply()
    window = OpenLaunchGui(
        reply,
        options=FAKE_OPTIONS,
        teams=FAKE_TEAMS,
        currentTeam=FAKE_TEAMS[1 if changeTo is None else 0].id,
    )
    if changeTo is not None:
        window._teamCombo.setCurrentIndex(changeTo)
    window._buttons[0].click()
    expected = FAKE_TEAMS[1 if changeTo is None else changeTo].id
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[0].id, "team": expected})]


def test_AccountRowHasNoStagePickerWithoutPresetKeys(qapp, tmp_path):
    conf = tmp_path / "g.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accounts = tmp_path / "Accounts.ini"
    IniApply(accounts, {("Account0", "mail"): "[EMAIL]", ("Account1", "mail"): "[EMAIL]"})
    window = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf), accountsFile=str(accounts)))
    assert window._accountCombo.count() == 2
    assert window._presetButton is None
    assert window._skipCheck is None
    window._accountCombo.setCurrentIndex(1)
    assert window._accountCombo.currentData() == "Account1"
