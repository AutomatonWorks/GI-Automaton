from Fakes import FAKE_DAILIES_AREAS, BuildAccountManagerPreview

from automaton_gui.screens.AccountManager import (
    ACCOUNTS_TITLE,
    MAX_ACCOUNTS,
    AccountManagerGUI,
)
from automaton_gui.screens.AccountManager import (
    AccountManagerEditor as _AccountManagerEditor,
)
from automaton_gui.screens.AccountsFile import DisplayAccountName, ExistingAccounts
from automaton_gui.screens.IniFile import DeleteSection, IniApply, IniRead


def AccountManagerEditor(file, **kw):
    kw.setdefault("dailiesAreas", FAKE_DAILIES_AREAS)
    return _AccountManagerEditor(file, **kw)


def _AccountsFile(tmp_path, sections):
    """Write an accounts ini with {section: {key: val}} and return its path."""
    f = tmp_path / "Accounts.ini"
    updates = {}
    for section, keys in sections.items():
        for key, val in keys.items():
            updates[(section, key)] = val
    IniApply(f, updates)
    return f


# ---- account detection -------------------------------------------------------
def test_Account0AlwaysPresentOnEmptyFile(qapp, tmp_path):
    editor = AccountManagerEditor(tmp_path / "missing.ini")
    assert editor._AccountSections() == ["Account0"]


def test_ExistingAccountsDetectedAndAccount0Inserted(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account2": {"mail": "[EMAIL]"}})
    assert ExistingAccounts(f) == ["Account2"]
    editor = AccountManagerEditor(f)
    # Account0 (no mail) is prepended so one account always exists
    assert editor._AccountSections() == ["Account0", "Account2"]


def test_AccountOrderIsNumeric(qapp, tmp_path):
    f = _AccountsFile(
        tmp_path,
        {"Account0": {"mail": "a"}, "Account3": {"mail": "d"}, "Account1": {"mail": "b"}},
    )
    assert ExistingAccounts(f) == ["Account0", "Account1", "Account3"]


# ---- account dropdown ----------------------------------------------------------
def _Pick(editor, section):
    combo = editor._accountCombo
    combo.setCurrentIndex(combo.findData(section))


def _AccountsInDropdown(editor):
    combo = editor._accountCombo
    return [combo.itemData(i) for i in range(combo.count())]


def test_SelectedAccountIsTheOnlyOneLoaded(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "a"}, "Account2": {"mail": "c"}})
    editor = AccountManagerEditor(f, selected="Account2")
    assert _AccountsInDropdown(editor) == ["Account0", "Account2"]
    assert editor._accountCombo.currentData() == "Account2"
    assert all(name.startswith("Account2.") for name in editor._controls)


# ---- field load --------------------------------------------------------------
def test_LoginServerAndNationsAreTheAccountFields(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]"}})
    editor = AccountManagerEditor(f)
    assert list(editor._controls) == [
        "Account0.AccountName",
        "Account0.mail",
        "Account0.Server",
        "Account0.passwd",
        "Account0.CraftingBenchNation",
        "Account0.KathNation",
        "Account0.ForgeNation",
        "Account0.MyriadMisses",
        "Account0.MyriadMissesExtra",
    ]
    assert editor._controls["Account0.Server"].currentData() == "europe"


def test_LoginFieldsAreInTheForm(qapp, tmp_path):
    from PySide6.QtWidgets import QLineEdit
    editor = AccountManagerEditor(tmp_path / "Accounts.ini")
    assert "Account0.mail" in editor._controls
    assert editor._controls["Account0.passwd"].echoMode() == QLineEdit.EchoMode.Password


def test_FieldsLoadFromIni(qapp, tmp_path):
    f = _AccountsFile(
        tmp_path,
        {"Account0": {"mail": "[EMAIL]", "Server": "asia", "KathNation": "2", "MyriadMisses": "7"}},
    )
    editor = AccountManagerEditor(f)
    assert editor._controls["Account0.Server"].currentData() == "asia"
    assert editor._controls["Account0.KathNation"].currentData() == 2
    assert editor._controls["Account0.MyriadMisses"].value() == 7


def test_BlankNameFallsBackToTheMail(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]", "AccountName": ""}})
    assert DisplayAccountName(f, "Account0") == "[EMAIL]"


def test_NameWinsOverTheMail(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]", "AccountName": "Main"}})
    assert DisplayAccountName(f, "Account0") == "Main"


def test_DisplayNameFallsBackMailThenSection(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {
        "Account0": {"mail": "[EMAIL]", "AccountName": "Belle"},
        "Account1": {"mail": "[EMAIL]"},
    })
    assert DisplayAccountName(f, "Account0") == "Belle"
    assert DisplayAccountName(f, "Account1") == "[EMAIL]"
    assert DisplayAccountName(f, "Account2") == "Account2"


