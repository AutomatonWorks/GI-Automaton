from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from automaton_gui.config.Inischema import FindSchema, LoadSchema
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.settings.GeneralTabs import GeneralTabs, LaunchDisplaySettings
from automaton_gui.screens.settings.QolSettings import QolButtonsTab, QolKeySetting
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    FileSetting,
    GameKeySetting,
    GridSection,
    Group,
    HotkeySetting,
    ImageSection,
    LabeledSection,
    NumberSetting,
    PasswordSetting,
    Setting,
    SettingGroup,
    SettingTab,
    Tab,
    TextSetting,
)
from automaton_gui.screens.settings.schema.SharedSettings import (
    AccountSwitcherSection,
    AutomatonControlsTab,
    GameKeysTab,
    MacrosTab,
    ModsToggleSection,
    XxmiSettings,
)

# Per-game conf schema: the field lists the GUI's general and keybinds editors wrap into IniEditors, plus
# AccountSchema (used by the account manager) and the key strings and constants the GUI screens read.

APP_NAME = "Genshin-Automaton"
# the file names the game executable may have; the setup and General settings refuse any other
GAME_EXE_NAMES = ("GenshinImpact.exe",)
# the game's id in HoYoPlay, to find its executable; "" for a game that is not there
HOYOPLAY_ID = "hk4e_global"

# defaults come from the INI schema, app/utils/config/IniGenerator.py
INI_FILES = LoadSchema(FindSchema(__file__)).FILES
CONF = INI_FILES["conf"]
ACCOUNTS = INI_FILES["accounts"]
MAIL_FIELD_WIDTH = 210
# Miliastra and Myriad Melodies keys only clash among themselves: each mode has its own keybinds
MILIASTRA_KEYS = "miliastra"
MYRIAD_KEYS = "myriad"
QOL_DIALOGUE_KEYS = "qol_dialogue"
# the Myriad Melodies lane keys sit under the lanes of a drawing of the game's lane bar
MYRIAD_LANES_IMAGE = Path(__file__).resolve().parent / "assets" / "myriad_lanes.svg"
MYRIAD_LANE_XS = tuple((100 + (200 * lane)) / 1200 for lane in range(6))
MYRIAD_LANE_KEY_Y = 0.84

DAILIES_AREA_DEFAULT = 0  # no dailies areas in Genshin
STYGIAN_LOCATION = 1  # end_location
BATTLE_PREPARATION = 3  # end_screen, exists only at Stygian
MILIASTRA_LOCATION = 3  # end_location, it ends in Popular Wonderlands whatever the end screen

ACCOUNT_NAME_KEY = "AccountName"
PRESET_TYPE_KEY = "PresetModeStageTypeID"
PRESET_STAGE_KEY = "PresetModeStageID"
PRESET_SKIP_KEY = "PresetModeSkipSelect"
OPTIMIZE_RUNS = False
DEV_ROWS = (
    (
        (HotkeySetting, "FishingOverlayHK", "fishing_overlay_hk", "Fishing aim overlay",
         ("Shows and hides what the aimed cast sees over the game: the fish it tracks, where each one is heading, "
          "and the landing ring."), {}),
    ),
)


def GeneralSchema(
    languages: list,
    languageDefault: object,
    launchModes: list,
    # no per-account conf here, the account picker is ZZZ only
    accountChoices: list | None = None,
    strings: dict | None = None,
) -> list[SettingTab]:
    return GeneralTabs(
        CONF,
        strings,
        gameExeHelp="Path to your Genshin Impact installation exe.",
        languages=languages,
        languageDefault=languageDefault,
        launchModes=launchModes,
        accountChoices=accountChoices,
        activeAccountHelp=(
            "Which account the automaton runs as. Each account has its own "
            "server (set it under Account settings).\nThe account switcher "
            "hotkeys also change this."
        ),
        launchExtras=[_FpsUnlockerSetting(strings), *XxmiSettings(strings)],
    )


