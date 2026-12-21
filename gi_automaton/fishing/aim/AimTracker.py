"""One frame at a time while aiming: the camera's motion, the landing ring, fish pixels and fish tracks."""

import cv2
import numpy as np

from gi_automaton.fishing.aim.AimLanding import FindLanding
from gi_automaton.fishing.aim.AimTracks import Track, UpdateTracks
from gi_automaton.fishing.aim.AimWater import Blobs, FishPixels, WaterMask

# Camera motion (the camera follows the mouse while aiming) is measured on the water box each frame; below this
# phase-correlation response the shift is treated as none (featureless water)
MIN_SHIFT_RESPONSE = 0.05


class MotionTracker:

    def __init__(self, height: int, width: int) -> None:
        self.mask = WaterMask(height, width)
        self.tracks: list[Track] = []
        self.found: list[tuple[float, float, int]] = []
        self.kept: np.ndarray | None = None
        self.cameraShift = (0.0, 0.0)
        self.landing: tuple[float, float] | None = None
        self._nextId = 1
        self._fishPixels = FishPixels(self.mask)
        ys, xs = np.nonzero(self.mask)
        self._box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        self._window = cv2.createHanningWindow((xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min()), cv2.CV_32F)
        self._previous: np.ndarray | None = None

    def Step(self, frame: np.ndarray) -> None:
        self.cameraShift = self._MeasureCamera(frame)
        self.landing = self._Landing(frame)
        self.kept = self._fishPixels.Pixels(frame, self.cameraShift)
        self.found = Blobs(self.kept)
        self._nextId = UpdateTracks(self.tracks, self.found, self._nextId, self.cameraShift)

    # The lead point (or position) of the confirmed fish closest to where the cast would land
    def Target(self) -> tuple[float, float] | None:
        if self.landing is None:
            return None
        points = []
        for track in self.tracks:
            if track.confirmed:
                points.append(track.LeadPoint() or (track.x, track.y))
        if not points:
            return None
        return min(points, key=lambda p: np.hypot(p[0] - self.landing[0], p[1] - self.landing[1]))

    # Only an arc that lands on the water counts (the HUD has white icons too)
    def _Landing(self, frame: np.ndarray) -> tuple[float, float] | None:
        landing = FindLanding(frame)
        if landing is None:
            return None
        if self.mask[int(landing[1]), int(landing[0])] == 0:
            return None
        return landing

    # How far the picture moved since the last frame, in frame pixels
    def _MeasureCamera(self, frame: np.ndarray) -> tuple[float, float]:
        gray = np.float32(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[self._box])
        previous, self._previous = self._previous, gray
        if previous is None:
            return 0.0, 0.0
        (dx, dy), response = cv2.phaseCorrelate(previous, gray, self._window)
        if response < MIN_SHIFT_RESPONSE:
            return 0.0, 0.0
        return float(dx), float(dy)
