import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

import mss

from automaton_commons.worker.Capture import GrabFrame
from automaton_commons.worker.Region import Region
from automaton_commons.worker.SendInput import Mouse
from gi_automaton.fishing.aim.AimCast import AimedCast
from gi_automaton.fishing.Cast import MAX_FAILED_CASTS, AutoCaster, CastTuning
from gi_automaton.fishing.Detector import FindBarRow, FindMarkers, Hud, HudTracker, Markers
from gi_automaton.fishing.Geometry import FishingGeometry, Rect
from gi_automaton.fishing.Matcher import AsHaystack, Template
from gi_automaton.fishing.Reel import NextTickWait, ReelController


class Phase(Enum):
    SEARCHING = "searching"  # no fishing HUD seen
    WAITING_CAST = "waiting_cast"
    CASTING = "casting"
    WAITING_BITE = "waiting_bite"
    REELING = "reeling"
    PAUSED = "paused"  # the game has no focus


HUD_PHASES = {Hud.UNKNOWN: Phase.SEARCHING, Hud.READY: Phase.WAITING_CAST, Hud.CASTING: Phase.WAITING_BITE}
# Slow while nothing happens; fast once the rod is ready (the cast) or the bait is in the water (the bite).
POLL_S = {Phase.SEARCHING: 0.8, Phase.WAITING_CAST: 0.2, Phase.WAITING_BITE: 0.2}
PAUSE_POLL_S = 0.5
BITE_TICK_S = 0.040
# After a bite with no bar in sight this long, the reel is given up.
BAR_TIMEOUT_S = 6.0
BLACK_TIMEOUT_S = 3.0
# The bait in the water this long with no bite ends the run: the pond is empty or the bait is wrong.
BITE_TIMEOUT_S = 20.0


@dataclass(frozen=True, slots=True)
class Layout:
    geometry: FishingGeometry
    templates: dict[str, Template]


class _ReelStats:
    def __init__(self, started: float) -> None:
        self.started = started
        self.ticks = 0
        self.totalS = 0.0
        self.worstS = 0.0

    def Add(self, detectionS: float) -> None:
        self.ticks += 1
        self.totalS += detectionS
        self.worstS = max(self.worstS, detectionS)

    def Summary(self, now: float) -> str:
        averageMs = (self.totalS / self.ticks * 1000) if self.ticks else 0.0
        return (f"{now - self.started:.1f} s, {self.ticks} ticks, detection avg {averageMs:.1f} ms, "
                f"worst {self.worstS * 1000:.1f} ms")


