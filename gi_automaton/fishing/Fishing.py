from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.lifecycle.AppBootstrap import AppBootstrap
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton.fishing.App import ExitCode, Session
from gi_automaton.fishing.Bot import Phase
from gi_automaton.fishing.FishingBait import FishingBait
from gi_automaton.fishing.FishingOverlay import FishingOverlay
from gi_automaton.fishing.FishingSpot import FishingSpot
from gi_automaton.fishing.Options import Options
from gi_automaton.ui_navigation.WorldClock import WorldClock
from yorha import Checkpoint, Hotkey, RequestStop, Sleep, WinExist

# Basic: the bot (fishing/Bot.py) only plays the reel minigame; the player casts and changes bait.
# Advanced: fishes on its own: the bot casts whenever the rod is ready (a short hold that pulls the aim
# down) and plays the reel minigame on a bite. After 20 s with no bite this switches to the next bait the pond
# takes; once every bait went without a bite the pond is empty: it leaves the spot, skips the clock to the other
# half of the day (which refills the pond once a day), comes back and fishes again. The second empty pond ends the
# run. This side reads no pixel while the bot runs.
# Auto aim (beta): Advanced, with each cast steered onto a fish (OpenCV, fishing/aim); CAST_DOWN is then
# only the pull of a cast with no fish in sight.
# Inspired by Genshin-fishing by Nigh, whose HUD templates it uses (see fishing/CREDITS.txt).


