import threading
import traceback
from enum import IntEnum

from automaton_commons.utils.diagnostics.Logger import Logger
from automaton_commons.worker.GameWindow import MeasureClient, WindowExists, WindowUnavailable
from automaton_commons.worker.Region import Region
from automaton_commons.worker.SendInput import Mouse
from gi_automaton.fishing.Assets import LoadTemplates, MissingTemplates
from gi_automaton.fishing.Bot import FishingBot, Layout, Phase
from gi_automaton.fishing.Cast import CastTuning
from gi_automaton.fishing.Geometry import ComputeGeometry, IsEnabled, IsUpstream, ResolutionName
from gi_automaton.fishing.Options import Options

WINDOW_CHECK_INTERVAL_S = 1.0
LOG_PREFIX = "[Fishing] "


class ExitCode(IntEnum):
    STOPPED = 0
    CRASHED = 1
    NO_GAME_WINDOW = 3
    BLACK_CAPTURE = 4
    GAME_CLOSED = 5
    UNSUPPORTED_RESOLUTION = 10
    MISSING_TEMPLATES = 11
    # The launcher switches the bait or refills the pond (day/night switch) and starts the bot again
    NO_BITE = 12


class LayoutRefused(Exception):
    def __init__(self, code: int, reason: str) -> None:
        super().__init__(reason)
        self.code = code


def Log(level: str, text: str) -> None:
    Logger.Log(LOG_PREFIX + text, level)


def Describe(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def BuildLayout(client: Region) -> Layout:
    name = ResolutionName(client)
    if not IsEnabled(client):
        known = "gated" if IsUpstream(client) else "unknown"
        raise LayoutRefused(ExitCode.UNSUPPORTED_RESOLUTION, f"client {name} is not supported ({known})")
    try:
        templates = LoadTemplates(client)
    except MissingTemplates as exc:
        raise LayoutRefused(ExitCode.MISSING_TEMPLATES, str(exc)) from exc
    return Layout(ComputeGeometry(client), templates)


def _LogLayout(layout: Layout) -> None:
    geometry = layout.geometry
    client = geometry.client
    bar = geometry.BarRect()
    icon = geometry.IconRect()
    Log(
        "INFO",
        f"client {client.width}x{client.height} at ({client.left},{client.top}), diagonal {geometry.diagonal}, "
        f"bar area {bar.left},{bar.top}-{bar.right},{bar.bottom}, icon area {icon.left},{icon.top}-{icon.right},{icon.bottom}",
    )


class Session:
    # One bot run. Its thread watches the game window and ends the bot on the first exit request (from the bot,
    # the window or the launcher's Stop); the launcher reads CurrentPhase() and Reels() and gets the code from Result().

    def __init__(self, options: Options) -> None:
        self.options = options
        self.mouse = Mouse(options.gameHwnd, Log)
        self.client: Region | None = None
        self.bot: FishingBot | None = None
        self._exitLock = threading.Lock()
        self._exited = threading.Event()
        self._exitCode: int | None = None
        self._exitReason = ""
        self._thread = threading.Thread(target=self._Run, name="fishing-session", daemon=True)
        self._windowWarned = False

    # False when the bot did not start; Result() says why.
    def Start(self) -> bool:
        try:
            return self._Open()
        except Exception as exc:
            self._OnCrash(exc)
        self._LogStopping()
        return False

    def Stop(self) -> None:
        self.RequestExit(ExitCode.STOPPED, "stop requested")

    # Waits for the bot to end; False when it is still running at the timeout.
    def Join(self, timeoutS: float) -> bool:
        self._thread.join(timeoutS)
        return not self._thread.is_alive()

    def IsRunning(self) -> bool:
        return self._thread.is_alive()

    def CurrentPhase(self) -> Phase:
        return self.bot.phase

    def Reels(self) -> int:
        return self.bot.reels

    def Result(self) -> tuple[int, str]:
        return self._exitCode, self._exitReason

    # First reason wins; the bot thread, the window check and the launcher all report here.
    def RequestExit(self, code: int, reason: str) -> None:
        with self._exitLock:
            if self._exitCode is None:
                self._exitCode = code
                self._exitReason = reason
        self._exited.set()

    def _Open(self) -> bool:
        options = self.options
        try:
            client = MeasureClient(options.gameHwnd)
        except WindowUnavailable as exc:
            return self._Refuse(ExitCode.NO_GAME_WINDOW, str(exc))
        try:
            layout = BuildLayout(client)
        except LayoutRefused as exc:
            return self._Refuse(exc.code, str(exc))
        _LogLayout(layout)
        if options.aim:
            Log("INFO", f"started, auto-cast aimed at the fish (no fish: down {options.castDown})")
        elif options.autoCast:
            Log("INFO", f"started, auto-cast: hold {options.castHoldMs} ms, down {options.castDown}")
        else:
            Log("INFO", "started, reeling only: the player casts")
        self.client = client
        tuning = CastTuning(options.castHoldMs / 1000, options.castDown, options.aim)
        self.bot = FishingBot(
            layout, self.mouse, Log, options.autoCast, tuning,
            self._OnCrash, self._OnBlack, self._OnFinished, self._OnNoBite,
        )
        self.bot.Start()
        self._thread.start()
        return True

    def _Refuse(self, code: int, reason: str) -> bool:
        self.RequestExit(code, reason)
        self._LogStopping()
        return False

    def _OnBlack(self) -> None:
        self.RequestExit(ExitCode.BLACK_CAPTURE, "capture stayed black")

    def _OnFinished(self, reason: str) -> None:
        self.RequestExit(ExitCode.STOPPED, reason)

    def _OnNoBite(self, reason: str) -> None:
        self.RequestExit(ExitCode.NO_BITE, reason)

    def _OnCrash(self, exc: BaseException) -> None:
        Log("DEBUG", "".join(traceback.format_exception(exc)))
        self.RequestExit(ExitCode.CRASHED, f"unexpected error: {Describe(exc)}")

    def _Run(self) -> None:
        try:
            while not self._exited.wait(WINDOW_CHECK_INTERVAL_S):
                self._CheckWindow()
        except Exception as exc:
            self._OnCrash(exc)
        finally:
            self.bot.Stop()
            self.mouse.ReleaseAll()
        self._LogStopping()

    def _LogStopping(self) -> None:
        code, reason = self.Result()
        level = "INFO" if (code in (ExitCode.STOPPED, ExitCode.NO_BITE)) else "ERROR"
        Log(level, f"stopping: {reason} (code {int(code)})")

    def _CheckWindow(self) -> None:
        if not WindowExists(self.options.gameHwnd):
            self.RequestExit(ExitCode.GAME_CLOSED, "game window closed")
            return
        try:
            client = MeasureClient(self.options.gameHwnd)
        except WindowUnavailable as exc:
            if not self._windowWarned:
                self._windowWarned = True
                Log("WARNING", f"{exc}; keeping the last layout")
            return
        self._windowWarned = False
        if client == self.client:
            return
        try:
            layout = BuildLayout(client)
        except LayoutRefused as exc:
            self.RequestExit(exc.code, str(exc))
            return
        self.client = client
        self.bot.SetLayout(layout)
        _LogLayout(layout)
