from pathlib import Path

import pytest

from automaton_gui.config.Inischema import FindSchema, LoadSchema, Update
from automaton_gui.preview.Fakes import FAKE_LANGUAGE_DEFAULT, FAKE_LANGUAGES, FAKE_LAUNCH_MODES
from automaton_gui.runtime import Game as game_conf
from automaton_gui.screens.settings.schema.ConfCommon import GeneralEditor, KeybindsEditor
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SharedSettings import LOG_LEVELS
from gi_automaton.gui import GameConf as GameConfModule
from gi_automaton.gui.GameConf import GeneralSchema, KeybindsSchema
from gi_automaton.types.LaunchOption import LaunchOption
from gi_automaton.utils.hotkeys.Key import Key, _KeyProperty


def _General(file, **kw):
    # Runtime carries no fake data; the dev tests inject the AHK-derived dropdown
    # data the same way config_menu does from the real config payload.
    kw.setdefault("languages", FAKE_LANGUAGES)
    kw.setdefault("languageDefault", FAKE_LANGUAGE_DEFAULT)
    kw.setdefault("launchModes", FAKE_LAUNCH_MODES)
    return GeneralEditor(file, **kw)


def _Page(editor, label):
    [columns] = [cols for pageLabel, cols in editor._pages if pageLabel == label]
    return columns