class Fishing:

    POLL_MS = 100
    # Every cast holds this long and pulls the aim this many mouse counts down (negative = up) in one even move:
    # the aim circle starts too far out.
    CAST_HOLD_MS = 1000
    CAST_DOWN = 400

    # The day/night switch refills a pond once per daily reset
    POND_REFILLS = 1

    # No "~": the press must not reach the game, where F8 may toggle the XXMI mods
    STOP_KEY = "F8"
    STOP_GRACE_MS = 3000

    PHASE_STEPS = {
        Phase.SEARCHING: "fishing.step_searching",
        Phase.WAITING_CAST: "fishing.step_waiting_cast",
        Phase.CASTING: "fishing.step_casting",
        Phase.WAITING_BITE: "fishing.step_waiting_bite",
        Phase.REELING: "fishing.step_reeling",
        Phase.PAUSED: "fishing.step_paused",
    }
    BASIC_WAITING_CAST_STEP = "fishing.step_basic_waiting_cast"

    _armed = False
    _session: Session | None = None
    _reels = 0
    _reelsBefore = 0
    _noBite = False
    _autoCast = False
    _aim = False

    # The player casts; the bot reels every bite until F8
    @classmethod
    def RunBasic(cls):
        gameHwnd = cls._Prepare(False, False)
        if not gameHwnd:
            return
        cls._reels = 0
        cls._reelsBefore = 0
        try:
            cls._Fish(gameHwnd)
        finally:
            FishingOverlay.Stop()

    @classmethod
    def RunAdvanced(cls):
        cls._RunAuto(False)

    @classmethod
    def RunAutoAim(cls):
        cls._RunAuto(True)

    @classmethod
    def _RunAuto(cls, aim):
        gameHwnd = cls._Prepare(True, aim)
        if not gameHwnd:
            return
        try:
            cls._FishPond(gameHwnd)
        finally:
            FishingOverlay.Stop()

    @classmethod
    def _FishPond(cls, gameHwnd):
        if not FishingSpot.EnsureFishing():
            return
        cls._reels = 0
        refills = 0
        FishingBait.ForgetFailed()
        while True:
            Checkpoint()
            cls._reelsBefore = cls._reels
            if not cls._Fish(gameHwnd):
                return
            bait = FishingBait.SwitchAfterNoBite()
            if bait == FishingBait.SWITCHED:
                continue
            if bait == FishingBait.FAILED:
                return
            if refills >= cls.POND_REFILLS:
                cls._Exhausted()
                return
            refills += 1
            if not cls._RefillPond():
                return
            FishingBait.ForgetFailed()

    # The game window, 0 when fishing cannot start
    @classmethod
    def _Prepare(cls, autoCast, aim):
        if cls.IsRunning():
            Logger.Log("Fishing: already running, ignoring the second start.", LogLevel.WARN)
            return 0
        StatusOverlay.Step(Locale.Get("fishing.step_starting"))
        gameHwnd = WinExist(f"ahk_pid {FileHelper.GetGamePID()}")
        if not gameHwnd:
            Logger.Log("Fishing: the game window was not found.", LogLevel.ERROR)
            return 0
        cls._Arm()
        cls._autoCast = autoCast
        cls._aim = aim
        return gameHwnd

    # One bot run; true when it ended with no bite.
    @classmethod
    def _Fish(cls, gameHwnd):
        cls._noBite = False
        try:
            if cls._Launch(gameHwnd):
                cls._Watch()
        finally:
            cls._StopBot()
        return cls._noBite

    @classmethod
    def _RefillPond(cls):
        Logger.Log("Fishing: the pond is empty, switching the time of day to refill it.", LogLevel.INFO)
        return FishingSpot.Leave() and WorldClock.SkipToOtherHalf() and FishingSpot.Enter()

    # The pond emptied again after its daily refill: put the rod away and tell the player.
    @classmethod
    def _Exhausted(cls):
        Logger.Log("Fishing: the pond is empty again, exhausted for today.", LogLevel.INFO)
        FishingSpot.Leave()
        message = Locale.Get("fishing.exhausted.message")
        StatusOverlay.Step(message)
        GuiBridge.Alert(message, Locale.Get("fishing.exhausted.title"))

    @classmethod
    def IsRunning(cls):
        return cls._session is not None

    @classmethod
    def _Arm(cls):
        if cls._armed:
            return
        cls._armed = True
        StatusOverlay.AddField("fishing_reels", lambda: Fishing._ReelsText())

    @classmethod
    def _Launch(cls, gameHwnd):
        if cls._autoCast:
            Logger.Log(f"Fishing: starting the bot (cast hold {cls.CAST_HOLD_MS} ms, down {cls.CAST_DOWN}"
                       f", aim at fish {'on' if cls._aim else 'off'}).", LogLevel.INFO)
        else:
            Logger.Log("Fishing: starting the bot, reeling only.", LogLevel.INFO)
        options = Options(gameHwnd, cls._autoCast, cls.CAST_HOLD_MS, cls.CAST_DOWN, cls._aim)
        session = Session(options)
        if not session.Start():
            code, reason = session.Result()
            Logger.Log(f"Fishing: the bot exited before it was ready: code {int(code)} ({reason}).", LogLevel.ERROR)
            return False
        cls._session = session
        Hotkey(cls.STOP_KEY, lambda *_: RequestStop(), "On")
        AppBootstrap.LockHotkeysTo([cls.STOP_KEY])
        return True

    @classmethod
    def _Watch(cls):
        shown = None
        while cls._KeepWatching():
            cls._ReadStats()
            phase = cls._session.CurrentPhase()
            if phase != shown:
                shown = phase
                text = cls._PhaseStep(shown)
                StatusOverlay.Step(Locale.Get("fishing.step_with_stop_key").format(step=text, key=cls.STOP_KEY))
            Sleep(cls.POLL_MS)

    # True while the bot runs; logs why it ended otherwise.
    @classmethod
    def _KeepWatching(cls):
        session = cls._session
        if session.IsRunning():
            return True
        code, reason = session.Result()
        Logger.Log(f"Fishing: the bot stopped ({reason}, code {int(code)}).", LogLevel.INFO)
        cls._noBite = (code == ExitCode.NO_BITE)
        return False

    # A stop or a reload raises out of the watch's Sleep: the bot ends here and lets go of the mouse.
    @classmethod
    def _StopBot(cls):
        session = cls._session
        if session is None:
            return
        StatusOverlay.Step(Locale.Get("fishing.step_stopping"))
        session.Stop()
        if not session.Join(cls.STOP_GRACE_MS / 1000):
            Logger.Log("Fishing: the bot did not stop in time.", LogLevel.WARN)
        cls._ReadStats()
        cls._session = None
        AppBootstrap.UnlockHotkeys()
        Hotkey(cls.STOP_KEY, lambda *_: RequestStop(), "Off")

    @classmethod
    def _ReadStats(cls):
        cls._reels = cls._reelsBefore + cls._session.Reels()

    @classmethod
    def _PhaseStep(cls, phase):
        if (not cls._autoCast) and (phase == Phase.WAITING_CAST):
            return Locale.Get(cls.BASIC_WAITING_CAST_STEP)
        return Locale.Get(cls.PHASE_STEPS[phase])

    @classmethod
    def _ReelsText(cls):
        return Locale.Get("fishing.field_reels").format(count=cls._reels) if cls.IsRunning() else ""
