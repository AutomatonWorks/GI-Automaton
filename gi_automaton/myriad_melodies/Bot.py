import threading
import time
from collections.abc import Callable
from typing import Protocol

from automaton_commons.worker.Capture import Frame
from gi_automaton.myriad_melodies.Calibration import SaveCalibrationPng
from gi_automaton.myriad_melodies.detection.EdgeTrack import Arrival, Edge
from gi_automaton.myriad_melodies.detection.Geometry import Geometry
from gi_automaton.myriad_melodies.detection.Tracker import NoteTracker
from gi_automaton.myriad_melodies.FrameDump import FrameRecorder, RecordingKeys
from gi_automaton.myriad_melodies.HitPlanner import HitPlanner
from gi_automaton.myriad_melodies.Hitter import LaneKeys, NoteHitter
from gi_automaton.myriad_melodies.Misses import MissPlan
from gi_automaton.myriad_melodies.Options import LANE_COUNT, Options

FRAME_WAIT_S = 0.1
IDLE_WAIT_S = 0.1


class FrameSource(Protocol):
    def Start(self) -> None: ...
    def Stop(self) -> None: ...
    def SetActive(self, active: bool) -> None: ...
    def SetGeometry(self, geometry: Geometry) -> None: ...
    def NextFrame(self, previous: Frame | None, timeout: float) -> Frame | None: ...


class RhythmBot:
    def __init__(
        self,
        options: Options,
        geometry: Geometry,
        keys: LaneKeys,
        capture: FrameSource,
        log: Callable[[str, str], None],
        onError: Callable[[BaseException], None],
    ) -> None:
        self._geometry = geometry
        self._capture = capture
        self._recorder = None if (options.frameDumpDir is None) else FrameRecorder(options.frameDumpDir, log)
        if self._recorder is not None:
            log = self._recorder.Log
            keys = RecordingKeys(keys, self._recorder)
        self._log = log
        self._onError = onError
        self._gateOpen = threading.Event()
        self._stop = threading.Event()
        # Set from the launcher's thread, consumed by the watcher, which owns the tracker and planner.
        self._freshStart = threading.Event()
        self._calibrationPath = options.calibratePng
        self._calibration: threading.Thread | None = None
        self.hitter = NoteHitter(
            keys=keys,
            laneCount=LANE_COUNT,
            tapS=options.tapMs / 1000,
            holdTimeoutS=options.holdTimeoutMs / 1000,
            log=log,
            onError=onError,
        )
        self._tracker = NoteTracker(LANE_COUNT, log)
        self._planner = HitPlanner(options.hitOffsetMs / 1000, log)
        self._misses = MissPlan(options.misses, options.missesExtra)
        self._missedHolds: set[int] = set()
        self._watcher = threading.Thread(target=self._RunWatcher, name="myriad-watch", daemon=True)

    def Start(self) -> None:
        self._capture.Start()
        self.hitter.Start()
        self._watcher.start()

    def Stop(self) -> None:
        self._stop.set()
        self.SetGate(False)
        self._watcher.join()
        self.hitter.Stop()
        self._capture.Stop()
        if self._calibration is not None:
            self._calibration.join()
        if self._recorder is not None:
            self._recorder.Join()

    def SetGate(self, open_: bool) -> None:
        if open_ and not self._stop.is_set():
            self._freshStart.set()
            self._capture.SetActive(True)
            self.hitter.SetEnabled(True)
            self._gateOpen.set()
            self._StartCalibration()
        else:
            self._gateOpen.clear()
            self.hitter.SetEnabled(False)
            self._capture.SetActive(False)
            if self._recorder is not None:
                self._recorder.Dump()

    def SetGeometry(self, geometry: Geometry) -> None:
        self._geometry = geometry
        self._capture.SetGeometry(geometry)
        self._freshStart.set()
        if self._recorder is not None:
            self._recorder.ResetGeometry()

    def _RunWatcher(self) -> None:
        try:
            self._Watch()
        except Exception as exc:
            self._onError(exc)

    def _Watch(self) -> None:
        frame = None
        while not self._stop.is_set():
            if not self._gateOpen.wait(IDLE_WAIT_S):
                continue
            if self._freshStart.is_set():
                self._freshStart.clear()
                self._tracker.Reset()
                self._planner.Reset()
                self._misses.Reset()
                self._missedHolds.clear()
            frame = self._capture.NextFrame(frame, FRAME_WAIT_S)
            if frame is not None:
                if self._recorder is not None:
                    self._recorder.AddFrame(frame)
                self._ScheduleArrivals(frame)

    def _ScheduleArrivals(self, frame: Frame) -> None:
        for arrival in self._tracker.Update(frame):
            due = self._planner.Plan(arrival, frame.geometry, time.perf_counter())
            if self._recorder is not None:
                self._recorder.Event(
                    "plan",
                    lane=arrival.lane,
                    kind=arrival.kind.value,
                    edge=arrival.edge.value,
                    holdId=arrival.holdId,
                    due=due,
                    samples=arrival.samples,
                    lengths=arrival.lengths,
                    endGap=arrival.endGap,
                )
            if due is not None:
                self._Schedule(arrival, due)

    def _Schedule(self, arrival: Arrival, due: float) -> None:
        if arrival.edge is Edge.TRAILING:
            if arrival.holdId in self._missedHolds:
                self._missedHolds.discard(arrival.holdId)
                return
            self.hitter.ScheduleRelease(arrival.holdId, due)
            return
        if self._misses.Take():
            self._log("INFO", f"lane {arrival.lane + 1} {arrival.kind.value}: missed on purpose")
            if arrival.holdId is not None:
                self._missedHolds.add(arrival.holdId)
            return
        self.hitter.Schedule(arrival.lane, arrival.kind, due, arrival.holdId)

    def _StartCalibration(self) -> None:
        path = self._calibrationPath
        if path is None:
            return
        self._calibrationPath = None
        self._calibration = threading.Thread(
            target=self._WriteCalibration, args=(path, self._geometry), name="myriad-calibration", daemon=True
        )
        self._calibration.start()

    def _WriteCalibration(self, path: str, geometry: Geometry) -> None:
        try:
            SaveCalibrationPng(path, geometry)
        except Exception as exc:
            self._log("ERROR", f"could not write calibration PNG {path}: {type(exc).__name__}: {exc}")
            return
        self._log("INFO", f"calibration PNG written to {path}")
