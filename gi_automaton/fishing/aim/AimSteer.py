"""Closed-loop aiming: while the cast is held, turn the camera until the landing ring sits on a fish's lead point."""

# The ring stays at a fixed x on screen: turning sideways (mouse x) slides the water under it, and mouse y changes the
# cast distance and the camera pitch. So each axis is steered on its own. How many frame pixels one mouse count moves
# the aim error is not known up front (it depends on the camera distance and the game's sensitivity): the first two
# moves are probes, one per axis, that measure it, and each later move refines it with what that move did.
#
# Moves are measured without the fish, which drift and drop in and out: the water shifts on screen by the tracker's
# camera shift and the ring moves by its own detected position (a median of the last few frames, so one bad read does
# not count), and the aim error changes by the difference of the two. The fish only decide where to aim.
#
# The caller holds the button before the first tick. The steerer releases it to cast only when the ring is on the
# target. Whenever it cannot get there (no fish, the fish out of reach or past the edge of the water, the timeout, a
# camera that does not answer) it never casts blind: it undoes every move it sent, so the aim is back where it started,
# and sets fallBack for the caller to cast its own way.

from collections import deque
from collections.abc import Callable

import numpy as np

from automaton_commons.worker.SendInput import Mouse
from gi_automaton.fishing.aim.AimTracker import MotionTracker
from gi_automaton.fishing.aim.AimTracks import LEAD_PX

# Mouse counts of the first calibration probe on each axis (x, y); a probe that barely moves anything is retried
# doubled, up to MAX_PROBE_COUNTS. Mouse y tilts the camera and moves the ring by nearly the same amount, so its effect
# on the aim is a small difference of two big moves and needs a bigger probe to read cleanly.
PROBE_COUNTS = (60, 150)
MAX_PROBE_COUNTS = 600
# Below this many frame pixels per count a probe is too weak to trust
MIN_PX_PER_COUNT = 0.01
# After a move the game eases the camera, and the cast distance even slower: a move is measured once the ring and
# the water have both stood still (ring within RING_STILL_PX, water within SHIFT_STILL_PX a frame) for STILL_FRAMES
# frames in a row, at least MIN_SETTLE_FRAMES and at most MAX_SETTLE_FRAMES after it
MIN_SETTLE_FRAMES = 2
MAX_SETTLE_FRAMES = 8
STILL_FRAMES = 2
RING_STILL_PX = 1.0
SHIFT_STILL_PX = 0.8
# Flowing water (lava above all) reads as a steady camera drift of up to ~1 px a frame even when the camera is still;
# it is learnt between moves at this rate and taken out of every measured shift
DRIFT_RATE = 0.3
# The ring is white only over water (red out of bounds, which is not detected): when it is gone this many frames
# after a move, the move is undone and the largest step allowed halves
RING_LOST_FRAMES = 2
# How far the water may move on screen from where the cast started, in frame pixels per axis (a quarter of the frame
# sideways, a fifth up and down), so the camera never wanders off the pond; reaching it casts there. Measured as the
# camera shifts add up, not worked out from the estimates, which a noisy probe can make far too small. Fish further
# than this from the ring are out of reach and never picked.
MAX_AIM_TRAVEL_PX = (215.0, 72.0)
# The ring position is the median of this many frames
RING_FRAMES = 3
# Fraction of the solved correction sent each move, and the most counts one move may send per axis
GAIN = 0.7
# (small enough that the per-frame camera measurement can follow the turn)
MAX_STEP_COUNTS = 120
# Total counts sent on each axis away from the starting aim, whatever the camera measurement says
MAX_TOTAL_COUNTS = (400.0, 400.0)
# A move this big on an axis refines that axis's estimate, by this weight
REFINE_MIN_COUNTS = 20
REFINE_WEIGHT = 0.5
# Release when the ring is this close to the target, in frame pixels
ON_TARGET_PX = 3.0
# Not on target after this long holding: fall back
STEER_TIMEOUT_S = 10.0
RING_TIMEOUT_S = 3.0
# Calibrated and still no confirmed fish this long: fall back
NO_FISH_S = 3.0
# Once chosen, a fish stays the target for the whole cast. When its track breaks (a camera turn, a ripple), a track
# within REACQUIRE_PX of where it was is taken as the same fish, and for LOCK_GRACE_S the aim holds on its last point;
# only then is another fish picked, the one nearest that point
REACQUIRE_PX = 15.0
LOCK_GRACE_S = 2.0
# The aim point moves this fraction of the way to the fish's new lead point each decision, so wobble in the fish's
# heading does not swing the camera around
TARGET_SMOOTHING = 0.3
AXES = ("x", "y")


