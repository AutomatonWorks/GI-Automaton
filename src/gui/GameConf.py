from __future__ import annotations

from automaton_gui.I18n import T
from automaton_gui.Inischema import FindSchema, LoadSchema
from automaton_gui.screens.GeneralTabs import GeneralTabs, LaunchDisplaySettings
from automaton_gui.screens.QolSettings import QolButtonsTab, QolKeySetting
from automaton_gui.screens.SettingsSchema import (
    ChoiceSetting,
    FileSetting,
    GameKeySetting,
    GridSection,
    Group,
    HotkeySetting,
    LabeledSection,
    NumberSetting,
    PasswordSetting,
    Setting,
    SettingGroup,
    SettingTab,
    Tab,
    TextSetting,
    ToggledHotkeySetting,
)
from automaton_gui.screens.SharedSettings import (
    AccountSwitcherSection,
    AutomatonControlsTab,
    GameKeysTab,
    MacrosTab,
    ModsToggleKeySetting,
    XxmiSettings,
)

# Per-game conf schema: the field lists the GUI's general and keybinds editors wrap into IniEditors, plus
# AccountSchema (used by the account manager) and the key strings and constants the GUI screens read.

APP_NAME = "Genshin-Automaton"
# the file names the game executable may have; the setup and General settings refuse any other
GAME_EXE_NAMES = ("GenshinImpact.exe",)

# defaults come from the INI schema, app/utils/IniGenerator.py
INI_FILES = LoadSchema(FindSchema(__file__)).FILES
CONF = INI_FILES["conf"]
ACCOUNTS = INI_FILES["accounts"]
MAIL_FIELD_WIDTH = 210

DAILIES_AREA_DEFAULT = 0  # no dailies areas in Genshin

ACCOUNT_NAME_KEY = "AccountName"
# "" gates the associated UI off.
PRESET_TYPE_KEY = ""
PRESET_STAGE_KEY = ""
PRESET_SKIP_KEY = ""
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
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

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
        automatonSections=[
            LabeledSection(
                "GameSettings",
                Gt("section_game", "GameSettings"),
                ChoiceSetting(
                    "end_screen",
                    Gt("end_screen.label", "End screen"),
                    [
                        [0, Gt("end_screen.option_ingame", "In game")],
                        [1, Gt("end_screen.option_map", "Map")],
                        [2, Gt("end_screen.option_events", "Events")],
                        [100, Gt("end_screen.option_miliastra", "Miliastra")],
                    ],
                    default=CONF.Default("GameSettings", "end_screen"),
                    help=Gt(
                        "end_screen.help",
                        "Where a big macro combination leaves you when it finishes.",
                    ),
                ),
            ),
        ],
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

    def Gk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return GameKeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("GameKeySettings", key))

    def Hk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return HotkeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("HotkeySettings", key))

    def Qk(key: str, labelDefault: str) -> Setting:
        return QolKeySetting(CONF, strings, key, labelDefault)

    lootHold = ToggledHotkeySetting(
        "LootHoldHK",
        Kt("loot_hold", "Hold to auto loot"),
        "LootHoldEnabled",
        default=CONF.Default("HotkeySettings", "LootHoldHK"),
        toggleDefault=CONF.Default("HotkeySettings", "LootHoldEnabled"),
        help=Kt("loot_hold_help", "While the key is held in the world, loot everything around you rapidly. Untick to use the key normally."),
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
                Hk("TeleportMenuHK", "navigation_gui", "Navigation menu"),
            ),
            AccountSwitcherSection(CONF, strings),
        ),
        AutomatonControlsTab(CONF, strings, assists=tuple(lootHold)),
        GameKeysTab(
            strings,
            GridSection(
                "GameKeySettings",
                Kt("section_game_keys", "Genshin Impact keys"),
                [Gk("characters_key", "characters", "Characters"), Gk("handbook_key", "handbook", "Handbook")],
                [Gk("battlepass_key", "battle_pass", "Battle pass"), Gk("events_key", "events", "Events")],
                [Gk("bag_key", "bag", "Bag"), Gk("map_key", "map", "Map")],
                [Gk("interact_key", "interact", "Interact"), Gk("jump_key", "jump", "Jump")],
                [Gk("move_forward_key", "move_forward", "Move forward"), Gk("gadget_key", "gadget", "Gadget")],
                [Gk("move_left_key", "move_left", "Move left"), Gk("move_right_key", "move_right", "Move right")],
                [Gk("party_slot_1_key", "party_slot_1", "Party slot 1"), Gk("party_slot_4_key", "party_slot_4", "Party slot 4")],
                [Gk("reset_camera_key", "reset_camera", "Reset camera"), ModsToggleKeySetting(CONF, strings)],
            ),
            GridSection(
                "GameKeySettings",
                Kt("section_myriad", "Myriad Melodies"),
                [Gk("myriad_key_1", "myriad_key_1", "Lane 1"), Gk("myriad_key_2", "myriad_key_2", "Lane 2")],
                [Gk("myriad_key_3", "myriad_key_3", "Lane 3"), Gk("myriad_key_4", "myriad_key_4", "Lane 4")],
                [Gk("myriad_key_5", "myriad_key_5", "Lane 5"), Gk("myriad_key_6", "myriad_key_6", "Lane 6")],
            ),
            columns=1,
        ),
        Tab(
            Kt("tab_miliastra", "Miliastra"),
            GridSection(
                "GameKeySettings",
                Kt("section_miliastra_keys", "Miliastra Wonderland keys"),
                [Gk("mw_gameplay_guide_key", "mw_gameplay_guide", "Gameplay Guide"), Gk("mw_current_lobby_key", "mw_current_lobby", "Current Lobby")],
                [Gk("mw_pass_key", "mw_pass", "Miliastra Pass"), Gk("mw_popular_key", "mw_popular", "Popular Wonderlands")],
                [Gk("mw_interact_key", "mw_interact", "Interact"), Gk("mw_room_key", "mw_room", "Room")],
                [Gk("mw_party_slot_1_key", "mw_party_slot_1", "Party slot 1"), Gk("mw_party_slot_2_key", "mw_party_slot_2", "Party slot 2")],
                [Gk("mw_party_slot_3_key", "mw_party_slot_3", "Party slot 3"), Gk("mw_party_slot_4_key", "mw_party_slot_4", "Party slot 4")],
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
        At("kath_nation.label", "-> Katheryne"),
        dailiesAreas["Kath"],
        default=ACCOUNTS.Default("Account", "KathNation"),
        help=At("kath_nation.help", "Which Katheryne claims the dailies. Falls back to the others if this one cannot be reached."),
    )
    forge = ChoiceSetting(
        "ForgeNation",
        At("forge_nation.label", "-> Forge"),
        dailiesAreas["Forge"],
        default=ACCOUNTS.Default("Account", "ForgeNation"),
        help=At("forge_nation.help", "Which forge crafts the ore."),
    )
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
        At("myriad_misses_extra.label", "+ up to"),
        default=ACCOUNTS.Default("Account", "MyriadMissesExtra"),
        min=0,
        max=99999,
        help=At(
            "myriad_misses_extra.help",
            "Up to this many more misses per song, picked at random. 5 + up to 5 misses 5 to 10 notes.",
        ),
    )
    myriadTitle = At("group.myriad", "Myriad Melodies")
    return [
        Group("", [accountName, mail], [server, password]),
        Group(At("group.dailies", "Dailies"), [bench, kath, forge]),
        Group(myriadTitle, [myriadMisses, myriadMissesExtra], tab=myriadTitle),
    ]