# ---- general schema structure ----
def test_GeneralDefaults(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    assert editor._controls["General.log_level"].currentText() == game_conf.CONF.Default("General", "log_level")
    assert editor._controls["General.show_report"].isChecked()
    # the conf starts on "Ask every time"
    assert editor._controls["General.launchMode"].currentData() == game_conf.CONF.Default("General", "launchMode")


def test_GeneralRoundTripsToConf(qapp, tmp_path):
    conf = tmp_path / "genshin.conf"
    editor = _General(conf)
    editor._controls["General.log_level"].setCurrentIndex(LOG_LEVELS.index("DEBUG"))
    editor._controls["General.show_report"].setChecked(False)
    editor._controls["General.launchMode"].setCurrentIndex(0)  # open_game
    editor.Save()

    assert IniRead(conf, "General", "log_level") == "DEBUG"
    assert IniRead(conf, "General", "show_report") == "0"
    assert IniRead(conf, "General", "launchMode") == "open_game"


# ---- keybinds schema structure ----
def test_GameTabStacksMyriadBelowTheGameKeys(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    [column] = _Page(editor, "Game")
    myriad = column[1]
    assert [s.key for s in myriad.settings] == [f"myriad_key_{lane}" for lane in range(1, 7)]
    assert [x for x, _ in myriad.spots] == sorted(x for x, _ in myriad.spots)
    assert Path(myriad.image).is_file()


def test_MiliastraTabWritesItsOwnKeysApartFromTeyvat(qapp, tmp_path):
    conf = tmp_path / "mw.conf"
    editor = KeybindsEditor(conf)
    editor._controls["GameKeySettings.mw_gameplay_guide_key"].SetValue("F2")
    editor.Save()
    assert IniRead(conf, "GameKeySettings", "mw_gameplay_guide_key") == "F2"
    assert IniRead(conf, "GameKeySettings", "handbook_key") != "F2"


def test_EachModesKeysOnlyClashAmongThemselves(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    editor._controls["GameKeySettings.handbook_key"].SetValue("F10")
    editor._controls["GameKeySettings.mw_room_key"].SetValue("F9")
    editor._controls["GameKeySettings.myriad_key_1"].SetValue("F12")
    assert editor._HotkeyConflict("GameKeySettings.events_key", "F10") == "Handbook"
    assert editor._HotkeyConflict("GameKeySettings.events_key", "F9") == ""
    assert editor._HotkeyConflict("GameKeySettings.events_key", "F12") == ""
    assert editor._HotkeyConflict("GameKeySettings.mw_pass_key", "F9") == "Room"
    assert editor._HotkeyConflict("GameKeySettings.mw_pass_key", "F10") == ""
    assert editor._HotkeyConflict("GameKeySettings.mw_pass_key", "F12") == ""
    assert editor._HotkeyConflict("GameKeySettings.myriad_key_2", "F12") == "Lane 1"
    assert editor._HotkeyConflict("GameKeySettings.myriad_key_2", "F10") == ""
    assert editor._HotkeyConflict("GameKeySettings.myriad_key_2", "F9") == ""


def test_QolMenusAndDialogueKeysOnlyClashAmongThemselves(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    editor._controls["QoLKeys.qol_up"].SetValue("F10")
    editor._controls["QoLKeys.qol_dialogue_auto"].SetValue("F9")
    assert editor._HotkeyConflict("QoLKeys.qol_down", "F10") == "Up"
    assert editor._HotkeyConflict("QoLKeys.qol_down", "F9") == ""
    assert editor._HotkeyConflict("QoLKeys.qol_dialogue_log", "F9") == "Auto"
    assert editor._HotkeyConflict("QoLKeys.qol_dialogue_log", "F10") == ""


def test_KeybindsShareOneHotkeysettingsSection(qapp, tmp_path):
    # every hotkey section of every tab writes the same [HotkeySettings] header,
    # only the on-screen heading differs
    sections = [sec for tab in KeybindsSchema() for sec in tab.sections]
    hotkeySections = [s for s in sections if s.section == "HotkeySettings"]
    assert [s.label for s in hotkeySections][:2] == [
        "Hotkeys - Macros",
        "Hotkeys - Suites and menus",
    ]


def test_TheUnfinishedHotkeysAreMarkedAndShareNoDefault(qapp):
    hotkeys = [s for tab in KeybindsSchema() for sec in tab.sections for s in sec.settings if s.type == "hotkey"]
    assert [s.key for s in hotkeys if s.notWorking] == ["DoDailiesEnergyHK", "DoDailiesEnergyPresetHK"]
    defaults = [s.default for s in hotkeys if s.default]
    assert len(defaults) == len(set(defaults))


def test_EveryGameKeyTheAutomatonReadsHasADefaultAndAKeybindsRow(qapp, tmp_path):
    declared = [(prop._iniKey, prop._default) for prop in vars(Key).values() if isinstance(prop, _KeyProperty)]
    assert declared
    editor = KeybindsEditor(tmp_path / "k.conf")
    for confKey, default in declared:
        assert game_conf.CONF.Default("GameKeySettings", confKey) == default
        assert f"GameKeySettings.{confKey}" in editor._controls


def test_SchemaBuildersArePure(qapp):
    general = GeneralSchema(FAKE_LANGUAGES, "English", [[1, "x"]])
    keybinds = KeybindsSchema()
    labels = [tab.label for tab in keybinds]
    sectionCount = len(keybinds[0].sections)

    assert general[0].sections[0].section == "General"
    assert KeybindsSchema() == keybinds
    assert KeybindsSchema() is not keybinds
    assert KeybindsSchema()[0] is not keybinds[0]

    keybinds[0].sections.clear()
    keybinds.pop()
    fresh = KeybindsSchema()
    assert [tab.label for tab in fresh] == labels
    assert len(fresh[0].sections) == sectionCount


def test_OldConfKeepsItsExePathsUnderTheExeKeys(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text(
        "[Meta]\nversion=8\n\n[General]\ngame_path=path\\to\\GenshinImpact.exe\n"
        "fps_unlocker=path\\to\\unlockfps_nc.exe\n"
        "xxmi_path=path\\to\\XXMI Launcher.exe\n",
        encoding="utf-8",
    )
    Update(game_conf.CONF, conf, "Genshin-Automaton")
    assert IniRead(conf, "General", "game_exe") == "path\\to\\GenshinImpact.exe"
    assert IniRead(conf, "General", "fps_unlocker_exe") == "path\\to\\unlockfps_nc.exe"
    assert IniRead(conf, "General", "xxmi_exe") == "path\\to\\XXMI Launcher.exe"
    assert IniRead(conf, "General", "game_path", "") == ""
    assert IniRead(conf, "General", "fps_unlocker", "") == ""
    assert IniRead(conf, "General", "xxmi_path", "") == ""


@pytest.mark.parametrize("number, mode", [
    ("0", LaunchOption.LAUNCH_GUI),
    ("1", LaunchOption.LAUNCH),
    ("2", LaunchOption.LAUNCH_LOGIN),
    ("3", LaunchOption.DAILIES),
    ("4", LaunchOption.DAILIES_MILIASTRA),
])
def test_OldConfStoresTheLaunchModeByKey(tmp_path, number, mode):
    conf = tmp_path / "old.conf"
    conf.write_text(f"[Meta]\nversion=13\n\n[General]\nlaunchMode={number}\n", encoding="utf-8")
    Update(game_conf.CONF, conf, "Genshin-Automaton")
    assert IniRead(conf, "General", "launchMode") == mode


def test_OldConfKeepsAnUnknownLaunchModeForTheMenuToCatch(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text("[Meta]\nversion=13\n\n[General]\nlaunchMode=42\n", encoding="utf-8")
    Update(game_conf.CONF, conf, "Genshin-Automaton")
    assert IniRead(conf, "General", "launchMode") == "42"


@pytest.mark.parametrize("old, screen, location", [("0", "", ""), ("1", "2", ""), ("2", "1", ""), ("100", "", "3")])
def test_TheOldEndScreenMovesToEveryAccount(tmp_path, old, screen, location):
    files = LoadSchema(FindSchema(GameConfModule.__file__)).FILES
    conf, accounts = tmp_path / "old.conf", tmp_path / "Accounts.ini"
    conf.write_text(f"[Meta]\nversion=15\n\n[General]\nactiveAccount=5\n\n[GameSettings]\nend_screen={old}\n",
                    encoding="utf-8")
    accounts.write_text("[Meta]\nversion=1\n\n[Accounts]\nnextId=3\n\n[Account0]\nmail=a\n\n[Account2]\nmail=b\n",
                        encoding="utf-8")
    Update(files["conf"], conf, "Genshin-Automaton")
    Update(files["accounts"], accounts, "Genshin-Automaton")
    assert "GameSettings" not in conf.read_text(encoding="utf-8")
    for slot in (0, 2, 5):
        assert IniRead(accounts, f"Account{slot}", "end_screen", "") == screen
        assert IniRead(accounts, f"Account{slot}", "end_location", "") == location
    assert IniRead(accounts, "Accounts", "nextId") == "3"


def test_NewConfOpensTheLaunchMenu(tmp_path):
    conf = tmp_path / "new.conf"
    Update(game_conf.CONF, conf, "Genshin-Automaton")
    assert IniRead(conf, "General", "launchMode") == LaunchOption.LAUNCH_GUI
