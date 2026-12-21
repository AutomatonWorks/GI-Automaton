from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.dialogue.TwoOptionDialog import TwoOptionDialog
from yorha import TickCount
from yorha.vision.PixelGroup import AllOf

# Bait rotation while fishing: right click opens Select Bait, which lists only the baits this pond takes, as tiles
# centred on the screen. The bait in use has a soft grey glow around its tile; clicking it again opens its item
# description, so it is never clicked. QHD measured on full 3440x1440 captures; FHD is derived.
# The bait can only be changed with the rod raised: after a no-bite timeout the bait is still in the water, and a
# left click reels it in.


# AHK's Round: half away from zero (every value here is positive)
def _Round(value):
    return int(value + 0.5)


class FishingBait:

    SWITCHED = "switched"
    ALL_TRIED = "all_tried"
    FAILED = "failed"

    # The picker's Cancel and Confirm pills are cream (the stop-fishing dialog has slate ones there)
    CANCEL_PILL = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "FishingBait.CANCEL_PILL", {
        Resolution.FHD: [1228, 758, Offset.NONE],
        Resolution.QHD: [1651, 1011, Offset.NONE],
    })
    CONFIRM_PILL = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "FishingBait.CONFIRM_PILL", {
        Resolution.FHD: [1641, 758, Offset.NONE],
        Resolution.QHD: [2201, 1011, Offset.NONE],
    })
    PICKER = AllOf(CANCEL_PILL, CONFIRM_PILL)
    # Rod raised, bait not thrown: the right button of the mouse hint under the bait icon (bottom right) is yellow
    ROD_RAISED = PixelDef("0xFFE92C", Position.R, AspectRatio.U, "FishingBait.ROD_RAISED", {
        Resolution.FHD: [2286, 1029, Offset.NONE],
        Resolution.QHD: [3075, 1372, Offset.NONE],
    })
    CANCEL_BUTTON = PixelDef("", Position.C, AspectRatio.U, "FishingBait.CANCEL_BUTTON", {
        Resolution.FHD: [1090, 756, Offset.NONE],
        Resolution.QHD: [1467, 1008, Offset.NONE],
    })
    # Empty dialog area between the tiles and the buttons. The cursor sits at the screen centre while fishing, on
    # the middle tile when the count is odd, and a hovered tile takes the highlight off the bait in use.
    MOUSE_PARK = PixelDef("", Position.C, AspectRatio.U, "FishingBait.MOUSE_PARK", {
        Resolution.FHD: [928, 645, Offset.NONE],
        Resolution.QHD: [1250, 860, Offset.NONE],
    })

    # Tiles: centred on SLOTS_CENTER_QHD, SLOT_PITCH_QHD apart. The cream count band at TILE_BAND_Y_QHD lies above
    # the count digits, on the selected tile (which grows) too; between two tiles it is the dark panel.
    TILE_BAND_COLOR = "0xE9E5DC"
    SLOTS_CENTER_QHD = 1720
    SLOT_PITCH_QHD = 186
    TILE_BAND_Y_QHD = 758
    TILE_CLICK_Y_QHD = 690
    MAX_SLOTS_PER_SIDE = 6
    # The glow of the selected tile (the bait in use, or a clicked one), searched in a strip right above each tile:
    # no neighbour reaches it. The glow pulses, so the bait in use is the tile it shows on most often over
    # GLOW_SAMPLE_MS.
    IN_USE_GLOW_COLOR = "0x6E7586"
    IN_USE_GLOW_VARIATION = 24
    GLOW_STRIP_QHD = [60, 570, 590]  # [half width around the tile centre, top, bottom]
    GLOW_SAMPLE_MS = 2000
    # The picker takes clicks a moment after it reacts (user, 2026-11-22)
    BAIT_CLICK_DELAY_MS = 250

    SCREEN_TIMEOUT_MS = 5000
    REEL_IN_TIMEOUT_MS = 10000
    CHECK_ONCE_MS = 1
    VARIATION = 10

    # Slots (0-based) whose bait went without a bite. A catch on another bait does not bring their fish back.
    _failed = {}

    # A new run or a refilled pond: every bait gets another go
    @classmethod
    def ForgetFailed(cls):
        cls._failed = {}

    # After a no-bite timeout: marks the bait in use as failed and picks the next one that has not failed, or
    # reports that every bait went without a bite.
    @classmethod
    def SwitchAfterNoBite(cls):
        StatusOverlay.Step(Locale.Get("fishing.step_checking_bait"))
        if not cls._RaiseRod():
            return cls.FAILED
        SendKey("RButton")
        if not cls.PICKER.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("FishingBait: Select Bait did not open after a right click.", LogLevel.ERROR)
            return cls.FAILED
        park = cls.MOUSE_PARK.GetCoords()
        MouseMove(park[0], park[1], 0)
        count = cls._CountSlots()
        if count <= 1:
            return cls._AllTried(count)
        inUse = cls._FindInUse(count)
        if inUse < 0:
            Logger.Log(f"FishingBait: no tile shows the bait in use among {count}.", LogLevel.ERROR)
            cls._Close(cls.CANCEL_BUTTON)
            return cls.FAILED
        cls._failed[inUse] = True
        nextSlot = cls._NextUntried(inUse, count)
        if nextSlot < 0:
            return cls._AllTried(count)
        Logger.Log(f"Fishing: no bite with bait {inUse + 1}, switching to bait {nextSlot + 1} of {count}.",
                   LogLevel.INFO)
        Click(cls._SlotPixel("", cls._SlotCenterQhd(nextSlot, count), cls.TILE_CLICK_Y_QHD), cls.BAIT_CLICK_DELAY_MS)
        # The clicked tile takes the selection glow
        if not cls._GlowStrip(nextSlot, count).Wait(cls.SCREEN_TIMEOUT_MS, cls.IN_USE_GLOW_VARIATION,
                                                    LoggerModule.LOG_WAIT):
            Logger.Log(f"FishingBait: bait {nextSlot + 1} did not take the selection.", LogLevel.ERROR)
            cls._Close(cls.CANCEL_BUTTON)
            return cls.FAILED
        return cls.SWITCHED if cls._Close(TwoOptionDialog.CONFIRM_BUTTON) else cls.FAILED

    @classmethod
    def _AllTried(cls, count):
        Logger.Log(f"Fishing: no bite with any of the {count} bait(s).", LogLevel.INFO)
        return cls.ALL_TRIED if cls._Close(cls.CANCEL_BUTTON) else cls.FAILED

    # The first slot after inUse (wrapping) whose bait has not failed, -1 when all have
    @classmethod
    def _NextUntried(cls, inUse, count):
        for index in range(1, count):
            slot = (inUse + index) % count
            if slot not in cls._failed:
                return slot
        return -1

    # A click with the rod already raised would cast, so it only clicks while the bait is out.
    @classmethod
    def _RaiseRod(cls):
        if cls.ROD_RAISED.Wait(cls.CHECK_ONCE_MS, cls.VARIATION, False):
            return True
        SendKey("LButton")
        if not cls.ROD_RAISED.Wait(cls.REEL_IN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("FishingBait: the rod did not come back up after reeling in the bait.", LogLevel.ERROR)
            return False
        return True

    @classmethod
    def _Close(cls, button):
        Click(button, cls.BAIT_CLICK_DELAY_MS)
        if not cls._WaitGone(cls.PICKER, cls.VARIATION):
            Logger.Log("FishingBait: Select Bait did not close.", LogLevel.ERROR)
            return False
        if not cls.ROD_RAISED.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("FishingBait: the fishing HUD did not come back after Select Bait.", LogLevel.ERROR)
            return False
        return True

    @classmethod
    def _WaitGone(cls, pixel, variation):
        deadline = TickCount() + cls.SCREEN_TIMEOUT_MS
        while pixel.Wait(cls.CHECK_ONCE_MS, variation, False):
            if TickCount() >= deadline:
                return False
        return True

    # The glow fades in with the dialog and pulses: every tile is sampled for GLOW_SAMPLE_MS (longer if none glowed
    # yet, up to SCREEN_TIMEOUT_MS) and the tile that glowed most often wins.
    @classmethod
    def _FindInUse(cls, count):
        hits = [0] * count
        started = TickCount()
        rounds = 0
        while True:
            rounds += 1
            for slot in range(count):
                if cls._GlowStrip(slot, count).Wait(cls.CHECK_ONCE_MS, cls.IN_USE_GLOW_VARIATION, False):
                    hits[slot] += 1
            elapsed = TickCount() - started
            if (elapsed >= cls.SCREEN_TIMEOUT_MS) or ((elapsed >= cls.GLOW_SAMPLE_MS) and (cls._MaxIndex(hits) > 0)):
                break
        best = cls._MaxIndex(hits)
        Logger.Log(f"FishingBait: glow hits per bait over {rounds} samples: {cls._Join(hits)}.", LogLevel.DEBUG)
        return best - 1

    # 1-based index of the largest count, 0 when all are zero
    @staticmethod
    def _MaxIndex(counts):
        best = 0
        for index, value in enumerate(counts, start=1):
            if (value > 0) and ((best == 0) or (value > counts[best - 1])):
                best = index
        return best

    @staticmethod
    def _Join(values):
        return ", ".join(str(value) for value in values)

    @classmethod
    def _GlowStrip(cls, slot, count):
        center = cls._SlotCenterQhd(slot, count)
        strip = cls.GLOW_STRIP_QHD
        return cls._AreaPixel(cls.IN_USE_GLOW_COLOR, center - strip[0], strip[1], center + strip[0], strip[2])

    # An odd count has a tile on the centre line; the count is symmetric, so only the right half is walked.
    @classmethod
    def _CountSlots(cls):
        odd = cls._HasTile(cls.SLOTS_CENTER_QHD)
        firstQhd = cls.SLOTS_CENTER_QHD if odd else (cls.SLOTS_CENTER_QHD + (cls.SLOT_PITCH_QHD / 2))
        right = 0
        for index in range(cls.MAX_SLOTS_PER_SIDE):
            if not cls._HasTile(firstQhd + (index * cls.SLOT_PITCH_QHD)):
                break
            right += 1
        return ((2 * right) - 1) if odd else (2 * right)

    @classmethod
    def _SlotCenterQhd(cls, slot, count):
        return cls.SLOTS_CENTER_QHD + ((slot - ((count - 1) / 2)) * cls.SLOT_PITCH_QHD)

    @classmethod
    def _HasTile(cls, xQhd):
        return cls._SlotPixel(cls.TILE_BAND_COLOR, xQhd, cls.TILE_BAND_Y_QHD).Wait(cls.CHECK_ONCE_MS, cls.VARIATION,
                                                                                    False)

    # Tile positions depend on the bait count, so their pixels are built on the fly (FHD from QHD, centre anchored).
    @classmethod
    def _SlotPixel(cls, color, xQhd, yQhd):
        return PixelDef(color, Position.C, AspectRatio.U, "FishingBait.SLOT", {
            Resolution.FHD: [cls._FhdX(xQhd), _Round(yQhd * 0.75), Offset.NONE],
            Resolution.QHD: [_Round(xQhd), yQhd, Offset.NONE],
        })

    @classmethod
    def _AreaPixel(cls, color, x1Qhd, y1Qhd, x2Qhd, y2Qhd):
        return PixelDef(color, Position.C, AspectRatio.U, "FishingBait.GLOW", {
            Resolution.FHD: [cls._FhdX(x1Qhd), _Round(y1Qhd * 0.75), cls._FhdX(x2Qhd), _Round(y2Qhd * 0.75),
                             Offset.NONE],
            Resolution.QHD: [_Round(x1Qhd), y1Qhd, _Round(x2Qhd), y2Qhd, Offset.NONE],
        })

    @staticmethod
    def _FhdX(xQhd):
        return _Round(1280 + ((xQhd - 1720) * 0.75))
