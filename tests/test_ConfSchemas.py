from Fakes import (
    FAKE_LANGUAGE_DEFAULT,
    FAKE_LANGUAGES,
    FAKE_LAUNCH_MODES,
    BuildGeneralPreview,
    BuildKeybindsPreview,
)

from automaton_gui import Game as game_conf
from automaton_gui.Inischema import Update
from automaton_gui.screens.ConfCommon import (
    GENERAL_TITLE,
    KEYBINDS_TITLE,
    GeneralEditor,
    KeybindsEditor,
)
from automaton_gui.screens.ConfigEditor import IniEditor
from automaton_gui.screens.IniFile import IniRead
from automaton_gui.screens.SharedSettings import LOG_LEVELS
from gi_automaton.gui.GameConf import GeneralSchema, KeybindsSchema
from gi_automaton.utils.Key import Key, _KeyProperty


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
def test_GeneralIsSingleColumn(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    assert editor._columns == 1
    assert editor.title == GENERAL_TITLE


def test_GeneralHasEverySetting(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    for name in (
        "General.game_exe",
        "General.xxmi_exe",
        "General.xxmi_enabled",
        "General.fps_unlocker_exe",
        "General.log_level",
        "General.language",
        "General.launchMode",
        "General.show_report",
        "General.overlay_enabled",
        "GameSettings.end_screen",
    ):
        assert name in editor._controls


def test_GeneralDefaults(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    assert editor._controls["General.log_level"].currentText() == game_conf.CONF.Default("General", "log_level")
    assert editor._controls["General.show_report"].isChecked()
    assert editor._controls["GameSettings.end_screen"].currentData() == 0
    # the conf starts on "Ask every time"
    assert editor._controls["General.launchMode"].currentData() == game_conf.CONF.Default("General", "launchMode")


def test_LogLevelsMatchAhk(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    combo = editor._controls["General.log_level"]
    assert [combo.itemText(i) for i in range(combo.count())] == LOG_LEVELS


def test_InjectedLanguagesPopulateDropdown(qapp, tmp_path):
    langs = ["Klingon", "Sindarin"]
    editor = _General(tmp_path / "g.conf", languages=langs, languageDefault="Klingon")
    combo = editor._controls["General.language"]
    assert [combo.itemText(i) for i in range(combo.count())] == langs
    assert combo.currentText() == "Klingon"


def test_GeneralRoundTripsToConf(qapp, tmp_path):
    conf = tmp_path / "genshin.conf"
    editor = _General(conf)
    editor._controls["General.log_level"].setCurrentIndex(LOG_LEVELS.index("DEBUG"))
    editor._controls["General.show_report"].setChecked(False)
    endScreen = editor._controls["GameSettings.end_screen"]
    endScreen.setCurrentIndex(endScreen.findData(100))  # Miliastra
    editor._controls["General.launchMode"].setCurrentIndex(0)  # value 1
    editor.Save()

    assert IniRead(conf, "General", "log_level") == "DEBUG"
    assert IniRead(conf, "General", "show_report") == "0"
    assert IniRead(conf, "GameSettings", "end_screen") == "100"
    assert IniRead(conf, "General", "launchMode") == "1"


# ---- keybinds schema structure ----
def test_KeybindsTabsAreTwoColumns(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    assert editor._columns == 2
    assert editor.title == KEYBINDS_TITLE
    labels = [label for label, _ in editor._pages]
    assert labels == ["Macros", "Automaton controls", "Game", "Miliastra", "QoL buttons"]
    assert all(len(cols) == 2 for label, cols in editor._pages if label == "Macros")


def test_GameTabStacksMyriadBelowTheGameKeys(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    [column] = _Page(editor, "Game")
    assert [sec.label for sec in column] == ["Genshin Impact keys", "Myriad Melodies"]
    assert all(len(row) == 2 for sec in column for row in sec.rows)
    for key in ("interact_key", "jump_key", "move_forward_key", "move_left_key", "move_right_key", "map_key",
                "gadget_key", "party_slot_1_key", "party_slot_4_key", "reset_camera_key"):
        assert f"GameKeySettings.{key}" in editor._controls


def test_MiliastraTabWritesItsOwnKeysApartFromTeyvat(qapp, tmp_path):
    conf = tmp_path / "mw.conf"
    editor = KeybindsEditor(conf)
    [column] = _Page(editor, "Miliastra")
    assert [sec.label for sec in column] == ["Miliastra Wonderland keys"]
    editor._controls["GameKeySettings.mw_gameplay_guide_key"].SetValue("F2")
    editor.Save()
    assert IniRead(conf, "GameKeySettings", "mw_gameplay_guide_key") == "F2"
    assert IniRead(conf, "GameKeySettings", "handbook_key") != "F2"


def test_KeybindsRoundTripsToConf(qapp, tmp_path):
    conf = tmp_path / "genshin.conf"
    editor = KeybindsEditor(conf)
    editor._controls["GameKeySettings.bag_key"].SetValue("v")
    editor._controls["HotkeySettings.AutoWalkHK"].SetValue("F10")
    editor._controls["HotkeySettings.Account3HK"].SetValue("~NumpadAdd")
    editor.Save()

    assert IniRead(conf, "GameKeySettings", "bag_key") == "v"
    assert IniRead(conf, "HotkeySettings", "AutoWalkHK") == "~F10"
    assert IniRead(conf, "HotkeySettings", "Account3HK") == "~NumpadAdd"


def test_KeybindsShareOneHotkeysettingsSection(qapp, tmp_path):
    # every hotkey section of every tab writes the same [HotkeySettings] header,
    # only the on-screen heading differs
    sections = [sec for tab in KeybindsSchema() for sec in tab.sections]
    hotkeySections = [s for s in sections if s.section == "HotkeySettings"]
    assert [s.label for s in hotkeySections][:2] == [
        "Hotkeys - Macros",
        "Hotkeys - Suites and menus",
    ]


def test_EveryGameKeyTheAutomatonReadsHasADefaultAndAKeybindsRow(qapp, tmp_path):
    declared = [(prop._iniKey, prop._default) for prop in vars(Key).values() if isinstance(prop, _KeyProperty)]
    assert declared
    editor = KeybindsEditor(tmp_path / "k.conf")
    for confKey, default in declared:
        assert game_conf.CONF.Default("GameKeySettings", confKey) == default
        assert f"GameKeySettings.{confKey}" in editor._controls


def test_GeneralAndKeybindsWriteSameFile(qapp, tmp_path):
    conf = tmp_path / "shared.conf"
    g = _General(conf)
    g._controls["General.log_level"].setCurrentIndex(LOG_LEVELS.index("WARNING"))
    g.Save()
    k = KeybindsEditor(conf)
    k._controls["GameKeySettings.bag_key"].SetValue("n")
    k.Save()
    # both sections coexist in the one file
    assert IniRead(conf, "General", "log_level") == "WARNING"
    assert IniRead(conf, "GameKeySettings", "bag_key") == "n"


# ---- preview hooks ----
def test_PreviewsBuild(qapp):
    assert isinstance(BuildGeneralPreview(), IniEditor)
    assert isinstance(BuildKeybindsPreview(), IniEditor)


def test_SchemaBuildersArePure(qapp):
    a = GeneralSchema(FAKE_LANGUAGES, "English", [[1, "x"]])
    b = KeybindsSchema()
    assert a[0].sections[0].section == "General"
    assert b[-2].sections[0].section == "GameKeySettings"
    assert b[-1].sections[0].section == "QoLKeys"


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
