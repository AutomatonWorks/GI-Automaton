from PySide6.QtWidgets import QLabel

from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply
from gi_automaton.gui import GameConf

# the nation dropdowns of GI's account form, as the AHK side sends them
_NATIONS = [[0, "Disabled"], [1, "Mondstadt"], [2, "Liyue"]]
DAILIES_AREAS = {"CraftingBench": _NATIONS, "Kath": _NATIONS, "Forge": _NATIONS}


def test_LoginServerAndNationsAreTheAccountFields(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(GameConf, "_OutbreakStatus", lambda _At, section: f"status of {section}")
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
        "Account0.end_location",
        "Account0.end_screen",
        "Account0.end_in_stygian",
        "Account0.condense_before_stygian",
        "Account0.PresetModeSkipSelect",
        "Account0.FarmMiliastraExp",
        "Account0.MyriadMisses",
        "Account0.MyriadMissesExtra",
    ]
    assert editor._controls["Account0.Server"].currentData() == "europe"
    assert editor._controls["Account0.end_screen"].currentData() == 1
    location, screen = editor._controls["Account0.end_location"], editor._controls["Account0.end_screen"]
    assert (location.currentData() == 0) and screen.isEnabled()
    location.setCurrentIndex(location.findData(3))  # Miliastra
    assert (not screen.isEnabled()) and (screen.ShownText() == "Popular Wonderlands")
    location.setCurrentIndex(location.findData(1))  # Stygian
    assert screen.isEnabled() and (screen.ShownText() == "Events")
    screen.setCurrentIndex(screen.findData(3))  # Battle Preparation, only at Stygian
    assert screen.ShownText() == "Stygian Battle Preparation"
    location.setCurrentIndex(location.findData(2))  # train
    assert (screen.ShownText() == "Events") and screen.view().isRowHidden(screen.findData(3))
    condense = editor._controls["Account0.condense_before_stygian"]
    assert not condense.isEnabled()
    editor._controls["Account0.end_in_stygian"].setChecked(True)
    assert not condense.isEnabled()
    bench = editor._controls["Account0.CraftingBenchNation"]
    bench.setCurrentIndex(bench.findData(1))
    assert condense.isEnabled()
    leftOut = [name for name, control in editor._controls.items() if control.window() is not editor.window()]
    assert leftOut == []
    assert "status of Account0" in [label.text() for label in editor.window().findChildren(QLabel)]
