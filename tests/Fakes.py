"""Fake data + preview builders for the standalone previews and the pytest suite.

This is dev/test-only: the runtime automaton_gui package carries ZERO fake data.
Everything here imports the real runtime classes and feeds them placeholder data
(Python stays dumb; in production the data arrives over WM_COPYDATA from AHK)."""

from __future__ import annotations

import atexit
import itertools
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from automaton_gui.Game import DAILIES_AREA_DEFAULT
from automaton_gui.screens.AccountManager import AccountManagerEditor, AccountManagerGUI
from automaton_gui.screens.ConfCommon import (
    GeneralEditor,
    KeybindsEditor,
)
from automaton_gui.screens.ConfigEditor import IniEditor
from automaton_gui.screens.ConfigMenu import ConfigMenuData
from automaton_gui.screens.Confirm import ConfirmGUI
from automaton_gui.screens.Launch import LaunchGUI, LaunchItem, TeamItem
from automaton_gui.screens.Macro import MacroItem, MacroMenu, MacroSection
from automaton_gui.screens.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    DateRangeSetting,
    DateSetting,
    FileSetting,
    InfoSetting,
    NumberSetting,
    PasswordSetting,
    SettingSection,
    TextSetting,
)
from automaton_gui.screens.StageModel import COUNT, Stage, StageDefaults, StageType
from automaton_gui.screens.StageSelect import StageSelectGUI

# ---- Launch ------------------------------------------------------------------

# Mirrors LaunchOption.BUTTONS from types/LaunchOption.ahk2.
FAKE_OPTIONS = [
    LaunchItem(1, "Open the game", "Just starts Genshin and stops at the login screen so you can log in yourself."),
    LaunchItem(2, "Log in", "Starts Genshin, logs in and leaves you in the open world."),
    LaunchItem(3, "Do dailies", "Starts Genshin, logs in and claims your Battle Pass and mail."),
    LaunchItem(
        4, "Do dailies + Miliastra",
        "Starts Genshin, logs in, claims Battle Pass and mail, then runs the Miliastra combo.",
    ),
]

# Placeholder team labels (the real ones are built from each preset's charOrder
# on the AHK side and arrive over IPC).
FAKE_TEAMS = [
    TeamItem(1, "Miyabi, Soukaku and Lucy"),
    TeamItem(2, "Yanagi, Soukaku and Lucy"),
    TeamItem(3, "Yanagi, Burnice and Lucy"),
]


def BuildLaunchPreview() -> LaunchGUI:
    return LaunchGUI(FAKE_OPTIONS, FAKE_TEAMS, currentTeam=2, config=FakeConfig())


# ---- Macro -------------------------------------------------------------------

# Mirrors Sections() from gui/MacroMenu.ahk2 (ids are its snake_case keys).
FAKE_SECTIONS = [
    MacroSection(
        "Unique",
        3,
        [
            MacroItem("battle_pass", "BattlePass"),
            MacroItem("mail", "Mail"),
            MacroItem("craft_resin", "CraftResin"),
            MacroItem("do_kath", "DoKath"),
            MacroItem("queue_forge", "DoForge"),
            MacroItem("myriad_melodies", "MyriadMelodies"),
        ],
    ),
    MacroSection(
        "Fishing",
        3,
        [
            MacroItem("fishing_basic", "Basic"),
            MacroItem("fishing", "Advanced"),
            MacroItem("fishing_auto_aim", "Auto aim (Beta)"),
        ],
    ),
    MacroSection(
        "Combo",
        3,
        [
            MacroItem("do_dailies", "DoDailies"),
            MacroItem("miliastra_combo", "MiliastraCombo"),
            MacroItem("only_miliastra", "OnlyMiliastra"),
        ],
    ),
]


def BuildMacroPreview() -> MacroMenu:
    return MacroMenu(FAKE_SECTIONS, config=FakeConfig())


# ---- Stage select ------------------------------------------------------------

# Mirrors the StageTypeDatabase / StageDatabase shape (id + name; Notorious Hunt
# is the RUNS unit). Real values arrive over IPC from the AHK stage DB.
# Badges as a live Advanced Bounty sends them: one whole type plus a lone stage of another.
FAKE_TYPES = [
    StageType(1, "Area Patrol", badge="x2"),
    StageType(2, "Basic Material", badge="x2"),
    StageType(7, "Expert Challenge"),
    StageType(6, "Notorious Hunt", unit=COUNT, minAmount=1, maxAmount=9),
]

