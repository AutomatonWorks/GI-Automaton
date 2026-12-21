"""An aimed cast: hold the button, steer the landing ring onto a fish (AimSteer), release."""

# The whole client is grabbed on a FrameCapture thread (a full grab costs ~60 ms, as much as the processing) and
# scaled to AIM_SCALE. When the steerer cannot aim (fallBack) the aim is back where it started and the cast is the
# fixed pull of CastTuning.down.

import threading
import time
from collections.abc import Callable

import cv2
import numpy as np

from automaton_commons.worker.Capture import FrameCapture
from automaton_commons.worker.Region import Region
from automaton_commons.worker.SendInput import Mouse
from gi_automaton.fishing.aim.AimSteer import Steerer
from gi_automaton.fishing.aim.AimTracker import MotionTracker
from gi_automaton.fishing.aim.AimWater import AIM_SCALE
from gi_automaton.fishing.Geometry import CaptureArea, Rect

AIM_PERIOD_S = 0.1
# No frame this long: the capture stalled; the cast goes out as it stands
FRAME_TIMEOUT_S = 1.0
# The fallback pull is spread over this long, in steps this far apart
FALLBACK_PULL_S = 0.5
FALLBACK_STEP_S = 0.02


class AimedCast:

    def __init__(self, mouse: Mouse, stop: threading.Event, log: Callable[[str, str], None],
                 client: Callable[[], Region]) -> None:
        self._mouse = mouse
        self._stop = stop
        self._log = log
        self._client = client

    def Cast(self, fallbackDown: int) -> None:
        client = self._client()
        size = (int(client.width * AIM_SCALE), int(client.height * AIM_SCALE))
        capture = FrameCapture(CaptureArea(client, Rect(0, 0, client.width, client.height)), lambda: None,
                               self._OnCaptureError, "fishing-aim", periodS=AIM_PERIOD_S)
        if not self._mouse.Down():
            return
        capture.SetActive(True)
        capture.Start()
        try:
            steerer = self._Steer(capture, MotionTracker(size[1], size[0]), size)
            if steerer.fallBack:
                self._Pull(fallbackDown)
        finally:
            capture.Stop()
            self._mouse.Up()

    def _Steer(self, capture: FrameCapture, tracker: MotionTracker, size: tuple[int, int]) -> Steerer:
        steerer = Steerer(self._mouse, self._log)
        steerer.Start(time.perf_counter())
        previous = None
        while not steerer.finished:
            if self._stop.is_set():
                steerer.Abort()
                break
            grabbed = capture.NextFrame(previous, FRAME_TIMEOUT_S)
            if grabbed is None:
                self._log("WARNING", "aim: no frame from the capture, casting as it stands")
                steerer.Abort()
                break
            previous = grabbed
            # Scaling the 4-channel grab and then dropping alpha is ~7x faster than scaling a 3-channel view of it
            frame = np.ascontiguousarray(cv2.resize(grabbed.pixels, size, interpolation=cv2.INTER_AREA)[:, :, :3])
            tracker.Step(frame)
            steerer.Tick(tracker, time.perf_counter())
        return steerer

    def _Pull(self, down: int) -> None:
        self._log("INFO", f"aim: unaimed cast, pulling down {down}")
        steps = max(1, int(FALLBACK_PULL_S / FALLBACK_STEP_S))
        sent = 0
        for index in range(1, steps + 1):
            target = int((down * index) / steps)
            if target != sent:
                self._mouse.Move(0, target - sent)
            sent = target
            if self._stop.wait(FALLBACK_STEP_S):
                return

    def _OnCaptureError(self, error: BaseException) -> None:
        self._log("WARNING", f"aim: capture failed: {error}")
