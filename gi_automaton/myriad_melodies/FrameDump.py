import glob
import json
import os
import threading
import time
from collections import deque
from collections.abc import Callable

import numpy as np

from automaton_commons.worker.Capture import Frame
from gi_automaton.myriad_melodies.Hitter import LaneKeys

# Distinct frames only: a failed song freezes the picture, and its copies must not push the run-up out.
WINDOW_S = 5.0
REF_CROP_HALF_WIDTH = 32
MIN_FRAMES = 20
KEEP_DUMPS = 5
FILE_PREFIX = "myriad_dump_"


class FrameRecorder:
    # Keeps the last WINDOW_S of what the bot saw and did; a closing gate writes it to one .npz.

    def __init__(self, dumpDir: str, log: Callable[[str, str], None]) -> None:
        self._dumpDir = dumpDir
        self._log = log
        self._lock = threading.Lock()
        self._frames: deque[tuple[float, np.ndarray]] = deque()
        self._events: deque[tuple[float, str]] = deque()
        self._columns: np.ndarray | None = None
        self._cropLeft: list[int] = []
        self._bandTop = 0
        self._lastCrop: np.ndarray | None = None
        self._writers: list[threading.Thread] = []

    def AddFrame(self, frame: Frame) -> None:
        geometry = frame.geometry
        if self._columns is None:
            self._SetColumns(frame)
        crop = frame.pixels[:, self._columns, :3].copy()
        if (self._lastCrop is not None) and np.array_equal(crop, self._lastCrop):
            return
        self._lastCrop = crop
        with self._lock:
            self._frames.append((frame.capturedAt, crop))
            self._bandTop = round(geometry.bandTopY)
            self._Prune(frame.capturedAt)

    def Event(self, name: str, **fields) -> None:
        now = time.perf_counter()
        text = json.dumps({"t": now, "event": name, **fields})
        with self._lock:
            self._events.append((now, text))

    def Log(self, level: str, message: str) -> None:
        self.Event("log", level=level, message=message)
        self._log(level, message)

    def ResetGeometry(self) -> None:
        self._columns = None
        self._lastCrop = None
        with self._lock:
            self._frames.clear()

    def Dump(self) -> None:
        with self._lock:
            frames = list(self._frames)
            events = [text for _, text in self._events]
            cropLeft = list(self._cropLeft)
            bandTop = self._bandTop
            self._frames.clear()
            self._events.clear()
        self._lastCrop = None
        if len(frames) < MIN_FRAMES:
            return
        writer = threading.Thread(
            target=self._Write, args=(frames, events, cropLeft, bandTop), name="myriad-dump", daemon=True
        )
        self._writers.append(writer)
        writer.start()

    def Join(self) -> None:
        for writer in self._writers:
            writer.join()

    def _SetColumns(self, frame: Frame) -> None:
        geometry = frame.geometry
        half = round(REF_CROP_HALF_WIDTH * geometry.scale)
        width = frame.pixels.shape[1]
        self._cropLeft = []
        columns = []
        for lane in range(len(geometry.lanesX)):
            left = max(0, (geometry.LanePx(lane) - frame.region.left) - half)
            right = min(width, (geometry.LanePx(lane) - frame.region.left) + half)
            self._cropLeft.append(frame.region.left + left)
            columns.extend(range(left, right))
        self._columns = np.array(columns)

    def _Prune(self, now: float) -> None:
        while self._frames and (self._frames[0][0] < (now - WINDOW_S)):
            self._frames.popleft()
        while self._events and (self._events[0][0] < (now - WINDOW_S)):
            self._events.popleft()

    def _Write(self, frames, events, cropLeft, bandTop) -> None:
        path = os.path.join(self._dumpDir, f"{FILE_PREFIX}{time.strftime('%Y%m%d_%H%M%S')}.npz")
        try:
            os.makedirs(self._dumpDir, exist_ok=True)
            np.savez_compressed(
                path,
                times=np.array([at for at, _ in frames]),
                frames=np.stack([crop for _, crop in frames]),
                cropLeft=np.array(cropLeft),
                bandTop=np.array(bandTop),
                events=np.array(events),
            )
            self._PruneFiles()
        except Exception as exc:
            self._log("ERROR", f"could not write frame dump {path}: {type(exc).__name__}: {exc}")
            return
        self._log("INFO", f"frame dump written to {path} ({len(frames)} frames)")

    def _PruneFiles(self) -> None:
        dumps = sorted(glob.glob(os.path.join(self._dumpDir, f"{FILE_PREFIX}*.npz")))
        for old in dumps[:-KEEP_DUMPS]:
            os.remove(old)


class RecordingKeys:
    # Passes every call through and notes the key events that went out.

    def __init__(self, keys: LaneKeys, recorder: FrameRecorder) -> None:
        self._keys = keys
        self._recorder = recorder

    def Down(self, lane: int) -> bool:
        sent = self._keys.Down(lane)
        self._recorder.Event("down", lane=lane, sent=sent)
        return sent

    def Up(self, lane: int) -> None:
        held = self._keys.IsHeld(lane)
        self._keys.Up(lane)
        if held:
            self._recorder.Event("up", lane=lane)

    def IsHeld(self, lane: int) -> bool:
        return self._keys.IsHeld(lane)

    def EnsureFocus(self) -> bool:
        return self._keys.EnsureFocus()

    def ReleaseAll(self) -> None:
        self._recorder.Event("release_all")
        self._keys.ReleaseAll()