def _FpsUnlockerSetting(strings: dict | None) -> Setting:
    return FileSetting(
        "fps_unlocker_exe",
        T(strings, "general_settings.fps_unlocker_exe.label", "FPS Unlocker executable (optional)"),
        filter="Executable (*.exe)",
        help=T(
            strings,
            "general_settings.fps_unlocker_exe.help",
            "When set, the game is launched through this FPS Unlocker executable instead of the vanilla exe.",
        ),
    )


def LaunchOptions(strings: dict | None = None) -> list[Setting]:
    """The [General] launch settings the setup wizard's Game step shows under the executables."""
    return [_FpsUnlockerSetting(strings), *LaunchDisplaySettings(CONF, strings)]


def KeybindsSchema(strings: dict | None = None) -> list[SettingTab]:
    def Kt(key: str, default: str) -> str:
        return T(strings, f"keybinds.{key}", default)

    def Gk(key: str, labelKey: str, labelDefault: str, group: str = "") -> Setting:
        return GameKeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("GameKeySettings", key),
                              conflictGroup=group)

    def Mk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return Gk(key, labelKey, labelDefault, MILIASTRA_KEYS)

    def Rk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return Gk(key, labelKey, labelDefault, MYRIAD_KEYS)

    def Hk(key: str, labelKey: str, labelDefault: str, notWorking: bool = False) -> Setting:
        return HotkeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("HotkeySettings", key),
                             notWorking=notWorking)

    def Qk(key: str, labelDefault: str) -> Setting:
        return QolKeySetting(CONF, strings, key, labelDefault, group=QOL_DIALOGUE_KEYS)

    lootHold = BoolSetting(
        "LootHoldEnabled",
        Kt("loot_hold", "Hold to auto loot"),
        default=CONF.Default("HotkeySettings", "LootHoldEnabled"),
        help=Kt("loot_hold_help", "While the Pick Up/Interact key is held in the world, loot everything around you rapidly."),
    )
    return [
        MacrosTab(
            strings,
            LabeledSection(
                "HotkeySettings",
                Kt("section_macros", "Hotkeys - Macros"),
                Hk("SkipDialogueHK", "skip_dialogue", "Skip dialogue"),
                Hk("AutoWalkHK", "auto_walk", "Auto walk"),
                Hk("AutoItemHK", "auto_item", "Auto item"),
                Hk("AutoMiliastraHK", "auto_miliastra", "Auto Miliastra"),
                Hk("MailHK", "auto_mail", "Auto mail"),
                Hk("BattlePassHK", "auto_bp", "Auto battle pass"),
                Hk("AutoForgeHK", "auto_forge", "Auto forge"),
                Hk("AutoKathHK", "auto_kath", "Auto Katheryne"),
                Hk("HandleContextHK", "contextual_macro", "Contextual macro"),
                Hk("ExitGameHK", "auto_logout", "Log out"),
                Hk("RelogHK", "relog", "Relog"),
            ),
            LabeledSection(
                "HotkeySettings",
                Kt("section_combos", "Hotkeys - Suites and menus"),
                Hk("DoDailiesHK", "do_dailies", "Do dailies"),
                Hk("DoDailiesMiliastraHK", "do_dailies_miliastra", "Do dailies and Miliastra"),
                Hk("DoDailiesEnergyHK", "do_dailies_energy", "Do dailies and resin", notWorking=True),
                Hk("DoDailiesEnergyPresetHK", "do_dailies_energy_preset", "Do preset stage", notWorking=True),
                Hk("TeleportMenuHK", "navigation_gui", "Navigation menu"),
            ),
            AccountSwitcherSection(CONF, strings),
        ),
        AutomatonControlsTab(CONF, strings, assists=(lootHold,)),
        GameKeysTab(
            strings,
            GridSection(
                "GameKeySettings",
                Kt("section_game_keys", "Genshin Impact keys"),
                [Gk("characters_key", "characters", "Characters"), Gk("handbook_key", "handbook", "Handbook")],
                [Gk("bag_key", "bag", "Bag"), Gk("battlepass_key", "battle_pass", "Battle pass")],
                [Gk("map_key", "map", "Map"), Gk("events_key", "events", "Events")],
                [Gk("interact_key", "interact", "Pick Up/Interact"), Gk("party_slot_1_key", "party_slot_1", "Party slot 1")],
                [Gk("move_forward_key", "move_forward", "Move forward"), Gk("party_slot_2_key", "party_slot_2", "Party slot 2")],
                [Gk("move_backward_key", "move_backward", "Move backward"), Gk("party_slot_3_key", "party_slot_3", "Party slot 3")],
                [Gk("move_left_key", "move_left", "Move left"), Gk("party_slot_4_key", "party_slot_4", "Party slot 4")],
                [Gk("move_right_key", "move_right", "Move right"), Gk("jump_key", "jump", "Jump")],
                [Gk("gadget_key", "gadget", "Gadget"), Gk("reset_camera_key", "reset_camera", "Reset camera")],
            ),
            ImageSection(
                "GameKeySettings",
                Kt("section_myriad", "Myriad Melodies"),
                str(MYRIAD_LANES_IMAGE),
                *(
                    (Rk(f"myriad_key_{lane}", f"myriad_key_{lane}", f"Lane {lane}"), x, MYRIAD_LANE_KEY_Y)
                    for lane, x in enumerate(MYRIAD_LANE_XS, start=1)
                ),
            ),
            ModsToggleSection(CONF, strings),
            columns=1,
        ),
        Tab(
            Kt("tab_miliastra", "Miliastra"),
            GridSection(
                "GameKeySettings",
                Kt("section_miliastra_keys", "Miliastra Wonderland keys"),
                [Mk("mw_interact_key", "mw_interact", "Pick Up/Interact"), Mk("mw_gameplay_guide_key", "mw_gameplay_guide", "Gameplay Guide")],
                [Mk("mw_room_key", "mw_room", "Room"), Mk("mw_current_lobby_key", "mw_current_lobby", "Current Lobby")],
                [Mk("mw_party_slot_1_key", "mw_party_slot_1", "Party slot 1"), Mk("mw_pass_key", "mw_pass", "Miliastra Pass")],
                [Mk("mw_party_slot_2_key", "mw_party_slot_2", "Party slot 2"), Mk("mw_popular_key", "mw_popular", "Popular Wonderlands")],
                [Mk("mw_party_slot_3_key", "mw_party_slot_3", "Party slot 3")],
                [Mk("mw_party_slot_4_key", "mw_party_slot_4", "Party slot 4")],
            ),
            columns=1,
        ),
        QolButtonsTab(
            CONF,
            strings,
            GridSection(
                "QoLKeys",
                Kt("section_qol_dialogue", "Dialogue"),
                [Qk("qol_dialogue_auto", "Auto"), Qk("qol_dialogue_log", "Log")],
                [Qk("qol_dialogue_hide_ui", "Hide UI"), Qk("qol_dialogue_audio", "Audio")],
                [Qk("qol_dialogue_notes", "Notes")],
            ),
        ),
    ]


