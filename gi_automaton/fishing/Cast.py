import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from automaton_commons.worker.SendInput import Mouse
from gi_automaton.fishing.aim.AimCast import AimedCast
from gi_automaton.fishing.Detector import Hud

# Every cast, the first one included, is the same press: hold for CastTuning.holdS and pull the aim
# CastTuning.down mouse counts down in one even move, since the aim circle starts too far out.
# The bait-in-water icon ("casting") does not match at every resolution, so a cast is known by the ready
# rod going away, not by that icon showing up.

# After the HUD turns ready. The first cast of a run only waits for the HUD to settle; after a reel the catch
# toast and the rod coming back up take longer (at 1.5 s the game ignored the click).
FIRST_CAST_SETTLE_S = 0.5
CAST_SETTLE_S = 2.5
# Still ready this long after a cast: it did not take, cast again. Longer than the HUD's 2 s hysteresis.
CAST_RETRY_S = 6.0
MAX_FAILED_CASTS = 3
MIN_CLICK_S = 0.05
# The aim circle shows up this long into a hold; the pull starts then.
AIM_START_S = 0.3
MOVE_STEP_S = 0.02


@dataclass(frozen=True, slots=True)
class CastTuning:
    holdS: float = 1.0
    down: int = 0  # mouse counts, negative = up
    aim: bool = False  # steer the cast onto a fish (AimCast); down is then the pull when no fish shows up


class AutoCaster:
    # Fed every HUD read; decides when to cast. The cast itself blocks the bot thread for the hold.

    def __init__(self, mouse: Mouse, stop: threading.Event, log: Callable[[str, str], None],
                 tuning: CastTuning = CastTuning(), aimed: AimedCast | None = None) -> None:
        self._mouse = mouse
        self._aimed = aimed
        self._stop = stop
        self._log = log
        self._tuning = tuning
        self.gaveUp = False
        self.baitOutSince: float | None = None  # the ready rod went away and no bite yet
        self._previous = Hud.UNKNOWN
        self._readySince: float | None = None
        self._castAt: float | None = None
        self._failed = 0
        self._reeled = False  # a reel happened since the last cast

    def Due(self, state: Hud, now: float) -> bool:
        if (self._previous == Hud.READY) and (state != Hud.READY):
            self._OnLeftReady(state, now)
        self._previous = state
        if state == Hud.REEL:
            self.baitOutSince = None
            self._reeled = True
        if state != Hud.READY:
            self._readySince = None
            return False
        self.baitOutSince = None
        if self._readySince is None:
            self._readySince = now
        return self._CastDue(now)

    def Perform(self, now: float) -> None:
        self._castAt = now
        self._reeled = False
        if self._aimed is not None:
            self._log("INFO", "casting: aiming at a fish")
            self._aimed.Cast(self._tuning.down)
            # Steering can take seconds; the retry wait runs from the release
            self._castAt = time.perf_counter()
            return
        holdS = max(MIN_CLICK_S, self._tuning.holdS)
        moves = _EvenPull(self._tuning.down, holdS)
        self._log("INFO", f"casting: hold {holdS:.2f} s, down {self._tuning.down}")
        if not self._mouse.Down():
            return
        pressed = time.perf_counter()
        try:
            # Waits run against the press time so the ~15 ms timer granularity cannot stretch the hold.
            for offset, dy in moves:
                if self._stop.wait(max(0.0, (pressed + offset) - time.perf_counter())):
                    return
                self._mouse.Move(0, dy)
            self._stop.wait(max(0.0, (pressed + holdS) - time.perf_counter()))
        finally:
            self._mouse.Up()

    def Pause(self) -> None:
        self._readySince = None
        self._castAt = None
        self.baitOutSince = None

    def _CastDue(self, now: float) -> bool:
        settleS = CAST_SETTLE_S if self._reeled else FIRST_CAST_SETTLE_S
        if (now - self._readySince) < settleS:
            return False
        if (self._castAt is not None) and ((now - self._castAt) < CAST_RETRY_S):
            return False
        if self._castAt is not None:
            self._failed += 1
            self._log("WARNING", f"the cast did not take ({self._failed}/{MAX_FAILED_CASTS})")
            if self._failed >= MAX_FAILED_CASTS:
                self.gaveUp = True
                return False
        return True

    def _OnLeftReady(self, state: Hud, now: float) -> None:
        self._castAt = None
        self._failed = 0
        if state != Hud.REEL:
            self.baitOutSince = now


def _EvenPull(vertical: int, holdS: float) -> list[tuple[float, int]]:
    # (seconds after the press, counts): vertical spread evenly from AIM_START_S to the release.
    span = holdS - AIM_START_S
    if (vertical == 0) or (span <= 0):
        return []
    steps = max(1, int(span / MOVE_STEP_S))
    moves = []
    sent = 0
    for index in range(1, steps + 1):
        target = int((vertical * index) / steps)
        if target != sent:
            moves.append((AIM_START_S + ((span * (index - 1)) / steps), target - sent))
        sent = target
    return moves