class FishingBot:
    # Runs on its own thread; the launcher only reads phase/reels.

    def __init__(
        self,
        layout: Layout,
        mouse: Mouse,
        log: Callable[[str, str], None],
        autoCast: bool,
        castTuning: CastTuning,
        onCrash: Callable[[BaseException], None],
        onBlack: Callable[[], None],
        onFinished: Callable[[str], None],
        onNoBite: Callable[[str], None],
    ) -> None:
        self._layout = layout
        self._layoutLock = threading.Lock()
        self._mouse = mouse
        self._log = log
        self._onCrash = onCrash
        self._onBlack = onBlack
        self._onFinished = onFinished
        self._onNoBite = onNoBite
        # Without it the player casts and the bot only reels (no cast, no bite timeout)
        self._autoCast = autoCast
        self._hud = HudTracker(layout.templates)
        self._controller = ReelController()
        self._stop = threading.Event()
        aimed = AimedCast(mouse, self._stop, log, self._Client) if castTuning.aim else None
        self._caster = AutoCaster(mouse, self._stop, log, castTuning, aimed)
        self._thread = threading.Thread(target=self._Run, name="fishing-bot", daemon=True)
        self.phase = Phase.SEARCHING
        self.reels = 0
        self._barY: int | None = None
        self._markers = Markers()
        self._reel: _ReelStats | None = None
        self._skipBite = False
        self._blackSince: float | None = None

    def Start(self) -> None:
        self._thread.start()

    def Stop(self) -> None:
        self._stop.set()
        self._thread.join()
        self._mouse.ReleaseAll()

    def _Client(self) -> Region:
        with self._layoutLock:
            return self._layout.geometry.client

    def SetLayout(self, layout: Layout) -> None:
        with self._layoutLock:
            self._layout = layout
            self._hud = HudTracker(layout.templates)
            self._barY = None
            self._markers = Markers()
            self._reel = None
            self.phase = Phase.SEARCHING
        self._mouse.ReleaseAll()

    def _Run(self) -> None:
        try:
            with mss.MSS() as sct:
                while not self._stop.is_set():
                    waitS = self._Tick(sct)
                    if self.phase == Phase.REELING:
                        time.sleep(max(0.0, waitS))
                    else:
                        self._stop.wait(waitS)
        except Exception as exc:
            self._onCrash(exc)
        finally:
            self._mouse.ReleaseAll()

    def _Tick(self, sct) -> float:
        with self._layoutLock:
            layout = self._layout
        if not self._mouse.EnsureFocus():
            if self.phase == Phase.REELING:
                self._EndReel("focus_lost", counted=False)
            if self.phase != Phase.PAUSED:
                self._log("INFO", "paused: the game lost focus")
            self.phase = Phase.PAUSED
            self._caster.Pause()
            return PAUSE_POLL_S
        if self.phase == Phase.REELING:
            return self._ReelTick(sct, layout)
        return self._WatchTick(sct, layout)

    def _Grab(self, sct, layout: Layout, rect: Rect):
        frame = GrabFrame(sct, layout.geometry.Area(rect))
        self._CheckBlack(frame.pixels, frame.capturedAt)
        return AsHaystack(frame.pixels), frame.capturedAt

    def _ReadHud(self, sct, layout: Layout) -> Hud:
        rect = layout.geometry.Area(self._hud.SearchRect(layout.geometry)).rect
        haystack, now = self._Grab(sct, layout, rect)
        before = self._hud.state
        bitePossible = (self._caster.baitOutSince is not None) or (self.phase == Phase.REELING)
        state = self._hud.Update(haystack, rect, now, bitePossible)
        if state != before:
            self._log("VERBOSE", f"HUD {before.value} -> {state.value}")
        return state

    def _WatchTick(self, sct, layout: Layout) -> float:
        state = self._ReadHud(sct, layout)
        now = time.perf_counter()
        castDue = self._caster.Due(state, now) and self._autoCast
        if state == Hud.REEL:
            if not self._skipBite:
                self._StartReel()
                return BITE_TICK_S
            state = Hud.CASTING
        else:
            self._skipBite = False
        if castDue:
            self.phase = Phase.CASTING
            self._caster.Perform(now)
            return POLL_S[Phase.WAITING_BITE]
        if self._caster.gaveUp:
            self._onFinished(f"the cast did not take {MAX_FAILED_CASTS} times")
        baitOutSince = self._caster.baitOutSince
        if baitOutSince is None:
            self.phase = HUD_PHASES[state]
        else:
            # The bait-in-water icon does not match everywhere; the ready rod going away is what counts.
            self.phase = Phase.WAITING_BITE
            if self._autoCast and ((now - baitOutSince) >= BITE_TIMEOUT_S):
                self._onNoBite(f"no bite for {BITE_TIMEOUT_S:.0f} s")
        return POLL_S[self.phase]

    def _StartReel(self) -> None:
        self.phase = Phase.REELING
        self._controller.Reset()
        self._barY = None
        self._markers = Markers()
        self._reel = _ReelStats(time.perf_counter())
        self._log("INFO", "bite: reeling")
        # Upstream presses on the bite to hook the fish, then keeps clicking until the bar shows.
        self._mouse.Down()

    def _ReelTick(self, sct, layout: Layout) -> float:
        started = time.perf_counter()
        if self._barY is None:
            self._AcquireBar(sct, layout)
        else:
            self._Track(sct, layout)
        detectionS = time.perf_counter() - started
        if self._reel is not None:
            self._reel.Add(detectionS)
        return NextTickWait(detectionS)

    def _AcquireBar(self, sct, layout: Layout) -> None:
        rect = layout.geometry.Area(layout.geometry.BarRect()).rect
        haystack, now = self._Grab(sct, layout, rect)
        barY = FindBarRow(haystack, rect, layout.templates["bar"])
        if barY is not None:
            self._mouse.Up()
            self._barY = barY
            self._log("VERBOSE", f"bar at y {barY}")
            return
        if self._mouse.IsHeld():
            self._mouse.Up()
        else:
            self._mouse.Down()
        if (self._reel is not None) and ((now - self._reel.started) > BAR_TIMEOUT_S):
            self._log("WARNING", f"no reel bar {BAR_TIMEOUT_S:.0f} s after the bite")
            self._EndReel("no_bar", counted=False)
            # The bite icon may still be up; a new reel waits until the HUD shows something else.
            self._skipBite = True

    def _Track(self, sct, layout: Layout) -> None:
        band = layout.geometry.BandRect(self._barY)
        haystack, _ = self._Grab(sct, layout, band)
        markers = FindMarkers(haystack, band, layout.geometry, layout.templates, self._markers)
        self._markers = markers
        hold = self._controller.Decide(markers)
        if hold is None:
            self._mouse.Up()
            if self._ReadHud(sct, layout) != Hud.REEL:
                self._EndReel("done", counted=True)
        elif hold:
            self._mouse.Down()
        else:
            self._mouse.Up()

    def _EndReel(self, reason: str, counted: bool) -> None:
        self._mouse.Up()
        now = time.perf_counter()
        summary = self._reel.Summary(now) if (self._reel is not None) else ""
        if counted:
            self.reels += 1
        self._log("INFO", f"reel ended ({reason}), {self.reels} so far: {summary}")
        self._reel = None
        self._barY = None
        self._markers = Markers()
        self.phase = HUD_PHASES.get(self._hud.state, Phase.SEARCHING)

    def _CheckBlack(self, pixels, now: float) -> None:
        if pixels[:, :, :3].any():
            self._blackSince = None
            return
        if self._blackSince is None:
            self._blackSince = now
        elif (now - self._blackSince) >= BLACK_TIMEOUT_S:
            self._onBlack()
