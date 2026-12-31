from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.dailies.CraftingBenchMovement import CraftingBenchMovement
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.screen.Offset import Offset
from gi_automaton.types.DailyNation import DailyNation
from gi_automaton.ui_navigation.Bag import Bag
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.ObtainedPopup import ObtainedPopup
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.locks.Lock import Lock
from gi_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Sleep, TickCount


class CraftingBench:
    TITLE = PixelDef("0xD3BC8E", Position.L, AspectRatio.U, "CraftingBench.TITLE", {
        Resolution.FHD: [126, 41, Offset.NONE],
        Resolution.QHD: [168, 56, Offset.NONE],
    })

    RESIN_AREA = PixelDef("", Position.R, AspectRatio.U, "CraftingBench.RESIN_AREA", {
        Resolution.FHD: [1978, 32, 2086, 64, Offset.NONE],
        Resolution.QHD: [2657, 43, 2812, 86, Offset.NONE],
    })
    CONDENSED_AREA = PixelDef("", Position.R, AspectRatio.U, "CraftingBench.CONDENSED_AREA", {
        Resolution.FHD: [1862, 32, 1918, 64, Offset.NONE],
        Resolution.QHD: [2505, 43, 2575, 86, Offset.NONE],
    })
    SLIDER_MINUS = PixelDef("", Position.C, AspectRatio.U, "CraftingBench.SLIDER_MINUS", {
        Resolution.FHD: [1395, 672, Offset.NONE],
        Resolution.QHD: [1873, 894, Offset.NONE],
    })
    SLIDER_PLUS = PixelDef("", Position.C, AspectRatio.U, "CraftingBench.SLIDER_PLUS", {
        Resolution.FHD: [1932, 672, Offset.NONE],
        Resolution.QHD: [2590, 894, Offset.NONE],
    })

    RESIN_PER_CRAFT = 60
    CONDENSED_CAP = 5
    CRAFTS_NEEDED = 2
    OPEN_TIMEOUT_MS = 15000

    @classmethod
    def OpenCraftingBenchFromAnywhere(cls):
        inFrontOfBench = Bag.DIALOGUE_BOX.Wait(250)
        if not inFrontOfBench:
            StatusOverlay.Step(Locale.Get("craftingbench.step_walking"))
            benchNation = DailyNation.Configured("CraftingBench")
            if (benchNation == DailyNation.DISABLED) or (not CraftingBenchMovement.ToNationCraftingBench(benchNation)):
                return False
        return cls.OpenCraftingBench()

    # Always walks there: after the dailies the character can still stand in front of Katheryne, whose prompt looks
    # like the bench's.
    @classmethod
    def CondenseBeforeEnd(cls):
        Logger.Log("+=+=+ CondenseBeforeEnd +=+=+", LogLevel.DEBUG)
        benchNation = DailyNation.Configured("CraftingBench")
        if benchNation == DailyNation.DISABLED:
            GlobalReport.AddItem("nothing", Report.RESIN, Locale.Get("gui.account_settings.condense_before_stygian.no_bench"))
            return
        StatusOverlay.Step(Locale.Get("craftingbench.step_walking"))
        try:
            if CraftingBenchMovement.ToNationCraftingBench(benchNation) and cls.OpenCraftingBench():
                cls.DoCraftingBench()
                return
        except Exception as err:
            Logger.Log(str(err), LogLevel.ERROR)
        GlobalReport.AddItem("failed", Report.RESIN, Locale.Get("dailies.not_reached"))
        try:
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)

    @classmethod
    def OpenCraftingBench(cls):
        Logger.Log("+=+=+ OpenCraftingBench +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("craftingbench.step_opening"))
        if not WorldMovement.Interact():
            return False
        start = TickCount()
        while not cls.TITLE.Wait(100, 0, LoggerModule.LOG_WAIT):
            if (TickCount() - start) >= cls.OPEN_TIMEOUT_MS:
                Logger.Log("The crafting bench did not open", LogLevel.ERROR)
                return False
            SendKey(Key.Jump)
        Sleep(200)
        return True

    @classmethod
    def DoCraftingBench(cls):
        Logger.Log("+=+=+ DoCraftingBench +=+=+", LogLevel.DEBUG)
        return cls._Craft(cls.CONDENSED_CAP)

    @classmethod
    def DoDailyCraft(cls):
        Logger.Log("+=+=+ DoDailyCraft +=+=+", LogLevel.DEBUG)
        return cls._Craft(cls.CRAFTS_NEEDED - Lock.count(Lock.CRAFT_RESIN))

    @classmethod
    def _Craft(cls, wanted):
        StatusOverlay.Step(Locale.Get("craftingbench.step_reading"))
        resin = Game.ReadNumber(cls.RESIN_AREA, r"\d+\s*/\s*\d+")
        condensed = Game.ReadNumber(cls.CONDENSED_AREA, r"\d+")
        craftable = cls.CONDENSED_CAP
        if (resin >= 0) and (condensed >= 0):
            craftable = min(resin // cls.RESIN_PER_CRAFT, cls.CONDENSED_CAP - condensed)
        crafts = min(craftable, wanted)
        Logger.Log(f"CraftingBench: resin {resin}, condensed {condensed}, crafting {crafts}", LogLevel.DEBUG)

        crafted = 0
        if crafts > 0:
            crafted = cls._CraftBatch(crafts)
        for _ in range(min(crafted, cls.CRAFTS_NEEDED)):
            Lock.UpdateLock(Lock.CRAFT_RESIN)
        StatusOverlay.Step(Locale.Get("step.back_to_game"))
        status = "nothing"
        if crafts > 0:
            status = "done" if (crafted > 0) else "failed"
        detail = Locale.Get("report.resin_crafted").format(
            crafted=crafted, resin=resin, condensed=condensed, cap=cls.CONDENSED_CAP)
        GlobalReport.AddItem(status, Report.RESIN, detail)
        BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        return True

    @classmethod
    def _CraftBatch(cls, crafts):
        StatusOverlay.Step(Locale.Get("craftingbench.step_crafting"))
        for _ in range(cls.CONDENSED_CAP):
            Click(cls.SLIDER_MINUS, 100)
        for _ in range(crafts - 1):
            Click(cls.SLIDER_PLUS, 100)
        SendKey(Key.Interact)
        if not ObtainedPopup.Wait():
            Logger.Log("CraftingBench: no Obtained popup after crafting", LogLevel.DEBUG)
            return 0
        crafted = ObtainedPopup.ReadCount()
        ObtainedPopup.Dismiss()
        if crafted < 0:
            Logger.Log(f"CraftingBench: could not read the Obtained count, assuming {crafts}", LogLevel.DEBUG)
            return crafts
        return crafted