# ---- save (surgical, all accounts) -------------------------------------------
def test_SaveRoundTripsChangedField(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]"}})
    editor = AccountManagerEditor(f)
    editor._controls["Account0.Server"].setCurrentIndex(editor._controls["Account0.Server"].findData("asia"))
    editor._controls["Account0.MyriadMisses"].setValue(5)
    editor._controls["Account0.AccountName"].setText("Belle")
    editor.Save()
    assert IniRead(f, "Account0", "Server") == "asia"
    assert IniRead(f, "Account0", "MyriadMisses") == "5"
    assert IniRead(f, "Account0", "AccountName") == "Belle"


def test_SavePreservesLoginKeys(qapp, tmp_path):
    f = _AccountsFile(
        tmp_path,
        {
            "Account0": {"mail": "[EMAIL]", "passwd": "hunter2"},
            "Account2": {"mail": "[EMAIL]", "passwd": "sekret"},
        },
    )
    editor = AccountManagerEditor(f)
    editor.Save()
    # login keys for both accounts untouched
    assert IniRead(f, "Account0", "passwd") == "hunter2"
    assert IniRead(f, "Account0", "mail") == "[EMAIL]"
    assert IniRead(f, "Account2", "mail") == "[EMAIL]"
    assert IniRead(f, "Account2", "passwd") == "sekret"


def test_SaveFiresOnSaveCallback(qapp, tmp_path):
    seen = []
    editor = AccountManagerEditor(tmp_path / "Accounts.ini", onSave=lambda: seen.append(True))
    editor.Save()
    assert seen == [True]


def test_EnterSaves(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]"}})
    editor = AccountManagerEditor(f)
    editor._controls["Account0.MyriadMisses"].setValue(9)
    editor.OnEnter()
    assert IniRead(f, "Account0", "MyriadMisses") == "9"


# ---- dirty / close -----------------------------------------------------------
def test_CloseVetoesWhenDirtyAndDiscardDeclined(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "[EMAIL]"}})
    editor = AccountManagerEditor(f)
    editor._ConfirmDiscard = lambda: False
    editor._controls["Account0.MyriadMisses"].setValue(9)
    assert editor.OnClose() is True  # vetoed
    editor._ConfirmDiscard = lambda: True
    assert editor.OnClose() is False  # discarded


# ---- add / remove ------------------------------------------------------------
def test_NextAccountIdFollowsTheHighest(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}})
    editor = AccountManagerEditor(f)
    assert editor._NextAccountId() == 2


def test_AccountIdGapIsNotFilled(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "a"}, "Account3": {"mail": "d"}})
    editor = AccountManagerEditor(f)
    assert editor._NextAccountId() == 4


def test_RemovedAccountIdIsNeverReused(qapp, tmp_path):
    f = _AccountsFile(
        tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}, "Account2": {"mail": "c"}}
    )
    editor = AccountManagerEditor(f)
    editor._ConfirmRemove = lambda section: True
    for section in ("Account2", "Account1"):
        _Pick(editor, section)
        editor._Remove()
    assert editor._NextAccountId() == 3


def test_AddButtonFollowsTheFreeSlots(qapp, tmp_path):
    editor = AccountManagerEditor(tmp_path / "Accounts.ini")
    assert editor._addBtn.isEnabled()
    full = {f"Account{i}": {"mail": f"m{i}@x.com"} for i in range(MAX_ACCOUNTS)}
    editor = AccountManagerEditor(_AccountsFile(tmp_path, full))
    assert not editor._addBtn.isEnabled()
    assert editor._NextAccountId() is None


def test_RemoveIsDisabledOnAccount0(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}})
    editor = AccountManagerEditor(f)
    assert not editor._removeBtn.isEnabled()
    _Pick(editor, "Account1")
    assert editor._removeBtn.isEnabled()


def test_RemoveDeletesSectionAndRebuilds(qapp, tmp_path):
    f = _AccountsFile(tmp_path, {"Account0": {"mail": "a"}, "Account2": {"mail": "[EMAIL]"}})
    editor = AccountManagerEditor(f, selected="Account2")
    editor._ConfirmRemove = lambda s: True
    editor._Remove()
    assert ExistingAccounts(f) == ["Account0"]
    # rebuilt: Account2 is gone from the dropdown and Account0 is shown
    assert _AccountsInDropdown(editor) == ["Account0"]
    assert editor._accountCombo.currentData() == "Account0"


# ---- DeleteSection helper ---------------------------------------------------
def test_DeleteSectionSurgical(qapp, tmp_path):
    f = _AccountsFile(
        tmp_path,
        {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}, "Account2": {"mail": "c"}},
    )
    DeleteSection(f, "Account1")
    assert IniRead(f, "Account1", "mail", "GONE") == "GONE"
    assert IniRead(f, "Account0", "mail") == "a"
    assert IniRead(f, "Account2", "mail") == "c"


def test_DeleteSectionMissingFileIsNoop(qapp, tmp_path):
    DeleteSection(tmp_path / "nope.ini", "Account1")  # must not raise


# ---- preview -----------------------------------------------------------------
def test_PreviewBuilds(qapp):
    win = BuildAccountManagerPreview()
    assert isinstance(win, AccountManagerGUI)
    assert win.title == ACCOUNTS_TITLE
    # the fake file has Account0 + Account2; Account0 is shown
    assert win._accountCombo.currentData() == "Account0"
    assert "Account2" in _AccountsInDropdown(win)
