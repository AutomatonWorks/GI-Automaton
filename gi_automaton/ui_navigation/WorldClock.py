from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, GetGameClientSize, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseMove, Send
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back
from yorha import Checkpoint, TickCount
from yorha.vision.PixelGroup import AllOf

# The world clock (Paimon menu, left column under the mail): skips the time of day forward.
# The dial runs 12:00 at the top, 18:00 right, 00:00 bottom and 06:00 left; the hand only turns clockwise
# and the game needs more than 30 min. Dragging from the hands' hub straight to a point on the dial sets the
# hand there. QHD measured on full 3440x1440 captures; FHD is derived from them, unverified.


class WorldClock:

    BUTTON = PixelDef("", Position.L, AspectRatio.U, "WorldClock.BUTTON", {
        Resolution.FHD: [120, 716, Offset.NONE],
        Resolution.QHD: [160, 955, Offset.NONE],
    })
    # White 12:00 dot on top of the dial, only on the clock screen
    DIAL_TOP_DOT = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "WorldClock.DIAL_TOP_DOT", {
        Resolution.FHD: [1879, 333, Offset.NONE],
        Resolution.QHD: [2532, 444, Offset.NONE],
    })
    # The four icons around the dial (noon sun, sunrise, sunset, moon) are grey (ICON_OFF) far from their hour and
    # lit, fully or faintly, near it: 18:0x lights the sunset alone, 20:00 the sunset and the moon, 10:00 the
    # sunrise and the sun. At most two are lit, so two grey ones also mean the screen finished fading in.
    ICON_OFF = "0x9C9994"
    NOON_ICON = PixelDef(ICON_OFF, Position.R, AspectRatio.U, "WorldClock.NOON_ICON", {
        Resolution.FHD: [1878, 258, Offset.NONE],
        Resolution.QHD: [2531, 344, Offset.NONE],
    })
    SUNRISE_ICON = PixelDef(ICON_OFF, Position.R, AspectRatio.U, "WorldClock.SUNRISE_ICON", {
        Resolution.FHD: [1635, 502, Offset.NONE],
        Resolution.QHD: [2207, 669, Offset.NONE],
    })
    SUNSET_ICON = PixelDef(ICON_OFF, Position.R, AspectRatio.U, "WorldClock.SUNSET_ICON", {
        Resolution.FHD: [2121, 505, Offset.NONE],
        Resolution.QHD: [2855, 673, Offset.NONE],
    })
    MOON_ICON = PixelDef(ICON_OFF, Position.R, AspectRatio.U, "WorldClock.MOON_ICON", {
        Resolution.FHD: [1890, 751, Offset.NONE],
        Resolution.QHD: [2546, 1001, Offset.NONE],
    })
    # Hub of the hands, halfway between the 12:00 and 00:00 dots
    DIAL_CENTER = PixelDef("", Position.R, AspectRatio.U, "WorldClock.DIAL_CENTER", {
        Resolution.FHD: [1879, 501, Offset.NONE],
        Resolution.QHD: [2532, 668, Offset.NONE],
    })
    # Confirm, only shown once the hand moved far enough: two points of the cream button (cream markers only,
    # white and dark pixels match the world too often)
    CONFIRM_PILL = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "WorldClock.CONFIRM_PILL", {
        Resolution.FHD: [1811, 1019, Offset.NONE],
        Resolution.QHD: [2442, 1359, Offset.NONE],
    })
    CONFIRM_PILL_END = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "WorldClock.CONFIRM_PILL_END", {
        Resolution.FHD: [2005, 1019, Offset.NONE],
        Resolution.QHD: [2700, 1359, Offset.NONE],
    })
    CONFIRM = AllOf(CONFIRM_PILL, CONFIRM_PILL_END)
    CONFIRM_BUTTON = PixelDef("", Position.R, AspectRatio.U, "WorldClock.CONFIRM_BUTTON", {
        Resolution.FHD: [1954, 1019, Offset.NONE],
        Resolution.QHD: [2632, 1359, Offset.NONE],
    })

    # Drag from the hub this far sideways (QHD px) and this far down (night) or up (day): a few minutes past
    # 18:00 or 06:00. Close to the switch that is under the game's 30 min, so the second try goes further.
    DRAG_REACH_QHD = 150
    DRAG_SLANTS_QHD = [8, 45]
    DRAG_SPEED = 5
    # A faintly lit moon (0x9CA4A6) is out of it, the sunrise at 18:0x (0x9F9C94) is in
    ICON_OFF_VARIATION = 5
    MIN_ICONS_OFF = 2
    SCREEN_TIMEOUT_MS = 5000
    # One look: PixelColor.Wait(0) waits forever, it is not a single check
    CHECK_ONCE_MS = 1
    SKIP_TIMEOUT_MS = 30000
    VARIATION = 10

    # Skips to just past 18:00 if it is day or just past 06:00 if it is night. From the open world; back there after.
    @classmethod
    def SkipToOtherHalf(cls):
        StatusOverlay.Step(Locale.Get("step.world_clock_opening"))
        if not cls._Open():
            return False
        toNight = not cls.IsNight()
        StatusOverlay.Step(Locale.Get("step.world_clock_skipping_night" if toNight else "step.world_clock_skipping_day"))
        Logger.Log("WorldClock: it is " + ("day, skipping to night" if toNight else "night, skipping to day") + ".",
                   LogLevel.INFO)
        if not cls._DragUntilConfirm(toNight):
            Logger.Log("WorldClock: no Confirm button after dragging the hand.", LogLevel.ERROR)
            return False
        Click(cls.CONFIRM_BUTTON)
        if not cls._WaitSkip():
            Logger.Log("WorldClock: the time skip was not seen to end.", LogLevel.ERROR)
            return False
        Logger.Log("WorldClock: time skipped.", LogLevel.INFO)
        return cls._BackToWorld()

    # Night when the moon is lit, or the sunset without the noon sun (16:00 lights both). On the clock screen.
    @classmethod
    def IsNight(cls):
        if not cls._WaitIconsSettled():
            Logger.Log("WorldClock: the dial icons never settled, reading them anyway.", LogLevel.WARN)
        noon = cls._IsLit(cls.NOON_ICON)
        sunrise = cls._IsLit(cls.SUNRISE_ICON)
        sunset = cls._IsLit(cls.SUNSET_ICON)
        moon = cls._IsLit(cls.MOON_ICON)
        Logger.Log(f"WorldClock: lit icons: noon={int(noon)} sunrise={int(sunrise)} sunset={int(sunset)} moon={int(moon)}.",
                   LogLevel.DEBUG)
        return moon or (sunset and not noon)

    @classmethod
    def _IsLit(cls, icon):
        return not icon.Wait(cls.CHECK_ONCE_MS, cls.ICON_OFF_VARIATION, False)

    @classmethod
    def _WaitIconsSettled(cls):
        icons = [cls.NOON_ICON, cls.SUNRISE_ICON, cls.SUNSET_ICON, cls.MOON_ICON]
        deadline = TickCount() + cls.SCREEN_TIMEOUT_MS
        while True:
            Checkpoint()
            off = 0
            for icon in icons:
                off += 0 if cls._IsLit(icon) else 1
            if off >= cls.MIN_ICONS_OFF:
                return True
            if TickCount() >= deadline:
                return False

    @classmethod
    def _Open(cls):
        if not IsInScreen(Game.UI.IN_GAME, 20000):
            Logger.Log("WorldClock: not in the open world.", LogLevel.ERROR)
            return False
        if not SendKeyUntil("Esc", Game.PaimonMenu.RETURN_ICON, cls.SCREEN_TIMEOUT_MS, 2):
            Logger.Log("WorldClock: the Paimon menu did not open.", LogLevel.ERROR)
            return False
        Click(cls.BUTTON)
        if not cls.DIAL_TOP_DOT.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
            Logger.Log("WorldClock: the clock screen did not open.", LogLevel.ERROR)
            return False
        return True

    @classmethod
    def _DragUntilConfirm(cls, toNight):
        for slant in cls.DRAG_SLANTS_QHD:
            cls._Drag(toNight, slant)
            if cls.CONFIRM.Wait(cls.SCREEN_TIMEOUT_MS, cls.VARIATION, LoggerModule.LOG_WAIT):
                return True
        return False

    # Right and down for night (just past 18:00), left and up for day (just past 06:00)
    @classmethod
    def _Drag(cls, toNight, slantQhd):
        scale = GetGameClientSize()[1] / Resolution.QHD
        center = cls.DIAL_CENTER.GetCoords()
        side = 1 if toNight else -1
        endX = int(center[0] + (side * cls.DRAG_REACH_QHD * scale) + 0.5)
        endY = int(center[1] + (side * slantQhd * scale) + 0.5)
        MouseMove(center[0], center[1], 0)
        Send("{LButton down}")
        try:
            MouseMove(endX, endY, cls.DRAG_SPEED)
        finally:
            Send("{LButton up}")

    # The close button hides while the hands turn: wait for it to go, then to come back.
    @classmethod
    def _WaitSkip(cls):
        StatusOverlay.Step(Locale.Get("step.world_clock_waiting"))
        deadline = TickCount() + cls.SCREEN_TIMEOUT_MS
        while Back.NORMAL.Wait(cls.CHECK_ONCE_MS, 0, False):
            if TickCount() >= deadline:
                Logger.Log("WorldClock: the close button never hid, so the time did not start to turn.", LogLevel.ERROR)
                return False
        return Back.NORMAL.Wait(cls.SKIP_TIMEOUT_MS, 0, LoggerModule.LOG_WAIT)

    @staticmethod
    def _BackToWorld():
        try:
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        except ScreenNavError as error:
            Logger.Log(f"WorldClock: could not get back to the open world: {error}", LogLevel.ERROR)
            return False
        return True