FAKE_STAGES = {
    1: [
        Stage(1, "Lumina Square", badge="x2"),
        Stage(2, "Sixth Street", badge="x2"),
        Stage(3, "Brant Quarter", badge="x2"),
    ],
    2: [
        Stage(10, "Inferno Reap", badge="x2"),
        Stage(11, "Frostbite Abyss"),
        Stage(12, "Pure Static"),
        Stage(13, "Tidal Resonance"),
    ],
    7: [
        Stage(20, "Notorious: Typhon"),
        Stage(21, "Notorious: Newborn Dead"),
    ],
    6: [
        Stage(30, "Hunt: Pompey"),
        Stage(31, "Hunt: Doppelganger"),
    ],
}

FAKE_DEFAULTS = StageDefaults(typeID=1, stageID=1, amount=240)


def BuildStageSelectPreview() -> StageSelectGUI:
    return StageSelectGUI(FAKE_TYPES, FAKE_STAGES, FAKE_DEFAULTS)


# ---- Confirm dialog ----------------------------------------------------------

FAKE_CONFIRM_MESSAGE = (
    "The following was selected:\n\n"
    "Type\t\t\tArea Patrol\n"
    "Stage\t\t\tWind & Pyrois\n"
    "Full Auto Mode:\t\tEnabled\n"
    "Coffee:\t\t\tSpecial (+80)\n"
    "Inputted battery:\t\t160\n"
    "Total battery:\t\t240\n"
    "Battery Runs:\t\t[40, 40, 40, 40, 40, 40]\n\n"
    "Proceed?"
)


def BuildConfirmPreview() -> ConfirmGUI:
    return ConfirmGUI("Confirmation", FAKE_CONFIRM_MESSAGE)


# ---- Config editor (generic) -------------------------------------------------

FAKE_SCHEMA = [
    SettingSection(
        "General",
        ChoiceSetting("log_level", "Log level", ["DEBUG", "INFO", "WARN", "ERROR"], default="INFO"),
        ChoiceSetting("end_screen", "End screen", [(0, "Inventory"), (1, "Events"), (2, "Map")], default=0),
        BoolSetting("ignore_locks", "Ignore daily locks", default=0),
        NumberSetting("retry_count", "Retry count", default=3, min=0, max=99),
        TextSetting("game_title", "Game window title", default="GenshinImpact"),
        FileSetting("game_exe", "Game executable", filter="Executables (*.exe)"),
    ),
    SettingSection(
        "Account",
        ChoiceSetting(
            "region", "Region", [("eu", "Europe"), ("na", "America"), ("asia", "Asia")],
            default="", required=True,
        ),
        TextSetting("mail", "Account e-mail"),
        PasswordSetting("password", "Password"),
    ),
    SettingSection(
        "Schedule",
        DateSetting("anchor_date", "Anchor date", default="20260101"),
        DateRangeSetting("event_window", "Event window", default="20260601-20260630"),
        NumberSetting("daily_limit", "Daily energy limit", default=240, min=0, max=9999),
        InfoSetting("note", default="Times are local. Leave the limit at 0 to disable."),
    ),
]


def BuildConfigEditorPreview() -> IniEditor:
    sample = Path(__file__).with_name("_preview_sample.conf")
    return IniEditor(sample, FAKE_SCHEMA, columns=2, title="Genshin Automaton | Configuration")


# ---- Dynamic AHK-derived choices (General / Rush / Account dropdowns) ---------

FAKE_LANGUAGES = ["English", "Espanol", "Francais", "Deutsch", "Portugues"]
FAKE_LANGUAGE_DEFAULT = "English"
FAKE_LAUNCH_MODES = [[option.id, option.label] for option in FAKE_OPTIONS] + [[0, "Ask every time (open this menu)"]]

_FAKE_NATIONS = [[0, "Disabled"], [1, "Mondstadt"], [2, "Liyue"]]
FAKE_DAILIES_AREAS = {"CraftingBench": _FAKE_NATIONS, "Kath": _FAKE_NATIONS, "Forge": _FAKE_NATIONS}


def BuildGeneralPreview() -> IniEditor:
    sample = Path(__file__).with_name("_preview_general.conf")
    return GeneralEditor(
        sample,
        languages=FAKE_LANGUAGES,
        languageDefault=FAKE_LANGUAGE_DEFAULT,
        launchModes=FAKE_LAUNCH_MODES,
    )