def EndSettings(strings: dict | None = None) -> list[Setting]:
    def At(key: str, default: str) -> str:
        return T(strings, f"account_settings.{key}", default)

    endLocation = ChoiceSetting(
        "end_location",
        At("end_location.label", "End location"),
        [
            [0, At("end_location.option_current", "Current location")],
            [STYGIAN_LOCATION, At("end_location.option_stygian", "Stygian")],
            [2, At("end_location.option_train", "Snezhnaya train")],
            [MILIASTRA_LOCATION, At("end_location.option_miliastra", "Miliastra")],
        ],
        default=ACCOUNTS.Default("Account", "end_location"),
        help=At("end_location.help", "Place to finish at. Miliastra ends in Popular Wonderlands."),
    )
    endScreen = ChoiceSetting(
        "end_screen",
        At("end_screen.label", "End screen"),
        [
            [1, At("end_screen.option_events", "Events")],
            [0, At("end_screen.option_bag", "Bag")],
            [2, At("end_screen.option_map", "Map")],
            [BATTLE_PREPARATION, At("end_screen.option_battle_preparation", "Stygian Battle Preparation")],
        ],
        default=ACCOUNTS.Default("Account", "end_screen"),
        help=At("end_screen.help", "Screen to finish on. Stygian Battle Preparation enters it on Hard and stops before the battle."),
        fixedWhen=("end_location", MILIASTRA_LOCATION, At("end_screen.option_popular", "Popular Wonderlands")),
        choiceWhen=(BATTLE_PREPARATION, "end_location", STYGIAN_LOCATION),
    )
    return [endLocation, endScreen]


