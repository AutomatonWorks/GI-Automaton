import uuid
import winreg

import pytest

from gi_automaton.login.AccountCheck import AccountCheck


@pytest.fixture
def prefs(monkeypatch):
    path = rf"Software\AutomatonTests-{uuid.uuid4().hex}"
    monkeypatch.setattr(AccountCheck, "PREFS_KEY", path)
    yield path
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)


@pytest.mark.parametrize(("value", "uid"), [(b"700000001\0", "700000001"), (b"1800000001\0", "1800000001"),
                                            (b"\0", None), (b"0\0", None)])
def test_TheRegistryTellsTheLastAccountWithoutATime(prefs, value, uid):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, prefs) as key:
        assert AccountCheck.GameLogin() is None
        winreg.SetValueEx(key, "__LastUid___h123", 0, winreg.REG_BINARY, value)
    login = AccountCheck.GameLogin()
    assert (login and (login.uid, login.at)) == (uid and (uid, None))


def test_AGameThatNeverRanTellsNothing(monkeypatch):
    monkeypatch.setattr(AccountCheck, "PREFS_KEY", rf"Software\AutomatonTests-{uuid.uuid4().hex}")
    assert AccountCheck.GameLogin() is None