class Steerer:
    # Driven once per tracker frame; log(level, text) gets decisions at INFO and every frame at VERYVERBOSE.

    def __init__(self, mouse: Mouse, log: Callable[[str, str], None]) -> None:
        self._mouse = mouse
        self._log = log
        self._started = 0.0
        self._now = 0.0
        self._ringSeen = False
        self._rings: deque = deque(maxlen=RING_FRAMES)
        self._fishId: int | None = None
        # Where the chosen fish was last seen and the smoothed aim point, both moved with the camera every frame
        self._fishPos: np.ndarray | None = None
        self._aim: np.ndarray | None = None
        self._lostSince: float | None = None
        # Frame pixels the aim error moves per mouse count, per axis; NaN until probed
        self._pxPerCount = np.array([np.nan, np.nan])
        self._probeCounts = list(PROBE_COUNTS)
        # Frame pixels the water moves per mouse count on its own axis, from the probes; and how far it has moved
        self._waterPerCount = np.array([np.nan, np.nan])
        self._waterTravel = np.zeros(2)
        self._calibratedAt: float | None = None
        # The counts of the last move and where the ring was when it was sent; the water shift since adds up apart
        self._pending: tuple[np.ndarray, np.ndarray] | None = None
        self._waterShift = np.zeros(2)
        self._drift = np.zeros(2)
        self._framesSinceMove = 0
        self._stillFrames = 0
        self._lastRawRing: tuple[float, float] | None = None
        self._ringLost = 0
        self._lastCounts = np.zeros(2)
        self._totalCounts = np.zeros(2)
        self._maxStep = float(MAX_STEP_COUNTS)
        # The smallest steps still ran off the water: cast from the closest spot on it once back there
        self._castWhenSettled = False
        self.target: tuple[float, float] | None = None
        self.status = "holding: waiting for the landing ring"
        self.finished = False
        self.fallBack = False

    def Start(self, now: float) -> None:
        self._started = now
        self._now = now

    def Tick(self, tracker: MotionTracker, now: float) -> None:
        self._now = now
        if self.finished:
            return
        self._log("VERYVERBOSE", f"aim t {now - self._started:4.1f} ring {tracker.landing} shift "
                                 f"{np.round(tracker.cameraShift, 1).tolist()} drift {np.round(self._drift, 2).tolist()} "
                                 f"counts {self._totalCounts.astype(int).tolist()}")
        if not self._mouse.IsHeld("left"):
            self._Finish("left click was released (focus lost)")
            return
        if self._TimedOut(now - self._started):
            return
        self._FollowCamera(np.array(tracker.cameraShift))
        shift = np.array(tracker.cameraShift) - self._drift
        self._waterTravel += shift
        if self._pending is not None:
            self._waterShift += shift
            self._framesSinceMove += 1
        else:
            self._drift += DRIFT_RATE * shift
        if tracker.landing is None:
            self._OnRingMissing(now)
            return
        self._ringSeen = True
        self._ringLost = 0
        self._rings.append(tracker.landing)
        if self._Settled(tracker.landing, shift):
            self._Decide(tracker, now)

    def Abort(self) -> None:
        if not self.finished:
            self._Finish("stopped")

    def _TimedOut(self, elapsed: float) -> bool:
        if elapsed > STEER_TIMEOUT_S:
            self._GiveUp(f"not on target after {STEER_TIMEOUT_S:.0f} s")
            return True
        return False

    def _Decide(self, tracker: MotionTracker, now: float) -> None:
        if self._castWhenSettled:
            self._GiveUp("the fish is past the edge of the water")
            return
        ring = np.median(np.array(self._rings), axis=0)
        if self._pending is not None:
            self._Learn(ring)
            if self.finished:
                return
        uncalibrated = np.isnan(self._pxPerCount)
        if uncalibrated.any():
            self._Probe(int(np.argmax(uncalibrated)), ring)
            return
        if self._calibratedAt is None:
            self._calibratedAt = now
        error = self._Error(tracker, ring, now)
        if error is None:
            self.status = "holding: no fish to aim at yet"
            if (now - self._calibratedAt) > NO_FISH_S:
                self._GiveUp(f"no fish within reach in {NO_FISH_S:.0f} s")
            return
        distance = float(np.hypot(*error))
        if distance <= ON_TARGET_PX:
            self._Release(f"on target ({distance:.1f} px off): cast")
            return
        self._Steer(error, ring)

    def _Settled(self, raw: tuple[float, float], shift: np.ndarray) -> bool:
        movingRing = (self._lastRawRing is not None) and (abs(raw[1] - self._lastRawRing[1]) > RING_STILL_PX)
        movingWater = float(np.hypot(*shift)) > SHIFT_STILL_PX
        self._lastRawRing = raw
        self._stillFrames = 0 if (movingRing or movingWater) else (self._stillFrames + 1)
        if self._pending is None:
            return self._stillFrames >= STILL_FRAMES
        if self._framesSinceMove >= MAX_SETTLE_FRAMES:
            return True
        return (self._framesSinceMove >= MIN_SETTLE_FRAMES) and (self._stillFrames >= STILL_FRAMES)

    # Out of bounds the ring turns red and is not found: undo the move that took it there and take smaller steps
    def _OnRingMissing(self, now: float) -> None:
        if not self._ringSeen:
            if (now - self._started) > RING_TIMEOUT_S:
                self._Release("no landing ring showed up")
            return
        self._ringLost += 1
        if (self._ringLost < RING_LOST_FRAMES) or (not self._lastCounts.any()):
            return
        undo = -self._lastCounts
        if self._maxStep <= REFINE_MIN_COUNTS:
            self._castWhenSettled = True
        self._maxStep = max(REFINE_MIN_COUNTS, self._maxStep / 2)
        self._log("INFO", f"aim: ring gone (off the water?), undoing {self._lastCounts.astype(int).tolist()}, "
                          f"steps now up to {self._maxStep:.0f}")
        self._pending = None
        self._rings.clear()
        self._ringLost = 0
        if self._mouse.Move(int(undo[0]), int(undo[1])):
            self._totalCounts += undo
            self._lastCounts = np.zeros(2)
            self._framesSinceMove = 0
            self._stillFrames = 0
        else:
            self._Finish("mouse move failed (focus lost)")

    def _FollowCamera(self, cameraShift: np.ndarray) -> None:
        if self._fishPos is not None:
            self._fishPos = self._fishPos + cameraShift
        if self._aim is not None:
            self._aim = self._aim + cameraShift

    # Where the aim point is relative to the ring, in frame pixels; while the chosen fish is briefly lost the aim holds
    def _Error(self, tracker: MotionTracker, ring: np.ndarray, now: float) -> np.ndarray | None:
        track = self._LockedTrack(tracker, ring, now)
        if track is not None:
            lead = _LeadOf(track, ring)
            self._fishPos = np.array([track.x, track.y])
            self._aim = lead if (self._aim is None) else (self._aim + (TARGET_SMOOTHING * (lead - self._aim)))
        if self._aim is None:
            self.target = None
            return None
        self.target = (float(self._aim[0]), float(self._aim[1]))
        return self._aim - ring

    # The chosen fish (by track, or a track where it should be); None while it is lost but within the grace; another
    # fish, the confirmed one nearest where it was (at first, nearest the ring), once the grace is over
    def _LockedTrack(self, tracker: MotionTracker, ring: np.ndarray, now: float):
        if self._fishId is not None:
            track = self._SameFish(tracker)
            if track is not None:
                self._lostSince = None
                return track
            if self._lostSince is None:
                self._lostSince = now
            if (now - self._lostSince) < LOCK_GRACE_S:
                return None
        return self._PickFish(tracker, ring)

    def _SameFish(self, tracker: MotionTracker):
        for track in tracker.tracks:
            if track.ident == self._fishId:
                return track
        near = [track for track in tracker.tracks
                if np.hypot(track.x - self._fishPos[0], track.y - self._fishPos[1]) <= REACQUIRE_PX]
        if not near:
            return None
        nearest = min(near, key=lambda track: np.hypot(track.x - self._fishPos[0], track.y - self._fishPos[1]))
        self._log("VERBOSE", f"aim: fish {self._fishId} picked up again as track {nearest.ident}")
        self._fishId = nearest.ident
        return nearest

    def _PickFish(self, tracker: MotionTracker, ring: np.ndarray):
        confirmed = [track for track in tracker.tracks if track.confirmed and _WithinReach(track, ring)]
        if not confirmed:
            return None
        near = self._fishPos if (self._fishPos is not None) else ring
        nearest = min(confirmed, key=lambda track: np.hypot(track.x - near[0], track.y - near[1]))
        if self._fishId is not None:
            self._log("INFO", f"aim: fish {self._fishId} lost for {LOCK_GRACE_S:.0f} s, now aiming at fish {nearest.ident}")
            self._aim = None
        else:
            self._log("INFO", f"aim: aiming at fish {nearest.ident}")
        self._fishId = nearest.ident
        self._lostSince = None
        return nearest

    def _Probe(self, axis: int, ring: np.ndarray) -> None:
        counts = np.zeros(2)
        counts[axis] = self._probeCounts[axis]
        self.status = f"probing the camera on {AXES[axis]}"
        self._Send(counts, ring)

    def _Steer(self, error: np.ndarray, ring: np.ndarray) -> None:
        counts = np.clip(-GAIN * error / self._pxPerCount, -self._maxStep, self._maxStep)
        counts = self._WithinTravel(counts)
        if not np.round(counts).any():
            self._GiveUp(f"the fish is out of reach ({np.hypot(*error):.1f} px off at the edge of the allowed aim)")
            return
        self.status = f"steering: {np.hypot(*error):.1f} px off"
        self._log("DEBUG", f"aim: {np.hypot(*error):.1f} px off {np.round(error, 1).tolist()}, "
                           f"move {np.round(counts).astype(int).tolist()}")
        self._Send(counts, ring)

    # The counts cut down so the water would not move past MAX_AIM_TRAVEL_PX from where the cast started
    def _WithinTravel(self, counts: np.ndarray) -> np.ndarray:
        allowed = counts.copy()
        for axis in (0, 1):
            perCount = self._waterPerCount[axis]
            if np.isnan(perCount) or (perCount == 0):
                continue
            limit = MAX_AIM_TRAVEL_PX[axis]
            ends = sorted(((-limit - self._waterTravel[axis]) / perCount, (limit - self._waterTravel[axis]) / perCount))
            allowed[axis] = np.clip(counts[axis], min(0.0, ends[0]), max(0.0, ends[1]))
        limit = np.array(MAX_TOTAL_COUNTS)
        return np.clip(self._totalCounts + allowed, -limit, limit) - self._totalCounts

    def _Send(self, counts: np.ndarray, ring: np.ndarray) -> None:
        counts = np.round(counts)
        if not self._mouse.Move(int(counts[0]), int(counts[1])):
            self._Finish("mouse move failed (focus lost)")
            return
        self._pending = (counts, ring)
        self._waterShift = np.zeros(2)
        self._lastCounts = counts
        self._totalCounts += counts
        self._framesSinceMove = 0
        self._stillFrames = 0

    # The aim error (fish minus ring) changed by what the water did minus what the ring did; each axis that moved
    # enough sets or refines its own estimate
    def _Learn(self, ring: np.ndarray) -> None:
        counts, ringBefore = self._pending
        self._pending = None
        change = self._waterShift - (ring - ringBefore)
        self._log("VERBOSE", f"aim: measured after {self._framesSinceMove} frames: ring "
                             f"{np.round(ring - ringBefore, 1).tolist()}, water {np.round(self._waterShift, 1).tolist()}")
        for axis in (0, 1):
            if abs(counts[axis]) < REFINE_MIN_COUNTS:
                continue
            measured = change[axis] / counts[axis]
            if np.isnan(self._pxPerCount[axis]):
                self._Calibrate(axis, measured, counts[axis])
            elif np.sign(measured) == np.sign(self._pxPerCount[axis]):
                self._pxPerCount[axis] += REFINE_WEIGHT * (measured - self._pxPerCount[axis])

    def _Calibrate(self, axis: int, measured: float, counts: float) -> None:
        self._log("DEBUG", f"aim: probe {AXES[axis]} {int(counts)} counts after {self._framesSinceMove} frames, "
                           f"water {np.round(self._waterShift, 1).tolist()}, {measured:+.4f} px per count")
        if abs(measured) >= MIN_PX_PER_COUNT:
            self._pxPerCount[axis] = measured
            self._waterPerCount[axis] = self._waterShift[axis] / counts
            return
        if self._probeCounts[axis] >= MAX_PROBE_COUNTS:
            self._GiveUp(f"the camera does not answer the mouse on {AXES[axis]}")
            return
        self._probeCounts[axis] *= 2

    # Back to the starting aim, still holding: the caller casts its own way from there
    def _GiveUp(self, reason: str) -> None:
        undo = -np.round(self._totalCounts)
        if undo.any():
            self._mouse.Move(int(undo[0]), int(undo[1]))
            self._totalCounts += undo
        self.fallBack = True
        self._Finish(f"{reason}: back to the starting aim, unaimed cast")

    def _Release(self, reason: str) -> None:
        self._mouse.Up("left")
        self._Finish(reason)

    def _Finish(self, reason: str) -> None:
        self.status = reason
        self.finished = True
        self._log("INFO", f"aim: done after {self._now - self._started:.1f} s: {reason}")


# A fish with no heading yet is never aimed at directly (that scares it): the bait goes LEAD_PX short of it, on the
# side the ring comes from
def _LeadOf(track, ring: np.ndarray) -> np.ndarray:
    lead = track.LeadPoint()
    if lead is not None:
        return np.array(lead, dtype=float)
    fish = np.array([track.x, track.y])
    towardsRing = ring - fish
    length = float(np.hypot(*towardsRing))
    return fish + ((towardsRing / length) * LEAD_PX) if (length > 0) else fish


def _WithinReach(track, ring: np.ndarray) -> bool:
    return (abs(track.x - ring[0]) <= MAX_AIM_TRAVEL_PX[0]) and (abs(track.y - ring[1]) <= MAX_AIM_TRAVEL_PX[1])