def _OutbreakStatus(At: Callable[[str, str], str], section: str) -> str:
    # the calendar needs the app's data folder, which the editors can be opened without
    from gi_automaton.utils.calendar.StygianOutbreak import StygianOutbreak

    account = section.removeprefix("Account")
    end = StygianOutbreak.RunsUntil(account)
    if end is not None:
        return At("end_in_stygian.active", "Outbreak ends {date}").format(date=f"{end:%b} {end.day}, {end:%H:%M}")
    start = StygianOutbreak.NextStart(account)
    if start is None:
        return At("end_in_stygian.unknown", "No event dates")
    return At("end_in_stygian.next", "Next Outbreak: {date}").format(date=f"{start:%b} {start.day}")


def _EndInStygian(At: Callable[[str, str], str]) -> Setting:
    return BoolSetting(
        "end_in_stygian",
        At("end_in_stygian.label", "End in Stygian during Disturbance Outbreak"),
        default=ACCOUNTS.Default("Account", "end_in_stygian"),
        help=At("end_in_stygian.help", "For the first 10 days of each Stygian Onslaught, finish on Stygian Battle Preparation instead."),
        status=lambda section: _OutbreakStatus(At, section),
    )


def _CondenseBeforeStygian(At: Callable[[str, str], str]) -> Setting:
    return BoolSetting(
        "condense_before_stygian",
        At("condense_before_stygian.label", "Condense resin before Stygian"),
        default=ACCOUNTS.Default("Account", "condense_before_stygian"),
        help=At("condense_before_stygian.help", "Craft as much condensed resin as possible at the account's crafting bench before ending in Stygian."),
        enabledBy="end_in_stygian",
        fixedWhen=("CraftingBenchNation", 0, At("condense_before_stygian.no_bench", "No crafting bench selected")),
    )


# The stage itself is no Setting: the form puts the button that opens its picker in front of this row
def _PresetGroup(At: Callable[[str, str], str]) -> SettingGroup:
    return Group(At("group.auto_farm", "Preset stage"), [BoolSetting(
        PRESET_SKIP_KEY,
        At("preset_skip.label", "Skip stage picker"),
        default=ACCOUNTS.Default("Account", PRESET_SKIP_KEY),
        help=At("preset_skip.help", "Run saved stage, no picker."),
    )])


def _MiliastraGroup(At: Callable[[str, str], str]) -> SettingGroup:
    farmMiliastraExp = BoolSetting(
        "FarmMiliastraExp",
        At("farm_miliastra_exp.label", "Farm EXP"),
        default=ACCOUNTS.Default("Account", "FarmMiliastraExp"),
        help=At("farm_miliastra_exp.help", "Farm the weekly Miliastra EXP. It stops by itself at the level cap."),
    )
    return Group(At("group.miliastra", "Miliastra"), [farmMiliastraExp])


