"""Genshin-Automaton's INI files: their layout, defaults and comments, and the only place
their defaults are defined. automaton_gui/config/Inischema.py keeps every user's files
in step with this at startup. A file's version goes up only for a change that
needs migrations, which are listed under that version."""

from automaton_gui.config.Inischema import (
    DeleteKey,
    DeleteSection,
    IniData,
    IniFile,
    Key,
    MapValue,
    MoveKey,
    RenameKey,
    Section,
    SetKey,
)
from automaton_gui.config.SharedKeys import (
    SETUP_DONE_KEY,
    BackupKeys,
    ContextActionKeys,
    DevKeys,
    HoldClickKeys,
    LaunchDisplayKeys,
    ModsToggleKey,
    OverlayHotkeyKeys,
    OverlayKeys,
    QoLKeys,
    RemoteKeys,
    SetupKeys,
    XxmiKeys,
)

# The end screen moved from the conf to the accounts file, which is updated right after it.
# 0, in game, is no longer offered: those accounts get the default.
OLD_END_SCREENS = {"1": ("end_screen", "2"), "2": ("end_screen", "1"), "100": ("end_location", "3")}
_movedEndScreen = {}


def _TakeEndScreen(conf: IniData) -> None:
    moved = OLD_END_SCREENS.get(conf.Get("GameSettings", "end_screen"))
    if moved is not None:
        _movedEndScreen["key"], _movedEndScreen["value"] = moved
        _movedEndScreen["active"] = "Account" + (conf.Get("General", "activeAccount") or "0")


def _GiveEndScreen(accounts: IniData) -> None:
    if not _movedEndScreen:
        return
    # the active one too: without a saved account its section may not exist yet
    for section in [*accounts.Matching("Account*"), _movedEndScreen["active"]]:
        accounts.AddIfMissing(section, _movedEndScreen["key"], _movedEndScreen["value"])


