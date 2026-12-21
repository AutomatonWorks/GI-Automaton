from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, ClickWhile, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.dailies.ForgeMovement import ForgeMovement
from gi_automaton.screen.Offset import Offset
from gi_automaton.types.DailyNation import DailyNation
from gi_automaton.ui_navigation.Bag import Bag
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back, Confirm
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.locks.Lock import Lock
from yorha import Sleep


class Forge:
    EXCLAMATION = PixelDef("0xE6455F", Position.L, AspectRatio.U, "Forge.EXCLAMATION", {
        Resolution.FHD: [790, 123, Offset.NONE],
        Resolution.QHD: [1065, 169, Offset.NONE],
    })
    CLAIM_ALL = PixelDef("0xFFCC33", Position.L, AspectRatio.U, "Forge.CLAIM_ALL", {
        Resolution.FHD: [151, 1010, Offset.NONE],
        Resolution.QHD: [201, 1350, Offset.NONE],
    })
    ZERO_CHECK = PixelDef("0xFF5F40", Position.C, AspectRatio.U, "Forge.ZERO_CHECK", {
        Resolution.FHD: [1500, 600, 1800, 700, Offset.NONE],
        Resolution.QHD: [2100, 790, 2400, 900, Offset.NONE],
    })
    MATERIALS_TAB = PixelDef("0x495267", Position.L, AspectRatio.U, "Forge.MATERIALS_TAB", {
        Resolution.FHD: [270, 130, Offset.NONE],
        Resolution.QHD: [520, 220, Offset.NONE],
    })
    QUEUE_TAB = PixelDef("0x495267", Position.L, AspectRatio.U, "Forge.QUEUE_TAB", {
        Resolution.FHD: [630, 130, Offset.NONE],
        Resolution.QHD: [900, 220, Offset.NONE],
    })
    MYSTIC_ORE = PixelDef("", Position.L, AspectRatio.U, "Forge.MYSTIC_ORE", {
        Resolution.FHD: [620, 270, Offset.NONE],
        Resolution.QHD: [815, 370, Offset.NONE],
    })

    @classmethod
    def OpenForgeFromAnywhere(cls):
        Logger.Log("+=+=+ OpenForgeFromAnywhere +=+=+", LogLevel.DEBUG)
        if IsInScreen(Game.UI.FORGE_TITLE, 100):
            return True
        inFrontOfForge = Bag.DIALOGUE_BOX.Wait(250)
        if not inFrontOfForge:
            StatusOverlay.Step(Locale.Get("forge.step_walking"))
            forgeNation = DailyNation.Configured("Forge")
            if (forgeNation == DailyNation.DISABLED) or (not ForgeMovement.ToNationForge(forgeNation)):
                return False
        return cls.OpenForge()

    @classmethod
    def OpenForge(cls):
        Logger.Log("+=+=+ OpenForge +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("forge.step_opening"))
        SendKey(Key.Interact)
        while not IsInScreen(Game.UI.FORGE_TITLE, 100):
            SendKey(Key.Jump)
        Sleep(200)
        return True

    @classmethod
    def DoForge(cls):
        Logger.Log("+=+=+ DoForge +=+=+", LogLevel.DEBUG)
        if not IsInScreen(Game.UI.FORGE_TITLE, 100):
            Logger.Log("DoForge: the forge menu is not open", LogLevel.DEBUG)
            return False
        StatusOverlay.Step(Locale.Get("forge.step_claiming"))
        # If there are things forged
        if cls.EXCLAMATION.Wait(201, 0, LoggerModule.LOG_WAIT):
            # Select "Forge Queue" tab
            if cls.QUEUE_TAB.Wait(101, 0, LoggerModule.LOG_WAIT):
                ClickWhile(cls.QUEUE_TAB, cls.QUEUE_TAB)
            # Claim all
            if cls.CLAIM_ALL.Wait(102, 0, LoggerModule.LOG_WAIT):
                if ClickUntil(cls.CLAIM_ALL, Confirm.OPTIONS_1, 1000, raiseOnTimeout=False):
                    Back.Once()
        StatusOverlay.Step(Locale.Get("forge.step_crafting"))
        # Select "Materials" tab
        if cls.MATERIALS_TAB.Wait(502, 0, LoggerModule.LOG_WAIT):
            ClickWhile(cls.MATERIALS_TAB, cls.MATERIALS_TAB, clickDelay=300)
            Sleep(200)
        # Select "Mystic Enhancement Ore"
        Click(cls.MYSTIC_ORE)
        # Check if you can craft anything
        if cls.ZERO_CHECK.Wait(303, 0, LoggerModule.LOG_WAIT):
            Logger.Log("Can't craft!", LogLevel.DEBUG)
        else:
            Logger.Log("Crafting!", LogLevel.DEBUG)
            if not ClickUntil(Confirm.BOTTOM_RIGHT, cls.ZERO_CHECK, 500, raiseOnTimeout=False):
                Logger.Log("DoForge: crafting did not reach zero", LogLevel.DEBUG)
                Back.Once()
                return False
            Lock.UpdateLock(Lock.FORGE_QUEUE)
        Back.Once()
        return True
