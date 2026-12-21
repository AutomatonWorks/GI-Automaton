from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.input.GameInput import MouseClick, Send, SendInput
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.macros import BasicAutoCore as BasicAutoCoreHost
from automaton_commons.utils.macros.BasicAutoCore import BasicAutoCore
from automaton_commons.utils.storage import FileHelper
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.hotkeys.Key import Key
from yorha import GetKeyState, KeyWait, SetKeyDelay, Sleep, ThisHotkey, TimeSinceThisHotkey
from yorha.keyboard.Hotkeys import Dispatch


class BasicAuto(BasicAutoCore):

    TOGGLE_ITEM_USE = False
    TOGGLE_WALK = False
    TOGGLE_SKIP_DIALOGUE = False

    LOOT_KEY_DELAY = -1
    # the Paimon icon check spins for its whole timeout on a miss
    LOOT_WORLD_CHECK_MS = 15
    LOOT_PAUSED_POLL_MS = 50
    AUTOITEM_DELAY = 2000
    SKIPDIALOGUE_DELAY = 20
    SKIPDIALOGUE_IDLE_DELAY = 100
    SKIPDIALOGUE_VARIATION = 20

    # =======================================
    # Basic auto stuff
    # =======================================

    # Do a strong attack when holding down Right Mouse Button
    @classmethod
    def StrongAttack(cls):
        Send("{LButton down}")
        KeyWait(cls.PhysicalKey(ThisHotkey()))
        timeSinceKeyPressed = TimeSinceThisHotkey()
        if timeSinceKeyPressed < 350:
            # hold RMB minimum for 350ms
            Sleep(350 - timeSinceKeyPressed)
        Send("{LButton up}")

    # Loot everything rapidly when holding down the Interact key
    @classmethod
    def LootHoldKey(cls) -> str:
        """The Interact key while hold-to-loot is on, "" when it is off."""
        section = FileHelper.Ini.Config.Section.HOTKEYS
        enabled = IniValidator.ValidateBool(SettingsCache.Read(BasicAutoCoreHost.CONF_FILE, section, "LootHoldEnabled", 1))
        return Key.Interact if enabled else ""

    @classmethod
    def LootPress(cls):
        cls.LootWhileHeld(cls.PhysicalKey(ThisHotkey()))

    # The hotkey is off in menus and fires only on a key down, and the keyboard stops repeating a held key once
    # another one is pressed: a key pressed in a menu and still held back in the world would never loot.
    @classmethod
    def ResumeLootIfHeld(cls, lootKey: str):
        if GetKeyState(lootKey, "P"):
            Dispatch(lambda: cls.LootWhileHeld(lootKey))

    @classmethod
    def LootWhileHeld(cls, physical: str):
        # The global 25 ms key delay would add 75 ms per loop
        SetKeyDelay(cls.LOOT_KEY_DELAY)
        while GetKeyState(physical, "P"):
            # a press can open a dialogue or a menu; looting waits there instead of spamming it
            if Game.UI.PAIMON_ICON.Wait(cls.LOOT_WORLD_CHECK_MS, 0, False):
                cls.Loot()
            else:
                Sleep(cls.LOOT_PAUSED_POLL_MS)

    @staticmethod
    def Loot():
        SendKey(Key.Interact)
        Sleep(20)
        Send("{WheelDown}")

    # =======================================
    # Toggles
    # =======================================

    # Skip every dialogue until toggled off
    @classmethod
    def SkipDialogue(cls):
        cls.TOGGLE_SKIP_DIALOGUE = not cls.TOGGLE_SKIP_DIALOGUE
        msg = "Enabled SkipDialogue!" if cls.TOGGLE_SKIP_DIALOGUE else "Disabled SkipDialogue!"
        Logger.Log(msg, LogLevel.DEBUG)

        if not cls.TOGGLE_SKIP_DIALOGUE:
            return

        while cls.TOGGLE_SKIP_DIALOGUE:
            if (not IsInScreen(Game.UI.IN_GAME, 1, cls.SKIPDIALOGUE_VARIATION, False)) and IsInScreen(Game.UI.IN_DIALOGUE, 1, cls.SKIPDIALOGUE_VARIATION, False):
                StatusOverlay.Step(Locale.Get("basicauto.step_skipping"))
                MouseClick("left")
                Sleep(cls.SKIPDIALOGUE_DELAY)
                SendKey(Key.Interact)
                Sleep(cls.SKIPDIALOGUE_DELAY)
            else:
                StatusOverlay.Step(Locale.Get("basicauto.step_waiting_dialogue"))
                Sleep(cls.SKIPDIALOGUE_IDLE_DELAY)

    # Auto use equipped item
    @classmethod
    def AutoItem(cls):
        cls.TOGGLE_ITEM_USE = not cls.TOGGLE_ITEM_USE
        msg = "Enabled AutoItem!" if cls.TOGGLE_ITEM_USE else "Disable AutoItem!"
        Logger.Log(msg, LogLevel.DEBUG)

        if cls.TOGGLE_ITEM_USE:
            StatusOverlay.Step(Locale.Get("basicauto.step_item").format(delay=cls.AUTOITEM_DELAY))
        while True:
            if not cls.TOGGLE_ITEM_USE:
                break
            SendKey(Key.Gadget)
            Sleep(cls.AUTOITEM_DELAY)  # Make this number higher for slower clicks, lower for faster.

    # Auto walk. Press hotkey to toggle, or press w physically to cancel.
    @classmethod
    def AutoWalk(cls):
        cls.TOGGLE_WALK = not cls.TOGGLE_WALK
        msg = "Enabled AutoWalk!" if cls.TOGGLE_WALK else "Disabled AutoWalk!"
        Logger.Log(msg, LogLevel.DEBUG)

        if not cls.TOGGLE_WALK:
            return
        StatusOverlay.Step(Locale.Get("basicauto.step_walking"))

        SendInput("{" + Key.MoveForward + " down}")
        while True:
            if (not cls.TOGGLE_WALK) or GetKeyState(Key.MoveForward, "P"):
                cls.TOGGLE_WALK = False
                SendInput("{" + Key.MoveForward + " up}")
                break
            Sleep(100)
