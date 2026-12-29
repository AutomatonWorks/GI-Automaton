from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply

# the nation dropdowns of GI's account form, as the AHK side sends them
_NATIONS = [[0, "Disabled"], [1, "Mondstadt"], [2, "Liyue"]]
DAILIES_AREAS = {"CraftingBench": _NATIONS, "Kath": _NATIONS, "Forge": _NATIONS}


def test_LoginServerAndNationsAreTheAccountFields(qapp, tmp_path):
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account0", "mail"): "a@example.com"})
    editor = AccountManagerEditor(f, dailiesAreas=DAILIES_AREAS)
    assert list(editor._controls) == [
        "Account0.AccountName",
        "Account0.mail",
        "Account0.Server",
        "Account0.passwd",
        "Account0.uid",
        "Account0.CraftingBenchNation",
        "Account0.KathNation",
        "Account0.ForgeNation",
        "Account0.FarmMiliastraExp",
        "Account0.MyriadMisses",
        "Account0.MyriadMissesExtra",
    ]
    assert editor._controls["Account0.Server"].currentData() == "europe"
    leftOut = [name for name, control in editor._controls.items() if control.window() is not editor.window()]
    assert leftOut == []
