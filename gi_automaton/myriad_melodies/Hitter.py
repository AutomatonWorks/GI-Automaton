import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from gi_automaton.myriad_melodies.detection.Detector import NoteKind

# How often a held key re-checks focus and its planned release.
HOLD_CHECK_INTERVAL_S = 0.016
# Condition waits wake on the ~15.6 ms system tick; the last stretch before a hit is slept, which is precise.
PRECISE_WAIT_S = 0.02


class LaneKeys(Protocol):
    def Down(self, lane: int) -> bool: ...
    def Up(self, lane: int) -> None: ...
    def IsHeld(self, lane: int) -> bool: ...
    def EnsureFocus(self) -> bool: ...
    def ReleaseAll(self) -> None: ...


@dataclass(frozen=True, slots=True)
class _Hit:
    kind: NoteKind
    due: float
    epoch: int
    holdId: int | None


class NoteHitter:
    # One worker per lane runs its hits in order, so a lane key is never driven by two
    # threads. Disabling bumps the epoch: queued hits are dropped, running holds end.
    # A hold is let go at its planned release, which may arrive before or after its press.

    def __init__(
        self,
        keys: LaneKeys,
        laneCount: int,
        tapS: float,
        holdTimeoutS: float,
        log: Callable[[str, str], None],
        onError: Callable[[BaseException], None],
    ) -> None:
        self._keys = keys
        self._tapS = tapS
        self._holdTimeoutS = holdTimeoutS
        self._log = log
        self._onError = onError
        self._cond = threading.Condition()
        self._queues: list[deque[_Hit]] = [deque() for _ in range(laneCount)]
        self._releases: dict[int, float] = {}
        self._enabled = False
        self._stopping = False
        self._epoch = 0
        self._taps = 0
        self._holds = 0
        self._threads = [
            threading.Thread(target=self._RunLane, args=(lane,), name=f"myriad-lane-{lane}", daemon=True)
            for lane in range(laneCount)
        ]

    def Start(self) -> None:
        for thread in self._threads:
            thread.start()

    def Stop(self) -> None:
        with self._cond:
            self._stopping = True
            self._cond.notify_all()
        for thread in self._threads:
            thread.join()

    def SetEnabled(self, enabled: bool) -> None:
        with self._cond:
            if enabled == self._enabled:
                return
            self._enabled = enabled
            if not enabled:
                self._epoch += 1
                for queue in self._queues:
                    queue.clear()
                self._releases.clear()
                self._keys.ReleaseAll()
            self._cond.notify_all()

    def Schedule(self, lane: int, kind: NoteKind, due: float, holdId: int | None = None) -> None:
        with self._cond:
            if self._enabled and not self._stopping:
                self._queues[lane].append(_Hit(kind, due, self._epoch, holdId))
                self._cond.notify_all()

    def ScheduleRelease(self, holdId: int, due: float) -> None:
        with self._cond:
            if self._enabled and not self._stopping:
                self._releases[holdId] = due
                self._cond.notify_all()

    def Counts(self) -> tuple[int, int]:
        with self._cond:
            return self._taps, self._holds

    def _RunLane(self, lane: int) -> None:
        try:
            while True:
                hit = self._NextHit(lane)
                if hit is None:
                    return
                if hit.kind is NoteKind.TAP:
                    self._Tap(lane, hit)
                    continue
                try:
                    self._Hold(lane, hit)
                finally:
                    with self._cond:
                        self._releases.pop(hit.holdId, None)
        except Exception as exc:
            self._keys.ReleaseAll()
            self._onError(exc)

    def _NextHit(self, lane: int) -> _Hit | None:
        queue = self._queues[lane]
        with self._cond:
            while True:
                if self._stopping:
                    return None
                if not queue:
                    self._cond.wait()
                    continue
                remaining = queue[0].due - time.perf_counter()
                if remaining > PRECISE_WAIT_S:
                    self._cond.wait(remaining - PRECISE_WAIT_S)
                    continue
                hit = queue.popleft()
                break
        remaining = hit.due - time.perf_counter()
        if remaining > 0:
            time.sleep(remaining)
        return hit

    def _IsCurrent(self, hit: _Hit) -> bool:
        return (not self._stopping) and (hit.epoch == self._epoch)

    def _Press(self, lane: int, hit: _Hit) -> bool:
        # Under the lock so a gate close cannot slip in between the check and the key down.
        with self._cond:
            if not self._IsCurrent(hit):
                return False
            if not self._keys.Down(lane):
                return False
            if hit.kind is NoteKind.TAP:
                self._taps += 1
            else:
                self._holds += 1
            return True

    def _Tap(self, lane: int, hit: _Hit) -> None:
        if not self._Press(lane, hit):
            return
        time.sleep(self._tapS)
        self._keys.Up(lane)
        self._log("VERBOSE", f"tap lane {lane + 1}")

    def _Hold(self, lane: int, hit: _Hit) -> None:
        if not self._Press(lane, hit):
            return
        started = time.perf_counter()
        try:
            reason = self._WaitRelease(lane, hit, started)
        finally:
            self._keys.Up(lane)
        elapsedMs = round((time.perf_counter() - started) * 1000)
        self._log("VERBOSE", f"hold lane {lane + 1} released after {elapsedMs} ms ({reason})")
        if reason == "timeout":
            self._log("WARNING", f"hold on lane {lane + 1} hit the {round(self._holdTimeoutS * 1000)} ms timeout")

    def _WaitRelease(self, lane: int, hit: _Hit, started: float) -> str:
        deadline = started + self._holdTimeoutS
        while True:
            with self._cond:
                if not self._IsCurrent(hit):
                    return "cancelled"
                releaseAt = self._releases.get(hit.holdId)
            now = time.perf_counter()
            if (releaseAt is not None) and ((releaseAt - now) <= PRECISE_WAIT_S):
                self._SleepUntilRelease(lane, releaseAt, started)
                return "planned"
            if now >= deadline:
                return "timeout"
            if not (self._keys.EnsureFocus() and self._keys.IsHeld(lane)):
                return "focus lost"
            pause = HOLD_CHECK_INTERVAL_S
            if releaseAt is not None:
                pause = min(pause, (releaseAt - now) - PRECISE_WAIT_S)
            self._PauseWhileCurrent(hit, pause)

    def _SleepUntilRelease(self, lane: int, releaseAt: float, started: float) -> None:
        # A key let go within a game frame of its press may not register; a hold lasts at least a tap.
        shortest = started + self._tapS
        if releaseAt < shortest:
            earlyMs = (shortest - releaseAt) * 1000
            self._log("VERBOSE", f"hold lane {lane + 1}: release {earlyMs:.0f} ms too soon, kept down for a tap")
            releaseAt = shortest
        remaining = releaseAt - time.perf_counter()
        if remaining > 0:
            time.sleep(remaining)

    def _PauseWhileCurrent(self, hit: _Hit, seconds: float) -> None:
        # Other lanes notify the shared condition; only a cancel may cut the pause short.
        wakeAt = time.perf_counter() + seconds
        with self._cond:
            while self._IsCurrent(hit):
                remaining = wakeAt - time.perf_counter()
                if remaining <= 0:
                    return
                self._cond.wait(remaining)