def _MyriadGroup(At: Callable[[str, str], str]) -> SettingGroup:
    myriadMisses = NumberSetting(
        "MyriadMisses",
        At("myriad_misses.label", "Notes to miss"),
        default=ACCOUNTS.Default("Account", "MyriadMisses"),
        min=0,
        max=99999,
        help=At(
            "myriad_misses.help",
            "Notes the bot misses on purpose in each song, spread out at random. 0 = full clear. "
            "A missed note can end the song.",
        ),
    )
    myriadMissesExtra = NumberSetting(
        "MyriadMissesExtra",
        At("myriad_misses_extra.label", "Up to"),
        default=ACCOUNTS.Default("Account", "MyriadMissesExtra"),
        min=0,
        max=99999,
        help=At(
            "myriad_misses_extra.help",
            "Up to this many more misses per song, picked at random. 5 + up to 5 misses 5 to 10 notes.",
        ),
    )
    myriadTitle = At("group.myriad", "Myriad Melodies")
    return Group(myriadTitle, [myriadMisses, myriadMissesExtra], tab=myriadTitle)


def AccountSchema(
    dailiesAreas: dict, dailiesDefault: object, strings: dict | None = None
) -> list[SettingGroup]:
    def At(key: str, default: str) -> str:
        return T(strings, f"account_settings.{key}", default)

    accountName = TextSetting(
        ACCOUNT_NAME_KEY,
        At("account_name.label", "Name"),
        default=ACCOUNTS.Default("Account", "AccountName"),
        help=At("account_name.help", "Display name for this account. Falls back to the mail if blank."),
    )
    mail = TextSetting(
        "mail", At("mail.label", "Mail"), width=MAIL_FIELD_WIDTH, help=At("mail.help", "Game login mail."),
    )
    password = PasswordSetting(
        "passwd", At("password.label", "Password"), help=At("password.help", "Encrypted for this Windows user."),
    )
    uid = TextSetting(
        "uid", At("uid.label", "UID"), digitsOnly=True, help=At("uid.help", "Checked in game before a run on this account."),
    )
    server = ChoiceSetting(
        "Server",
        At("server.label", "Server"),
        [
            ("america", At("server.america", "America (UTC-5)")),
            ("europe", At("server.europe", "Europe (UTC+1)")),
            ("asia", At("server.asia", "Asia / TW, HK, MO (UTC+8)")),
        ],
        default=ACCOUNTS.Default("Account", "Server"),
        help=At("server.help", "Server this account plays on. Daily and weekly resets follow its time zone."),
    )
    bench = ChoiceSetting(
        "CraftingBenchNation",
        At("bench_nation.label", "Crafting bench"),
        dailiesAreas["CraftingBench"],
        default=ACCOUNTS.Default("Account", "CraftingBenchNation"),
        help=At("bench_nation.help", "Which crafting bench crafts the resin."),
    )
    kath = ChoiceSetting(
        "KathNation",
        At("kath_nation.label", "Katheryne"),
        dailiesAreas["Kath"],
        default=ACCOUNTS.Default("Account", "KathNation"),
        help=At("kath_nation.help", "Which Katheryne claims the dailies. Falls back to the others if this one cannot be reached."),
    )
    forge = ChoiceSetting(
        "ForgeNation",
        At("forge_nation.label", "Forge"),
        dailiesAreas["Forge"],
        default=ACCOUNTS.Default("Account", "ForgeNation"),
        help=At("forge_nation.help", "Which forge crafts the ore."),
    )
    return [
        Group("", [accountName, mail], [server, password], [uid]),
        Group(At("group.dailies", "Dailies"), [bench, kath], [forge]),
        Group(At("group.run", "Run options"), EndSettings(strings), [_EndInStygian(At)], [_CondenseBeforeStygian(At)]),
        _PresetGroup(At),
        _MiliastraGroup(At),
        _MyriadGroup(At),
    ]
