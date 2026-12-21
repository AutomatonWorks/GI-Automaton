from unittest.mock import Mock

import pytest

from automaton_commons import LibCommon
from gi_automaton.login import LoginManager as login

game = login.LoginManager


class FakeScreen:
    """Each popup shows once its opener was clicked often enough, and goes away when its button is clicked."""

    def __init__(self, monkeypatch, opener, popup, clicksToOpen=1):
        self.clicks = []
        self.opener = opener
        self.popup = popup
        self.clicksToOpen = clicksToOpen
        click = Mock(side_effect=lambda target, *args, **kwargs: self.clicks.append(target))
        monkeypatch.setattr(LibCommon, "Click", click)
        monkeypatch.setattr(login, "Click", click)

    def Track(self, monkeypatch, pixel, visible):
        monkeypatch.setattr(pixel, "ResolveClick", lambda timeout=1, variation=0: pixel)
        monkeypatch.setattr(pixel, "Wait", lambda *args, **kwargs: visible())

    def PopupShown(self):
        return (self.clicks.count(self.opener) >= self.clicksToOpen) and (self.popup not in self.clicks)


@pytest.mark.parametrize("popupName", ["SWITCH_CONFIRM", "OK_CLEAR_LOGIN"])
def test_switch_saved_account_confirms_the_popup_that_showed(monkeypatch, popupName):
    popup = getattr(game, popupName)
    other = game.OK_CLEAR_LOGIN if (popup is game.SWITCH_CONFIRM) else game.SWITCH_CONFIRM
    screen = FakeScreen(monkeypatch, game.LOGOUT_ICON, popup)
    def saved():
        return (popup in screen.clicks) and (game.ANOTHER_ACCOUNT not in screen.clicks)

    def form():
        return game.ANOTHER_ACCOUNT in screen.clicks

    screen.Track(monkeypatch, game.LOGOUT_ICON, lambda: True)
    screen.Track(monkeypatch, popup, lambda: screen.PopupShown() or saved())
    screen.Track(monkeypatch, other, lambda: False)
    screen.Track(monkeypatch, game.SWITCH_DIALOG_BACKGROUND, screen.PopupShown)
    screen.Track(monkeypatch, game.CLEAR_LOGIN_OPTIONS, screen.PopupShown)
    screen.Track(monkeypatch, game.SAVED_LOGIN_BOX, saved)
    screen.Track(monkeypatch, game.ANOTHER_ACCOUNT, saved)
    screen.Track(monkeypatch, game.LOGIN_CLOSE, form)
    screen.Track(monkeypatch, game.LOGIN_SOCIAL_ICON, form)

    game.SwitchSavedAccount()

    assert screen.clicks == [game.LOGOUT_ICON, popup, game.ANOTHER_ACCOUNT]


def test_email_focus_retries_until_the_gold_border_appears(monkeypatch):
    screen = FakeScreen(monkeypatch, game.EMAIL_FIELD, None)
    screen.Track(monkeypatch, game.LOGIN_CLOSE, lambda: True)
    screen.Track(monkeypatch, game.LOGIN_SOCIAL_ICON, lambda: True)
    screen.Track(monkeypatch, game.EMAIL_FIELD, lambda: True)
    screen.Track(monkeypatch, game.EMAIL_FOCUSED, lambda: screen.clicks.count(game.EMAIL_FIELD) >= 2)

    game.FocusEmailField()

    assert screen.clicks == [game.EMAIL_HEADER, game.EMAIL_FIELD, game.EMAIL_FIELD]


def test_password_focus_clicks_the_field_when_tab_misses(monkeypatch):
    screen = FakeScreen(monkeypatch, game.PASSWORD_FIELD, None)
    tab = Mock()
    monkeypatch.setattr("automaton_commons.utils.login.LoginCore.SendKey", tab)
    screen.Track(monkeypatch, game.LOGIN_CLOSE, lambda: True)
    screen.Track(monkeypatch, game.LOGIN_SOCIAL_ICON, lambda: True)
    screen.Track(monkeypatch, game.PASSWORD_FIELD, lambda: True)
    screen.Track(monkeypatch, game.PASSWORD_FOCUSED, lambda: game.PASSWORD_FIELD in screen.clicks)

    game.FocusPasswordField()

    tab.assert_called_once_with("Tab")
    assert screen.clicks == [game.PASSWORD_FIELD]


def test_switch_waits_for_the_second_confirmation_before_the_email_form(monkeypatch):
    screen = FakeScreen(monkeypatch, game.LOGOUT_ICON, game.SWITCH_CONFIRM)

    def clearDialogShown():
        return (game.SWITCH_CONFIRM in screen.clicks) and (game.OK_CLEAR_LOGIN not in screen.clicks)

    screen.Track(monkeypatch, game.LOGOUT_ICON, lambda: True)
    screen.Track(monkeypatch, game.SWITCH_DIALOG_BACKGROUND, screen.PopupShown)
    screen.Track(monkeypatch, game.SWITCH_CONFIRM, screen.PopupShown)
    screen.Track(monkeypatch, game.CLEAR_LOGIN_OPTIONS, clearDialogShown)
    screen.Track(monkeypatch, game.OK_CLEAR_LOGIN, clearDialogShown)
    screen.Track(monkeypatch, game.SAVED_LOGIN_BOX, lambda: False)
    screen.Track(monkeypatch, game.LOGIN_CLOSE, lambda: game.OK_CLEAR_LOGIN in screen.clicks)
    screen.Track(monkeypatch, game.LOGIN_SOCIAL_ICON, lambda: game.OK_CLEAR_LOGIN in screen.clicks)

    game.SwitchSavedAccount()

    assert screen.clicks == [game.LOGOUT_ICON, game.SWITCH_CONFIRM, game.OK_CLEAR_LOGIN]


@pytest.mark.parametrize("clicksToOpen", [1, 2])
def test_leave_to_login_screen_confirms_the_exit_once_it_shows(monkeypatch, clicksToOpen):
    exitButton = game.Logout.EXIT_BUTTON
    exitConfirm = game.Logout.EXIT_CONFIRM
    screen = FakeScreen(monkeypatch, exitButton, exitConfirm, clicksToOpen)
    monkeypatch.setattr(login, "SendKeyUntil", Mock(return_value=True))
    screen.Track(monkeypatch, exitButton, lambda: True)
    screen.Track(monkeypatch, exitConfirm, screen.PopupShown)
    screen.Track(monkeypatch, game.LOGIN_CLOSE, lambda: False)
    screen.Track(monkeypatch, game.SAVED_LOGIN_BOX, lambda: False)
    screen.Track(monkeypatch, game.CLEAR_LOGIN_OPTIONS, lambda: False)
    screen.Track(monkeypatch, game.SWITCH_DIALOG_BACKGROUND, lambda: False)
    screen.Track(monkeypatch, game.LOGOUT_ICON, lambda: exitConfirm in screen.clicks)

    game.LeaveToLoginScreen()

    assert screen.clicks == ([exitButton] * clicksToOpen) + [exitConfirm]