CONF = IniFile(
    version=16,
    header="### DO NOT put comments after the value ###",
    sections=[
        Section("General", [
            Key("game_exe", "", r"""
                Full path to your Genshin Impact executable, picked in General settings > Game & launch."""),
            Key("fps_unlocker_exe", "", r"""
                Full path to the FPS Unlocker executable. If not empty, it will be used to launch the game."""),
            *XxmiKeys(),
            *LaunchDisplayKeys(),
            Key("log_level", "INFO", "Log levels available: VERBOSE, DEBUG, INFO, WARNING, ERROR, FATAL"),
            Key("language", "en", "Interface and detection language. Available: en"),
            Key("theme", "Win11Light", "GUI theme. Set from the Theme menu."),
            Key("launchMode", "launch_menu", r"""
                Choose the way the game is launched
                      launch_menu - Open the launch menu
                      open_game - Open the game
                      log_in - Log in
                      dailies - Do dailies
                      dailies_energy - Do dailies and resin (not finished yet)
                      dailies_miliastra - Do dailies and Miliastra
                      everything - Do everything (not finished yet)"""),
            Key("localStageChosen", 0, "Set by the launch window for one run, the automaton clears it"),
            Key("show_report", 1, "Show a report at the end of a macro to see what it has done"),
            *OverlayKeys(),
            Key("activeAccount", 0, "Which account the automaton runs as. Value: 0-9"),
            *RemoteKeys(),
            *SetupKeys(),
        ]),
        Section("GameKeySettings", [
            Key("characters_key", "c"),
            Key("handbook_key", "F1"),
            Key("battlepass_key", "F4"),
            Key("events_key", "F5"),
            Key("bag_key", "b"),
            Key("interact_key", "f"),
            Key("jump_key", "Space"),
            Key("move_forward_key", "w"),
            Key("move_backward_key", "s"),
            Key("move_left_key", "a"),
            Key("move_right_key", "d"),
            Key("map_key", "m"),
            Key("gadget_key", "z"),
            Key("party_slot_1_key", "1"),
            Key("party_slot_2_key", "2"),
            Key("party_slot_3_key", "3"),
            Key("party_slot_4_key", "4"),
            Key("reset_camera_key", "MButton"),
            Key("myriad_key_1", "a"),
            Key("myriad_key_2", "s"),
            Key("myriad_key_3", "d"),
            Key("myriad_key_4", "j"),
            Key("myriad_key_5", "k"),
            Key("myriad_key_6", "l"),
            r"""
                ### Miliastra Wonderland keys, set apart from Teyvat's in the game ###""",
            Key("mw_gameplay_guide_key", "F1"),
            Key("mw_current_lobby_key", "F2"),
            Key("mw_pass_key", "F4"),
            Key("mw_popular_key", "F6"),
            Key("mw_interact_key", "f"),
            Key("mw_room_key", "p"),
            Key("mw_party_slot_1_key", "1"),
            Key("mw_party_slot_2_key", "2"),
            Key("mw_party_slot_3_key", "3"),
            Key("mw_party_slot_4_key", "4"),
            ModsToggleKey("F8", "F6 opens a Genshin screen, avoid it."),
        ]),
        Section("QoLKeys", [
            *QoLKeys(),
            Key("qol_dialogue_auto", "v"),
            Key("qol_dialogue_log", "l"),
            Key("qol_dialogue_hide_ui", "h"),
            Key("qol_dialogue_audio", "m"),
            Key("qol_dialogue_notes", "n"),
        ]),
        Section("HotkeySettings", [
            r"""
                ### Macro keys ###""",
            Key("SkipDialogueHK", "~Numpad0"),
            Key("AutoWalkHK", "~Numpad1"),
            Key("AutoItemHK", "~Numpad2"),
            Key("AutoMiliastraHK", "~Numpad3"),
            Key("ExitGameHK", "~Numpad4"),
            Key("MailHK", "~Numpad5"),
            Key("BattlePassHK", "~Numpad6"),
            Key("RelogHK", "~Numpad7"),
            Key("AutoForgeHK", "~Numpad8"),
            Key("AutoKathHK", "~Numpad9"),
            Key("HandleContextHK", "XButton1"),
            "### Account login keys ###",
            Key("Account0HK", "~NumpadIns"),
            Key("Account1HK", "~NumpadEnd"),
            Key("Account2HK", "~NumpadDown"),
            Key("Account3HK", "~NumpadPgDn"),
            Key("Account4HK", "~NumpadLeft"),
            Key("Account5HK", "~NumpadClear"),
            Key("Account6HK", "~NumpadRight"),
            Key("Account7HK", "~NumpadHome"),
            Key("Account8HK", "~NumpadUp"),
            Key("Account9HK", "~NumpadPgUp"),
            Key("AccountSelectorHK", "+Home"),
            r"""
                ### Combo macros ###
                DoDailies = "Kath, Battle Pass, Mail"
                DoDailiesMiliastra = "Kath, Battle Pass, Mail and Miliastra Dailies"
                DoDailiesEnergy = "Stage picker, its domain, then DoDailies", not finished yet: it does not fight
                DoDailiesEnergyPreset = "DoDailiesEnergy" on the saved stage, without the picker
                """,
            Key("DoDailiesHK", "F7"),
            Key("DoDailiesMiliastraHK", "~NumpadAdd"),
            Key("DoDailiesEnergyHK", "F11"),
            Key("DoDailiesEnergyPresetHK", "~Alt & F11"),
            r"""
                ### Macro menu ###
                Shows all macros or teleport targets in an menu
                Read [Help] within the menu for more information""",
            Key("MacroMenuHK", "Home"),
            Key("TeleportMenuHK", "~!x"),
            r"""
                ### AHK Utility keys ###
                Suspend the script: Pause Key
                Reset the script to its initial status: Insert Key
                Kill the script execution: Del Key
                Show or hide the status overlay: End Key""",
            Key("PauseHK", "Pause"),
            Key("ReloadHK", "Insert"),
            Key("ExitHK", "Delete"),
            *OverlayHotkeyKeys(),
            *HoldClickKeys(),
            *ContextActionKeys(),
            Key("LootHoldEnabled", 1, "Hold the Pick Up/Interact key to loot everything around you rapidly. Value: 1 or 0"),
        ]),
        Section("Backups", BackupKeys()),
        Section("Dev", [
            *DevKeys(betaTestMode=True),
            Key("FishingOverlayHK", "!f", "Shows and hides the fishing aim overlay: the fish, their lead points and the landing ring the aimed cast sees. Only while Dev is 1."),
        ]),
    ],
    migrations={
        # 420, the old "ask every time", is now 0 like the launch menu dropdown offers
        1: [MapValue("General", "launchMode", {"420": "0"})],
        # reload / exit hotkeys renamed to the other games' names
        2: [
            RenameKey("HotkeySettings", "Reload", "ReloadHK"),
            RenameKey("HotkeySettings", "Exit", "ExitHK"),
        ],
        # the hold-to-click and hold-to-loot checkboxes became rows with their own keys
        3: [
            RenameKey("HotkeySettings", "XButton2AutoClick", "HoldClickEnabled"),
            RenameKey("HotkeySettings", "LootHoldF", "LootHoldEnabled"),
        ],
        # dev keys live in [Dev] now, and the Dev switch with them
        4: [
            MoveKey("HotkeySettings", "Dev", "Dev"),
            MoveKey("HotkeySettings", "ShowPixelHK", "Dev", "ShowPixel"),
            MoveKey("HotkeySettings", "ShowPixel", "Dev", "ShowPixel"),
            MoveKey("HotkeySettings", "TestFunctionHK", "Dev", "TestFunction"),
            MoveKey("HotkeySettings", "TestFunction", "Dev", "TestFunction"),
        ],
        # the auto-click hotkey now skips dialogues
        5: [
            RenameKey("HotkeySettings", "AutoClick", "SkipDialogue"),
        ],
        # the macro menu and suspend hotkeys carry the HK suffix like the rest
        6: [
            RenameKey("HotkeySettings", "MacroMenu", "MacroMenuHK"),
            RenameKey("HotkeySettings", "Pause", "PauseHK"),
        ],
        # the Myriad Melodies bot replaced the AutoMyriad hotkey macro
        7: [
            DeleteKey("HotkeySettings", "AutoMyriad"),
        ],
        # the menu navigation toggle key had no reader
        8: [
            DeleteKey("HotkeySettings", "EnableNav"),
        ],
        # the launch paths are named after the exe they point to
        9: [
            RenameKey("General", "game_path", "game_exe"),
            RenameKey("General", "fps_unlocker", "fps_unlocker_exe"),
            RenameKey("General", "xxmi_path", "xxmi_exe"),
        ],
        # every hotkey key ends in HK, with the other games' names where they share the macro
        10: [
            RenameKey("HotkeySettings", "SkipDialogue", "SkipDialogueHK"),
            RenameKey("HotkeySettings", "AutoWalk", "AutoWalkHK"),
            RenameKey("HotkeySettings", "AutoItem", "AutoItemHK"),
            RenameKey("HotkeySettings", "AutoMiliastra", "AutoMiliastraHK"),
            RenameKey("HotkeySettings", "AutoLogout", "ExitGameHK"),
            RenameKey("HotkeySettings", "AutoMail", "MailHK"),
            RenameKey("HotkeySettings", "AutoBP", "BattlePassHK"),
            RenameKey("HotkeySettings", "Relog", "RelogHK"),
            RenameKey("HotkeySettings", "AutoForge", "AutoForgeHK"),
            RenameKey("HotkeySettings", "AutoKath", "AutoKathHK"),
            RenameKey("HotkeySettings", "ContextualMacro", "HandleContextHK"),
            RenameKey("HotkeySettings", "TeleportMenu", "TeleportMenuHK"),
            RenameKey("HotkeySettings", "Account0", "Account0HK"),
            RenameKey("HotkeySettings", "Account1", "Account1HK"),
            RenameKey("HotkeySettings", "Account2", "Account2HK"),
            RenameKey("HotkeySettings", "Account3", "Account3HK"),
            RenameKey("HotkeySettings", "Account4", "Account4HK"),
            RenameKey("HotkeySettings", "Account5", "Account5HK"),
            RenameKey("HotkeySettings", "Account6", "Account6HK"),
            RenameKey("HotkeySettings", "Account7", "Account7HK"),
            RenameKey("HotkeySettings", "Account8", "Account8HK"),
            RenameKey("HotkeySettings", "Account9", "Account9HK"),
            RenameKey("Dev", "ShowPixel", "ShowPixelHK"),
            RenameKey("Dev", "TestFunction", "TestFunctionHK"),
            RenameKey("Dev", "KeyRecorder", "KeyRecorderHK"),
        ],
        # a conf from before the setup wizard belongs to an install that is already set up
        11: [SetKey("General", SETUP_DONE_KEY, 1)],
        # NumpadSum is not a key: the full automaton hotkey always fell back to ~F8
        12: [MapValue("HotkeySettings", "FullAutomatonHK", {"~NumpadSum": "~NumpadAdd"})],
        # the dailies suites hotkeys are named after what they run
        13: [
            RenameKey("HotkeySettings", "BasicAutomatonHK", "DoDailiesHK"),
            RenameKey("HotkeySettings", "FullAutomatonHK", "DoDailiesMiliastraHK"),
        ],
        # launch modes are stored by key, not by their place in the menu; the table is the
        # numbering as it was, unknown values stay and open the launch menu
        14: [MapValue("General", "launchMode", {
            "0": "launch_menu", "1": "open_game", "2": "log_in", "3": "dailies",
            "4": "dailies_miliastra",
        })],
        # hold-to-loot follows the Interact key instead of a key of its own
        15: [DeleteKey("HotkeySettings", "LootHoldHK")],
        # end_screen is per account now, in Accounts.ini like ZZZ
        16: [_TakeEndScreen, DeleteSection("GameSettings")],
    },
)


