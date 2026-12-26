import os

import pytest

from gi_automaton.login.AccountCheck import AccountCheck


@pytest.mark.parametrize(("text", "uid"), [("700000001\r\n", "700000001"), ("", None), ("none", None)])
def test_TheUidFileTellsTheLastAccount(tmp_path, monkeypatch, text, uid):
    path = tmp_path / "UidInfo.txt"
    monkeypatch.setattr(AccountCheck, "UID_FILE", str(path))
    assert AccountCheck.GameLogin() is None
    path.write_bytes(text.encode())
    os.utime(path, (200, 200))
    login = AccountCheck.GameLogin()
    assert (login and (login.uid, login.at)) == (uid and (uid, 200))
