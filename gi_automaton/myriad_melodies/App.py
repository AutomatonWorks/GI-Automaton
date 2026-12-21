import threading
import traceback
from enum import IntEnum

from automaton_commons.utils.diagnostics.Logger import Logger
from automaton_commons.worker.Capture import FrameCapture
from automaton_commons.worker.GameWindow import MeasureClient, WindowExists, WindowUnavailable
from automaton_commons.worker.SendInput import Keyboard
from gi_automaton.myriad_melodies.Bot import RhythmBot
from gi_automaton.myriad_melodies.detection.Geometry import ComputeGeometry, Geometry
from gi_automaton.myriad_melodies.Options import Options

WINDOW_CHECK_INTERVAL_S = 1.0
LOG_PREFIX = "[Myriad Melodies] "


class ExitCode(IntEnum):
    STOPPED = 0
    CRASHED = 1
    NO_GAME_WINDOW = 3
    BLACK_CAPTURE = 4
    GAME_CLOSED = 5


def Log(level: str, text: str) -> None:
    Logger.Log(LOG_PREFIX + text, level)


def Describe(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def _LogGeometry(geometry: Geometry) -> None:
    client = geometry.client
    lanes = ", ".join(str(geometry.LanePx(lane)) for lane in range(len(geometry.lanesX)))
    Log(
        "INFO",
        f"client {client.width}x{client.height} at ({client.left},{client.top}), scale {geometry.scale:.3f}, "
        f"lanes {lanes}, hit {round(geometry.hitY)}, top {round(geometry.topY)}, "
        f"band {round(geometry.bandTopY)}..{round(geometry.bandBottomY)}",
    )


class Session:
    # One bot run. Its thread watches the game window and ends the bot on the first exit request (from the bot,
    # the window or the launcher's Stop); the launcher opens and closes the gate and reads Counts().

    def __init__(self, options: Options) -> None:
        self.options = options
        self.keyboard = Keyboard(options.gameHwnd, options.keys, Log)
        self.geometry: Geometry | None = None
        self.bot: RhythmBot | None = None
        self._exitLock = threading.Lock()
        self._exited = threading.Event()
        self._exitCode: int | None = None
        self._exitReason = ""
        self._thread = threading.Thread(target=self._Run, name="myriad-session", daemon=True)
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

    def SetGate(self, isOpen: bool) -> None:
        Log("DEBUG", f"gate {'open' if isOpen else 'closed'}")
        self.bot.SetGate(isOpen)

    def Counts(self) -> tuple[int, int]:
        return self.bot.hitter.Counts()

    def Result(self) -> tuple[int, str]:
        return self._exitCode, self._exitReason

    # First reason wins; the bot threads, the window check and the launcher all report here.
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
            self.RequestExit(ExitCode.NO_GAME_WINDOW, str(exc))
            self._LogStopping()
            return False
        self.geometry = ComputeGeometry(client)
        _LogGeometry(self.geometry)
        Log(
            "INFO",
            f"started: hit offset {options.hitOffsetMs} ms, tap {options.tapMs} ms, "
            f"hold timeout {options.holdTimeoutMs} ms",
        )
        capture = FrameCapture(self.geometry, onBlack=self._OnBlack, onError=self._OnCrash, name="myriad-capture")
        self.bot = RhythmBot(options, self.geometry, self.keyboard, capture, Log, self._OnCrash)
        self.bot.Start()
        self._thread.start()
        return True

    def _OnBlack(self) -> None:
        self.RequestExit(ExitCode.BLACK_CAPTURE, "capture stayed black with the gate open")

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
            self.keyboard.ReleaseEveryLane()
        self._LogStopping()

    def _LogStopping(self) -> None:
        code, reason = self.Result()
        level = "INFO" if (code == ExitCode.STOPPED) else "ERROR"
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
                Log("WARNING", f"{exc}; keeping the last geometry")
            return
        self._windowWarned = False
        if client != self.geometry.client:
            self.geometry = ComputeGeometry(client)
            self.bot.SetGeometry(self.geometry)
            _LogGeometry(self.geometry)