ACCOUNTS = IniFile(
    version=2,
    header=r"""
        List of accounts that you want to use in the account switcher

        Edit using the editor""",
    sections=[
        Section("Account", [
            Key("AccountName", ""),
            Key("mail", ""),
            Key("passwd", "", secret=True),
            Key("uid", ""),
            Key("Server", "europe"),
            Key("CraftingBenchNation", 0, "Which crafting bench crafts the resin, as a Nation id. 0 = disabled"),
            Key("KathNation", 1, "Which Katheryne claims the dailies, as a Nation id. 0 = disabled"),
            Key("ForgeNation", 0, "Which forge crafts the ore, as a Nation id. 0 = disabled"),
            Key("end_location", 0, "Place to finish at. 0 = current location, 1 = Stygian, 2 = Snezhnaya train, 3 = Miliastra"),
            Key("end_screen", 1, "Screen to finish on. 0 = bag, 1 = events, 2 = map, 3 = Stygian Battle Preparation, only with end_location 1"),
            Key("end_in_stygian", 0, "1 = finish on Stygian Battle Preparation instead while the Disturbance Outbreak runs"),
            Key("condense_before_stygian", 0, "1 = craft condensed resin first when end_in_stygian takes the run to Stygian"),
            Key("FarmMiliastraExp", 1, "Farm the weekly Miliastra EXP. 0 = never"),
            Key("MyriadMisses", 0, "Notes the Myriad Melodies bot misses on purpose in each song. 0 = full clear"),
            Key("MyriadMissesExtra", 0, "Up to this many more misses per song, picked at random. 0 = always MyriadMisses"),
            # the team each stage of the picker remembers, <typeId>-<stageId>:<teamId>
            Key("StageTeams", ""),
            Key("PresetModeSkipSelect", 0),
            Key("PresetModeStageTypeID", 0),
            Key("PresetModeStageID", 0),
        ], repeated=True),
        Section("Accounts", [Key("nextId", 0)]),
    ],
    migrations={2: [_GiveEndScreen]},
)

SAV = IniFile(
    version=1,
    header="## Saved state for {app}",
    sections=[
        Section("State", [
            Key("StageTypeID", 1),
            Key("StageID", 1),
            # the last UID seen in game, and when
            Key("lastUid", ""),
            Key("lastUidAt", ""),
        ]),
        # when each account was last in game, for the account switcher
        Section("Account", [Key("lastUsedAt", "")], repeated=True),
    ],
)

FILES = {"conf": CONF, "accounts": ACCOUNTS, "sav": SAV}