def BuildKeybindsPreview() -> IniEditor:
    sample = Path(__file__).with_name("_preview_keybinds.conf")
    return KeybindsEditor(sample)


# ---- Account manager (accordion) ---------------------------------------------

FAKE_ACCOUNTS_INI = """[Account0]
AccountName=Main
mail=[EMAIL]
passwd=hunter2
Server=europe
CraftingBenchNation=1
KathNation=1
ForgeNation=2

[Account2]
AccountName=Alt
mail=[EMAIL]
passwd=sekret
Server=america
KathNation=2
"""


def BuildAccountManagerPreview() -> AccountManagerGUI:
    sample = Path(__file__).with_name("_preview_accounts.ini")
    sample.write_bytes(FAKE_ACCOUNTS_INI.encode("utf-8"))
    return AccountManagerEditor(
        sample,
        dailiesAreas=FAKE_DAILIES_AREAS,
        dailiesDefault=DAILIES_AREA_DEFAULT,
    )


# ---- Config menu bar (Configuration/Locks/Theme/Help) ------------------------

FAKE_LOCK_CATALOG = [
    {"id": "dailies", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": False},
    {"id": "ridu_weekly", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": False},
    {"id": "temple", "reset": "cooldown", "cooldown_hours": 20, "quota": None, "internal": False},
    {"id": "mw_extra", "reset": "daily", "cooldown_hours": 0, "quota": {"max": 5, "period": "weekly"}, "internal": False},
    {"id": "bounty", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": True},
]


def _Stamp(moment: datetime) -> str:
    return moment.strftime("%Y%m%d%H%M%S")


def _FakeLockState(hoursLeft: int, count: int = 0, by: str = "run", definition: dict | None = None) -> dict:
    now = datetime.now()
    held = hoursLeft > 0
    return {
        "locked_at": _Stamp(now - timedelta(hours=1)) if held else "",
        "unlocks_at": _Stamp(now + timedelta(hours=hoursLeft)) if held else "",
        "count": count,
        "count_resets_at": _Stamp(now + timedelta(days=3)) if count else "",
        "ignore_enabled": False,
        "definition": definition,
        "history": [{"at": _Stamp(now - timedelta(hours=1)), "action": "lock", "by": by, "count": count}] if held else [],
    }


_FAKE_LOCKS_DIR = tempfile.TemporaryDirectory(prefix="fake_locks_")
atexit.register(_FAKE_LOCKS_DIR.cleanup)
_fakeLocksCount = itertools.count()


def WriteFakeLocks(path: Path | None = None) -> str:
    """A Locks.json like the one AHK writes, with the stamps relative to now."""
    if path is None:
        path = Path(_FAKE_LOCKS_DIR.name) / f"Locks{next(_fakeLocksCount)}.json"
    root = {
        "version": 1,
        "accounts": {
            "0": {
                "dailies": _FakeLockState(5),
                "temple": _FakeLockState(19, by="menu"),
                "mw_extra": _FakeLockState(40, count=5, definition={
                    "reset": "daily", "cooldown_hours": 0, "count_enabled": True, "count_max": 5,
                    "count_period": "weekly", "internal": False, "group": "",
                }),
            },
            "1": {
                "ridu_weekly": _FakeLockState(7),
                "temple": _FakeLockState(3),
                "mw_extra": _FakeLockState(0, count=2),
            },
        },
    }
    Path(path).write_text(json.dumps(root), encoding="utf-8")
    return str(path)


def FakeConfig(
    confFile: str = "_preview.conf",
    savFile: str = "_preview.sav",
    accountsFile: str = "_preview_accounts.ini",
    locksFile: str | None = None,
) -> ConfigMenuData:
    return ConfigMenuData(
        confFile=confFile,
        savFile=savFile,
        accountsFile=accountsFile,
        logFile="_preview.log",
        repoUrl="https://github.com/AutomatonWorks/GI-Automaton",
        languages=FAKE_LANGUAGES,
        languageDefault=FAKE_LANGUAGE_DEFAULT,
        launchModes=FAKE_LAUNCH_MODES,
        dailiesAreas=FAKE_DAILIES_AREAS,
        dailiesDefault=DAILIES_AREA_DEFAULT,
        stageTypes=FAKE_TYPES,
        stageStages=FAKE_STAGES,
        locks=FAKE_LOCK_CATALOG,
        locksFile=WriteFakeLocks() if locksFile is None else locksFile,
    )
