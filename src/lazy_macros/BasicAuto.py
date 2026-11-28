from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.ScreenNav import IsInScreen
from automaton_commons.utils.BasicAutoCore import BasicAutoCore
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.Key import Key
from yorha import GetKeyState, MouseClick, Send, SetKeyDelay, Sleep, TickCount


class BasicAuto(BasicAutoCore):

    TOGGLE_ITEM_USE = False
    TOGGLE_WALK = False
    TOGGLE_SKIP_DIALOGUE = False

    LOOT_KEY_DELAY = -1
    AUTOITEM_DELAY = 2000
    SKIPDIALOGUE_DELAY = 20
    SKIPDIALOGUE_IDLE_DELAY = 100
    SKIPDIALOGUE_VARIATION = 20

    # =======================================
    # Basic auto stuff
    # =======================================

    # Do a strong attack when holding down Right Mouse Button
    # thisHotkey: the name the hotkey callback receives (A_ThisHotkey); the contextual action key when empty
    @classmethod
    def StrongAttack(cls, thisHotkey=""):
        pressedAt = TickCount()
        Send("{LButton down}")
        physical = cls.PhysicalKey(thisHotkey or cls.ContextActionHotkey())
        while GetKeyState(physical, "P"):
            Sleep(10)
        timeSinceKeyPressed = TickCount() - pressedAt
        if timeSinceKeyPressed < 350:
            # hold RMB minimum for 350ms
            Sleep(350 - timeSinceKeyPressed)
        Send("{LButton up}")

    # Loot everything rapidly when holding down F
    # thisHotkey: the name the hotkey callback receives (A_ThisHotkey); the loot key when empty
    @classmethod
    def LootPress(cls, thisHotkey=""):
        # The global 25 ms key delay would add 75 ms per loop
        SetKeyDelay(cls.LOOT_KEY_DELAY)
        lootKey = cls.ReadToggledKey("LootHoldHK", "LootHoldEnabled", "f")
        physical = cls.PhysicalKey(thisHotkey or lootKey)
        while GetKeyState(physical, "P"):
            cls.Loot()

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

        Send("{" + Key.MoveForward + " down}")
        while True:
            if (not cls.TOGGLE_WALK) or GetKeyState(Key.MoveForward, "P"):
                cls.TOGGLE_WALK = False
                Send("{" + Key.MoveForward + " up}")
                break
            Sleep(100)
