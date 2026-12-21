"""Dev overlay: what the fishing aim sees, drawn over the game (FishingOverlayHK)."""

import itertools
import threading
import time

import cv2
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

from automaton_commons.gui.overlay.OverlayWindow import OverlayWindow
from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.worker.Capture import FrameCapture
from automaton_commons.worker.GameWindow import IsForeground, MeasureClient, WindowExists
from gi_automaton.fishing.aim.AimTracker import MotionTracker
from gi_automaton.fishing.aim.AimWater import AIM_SCALE
from gi_automaton.fishing.Geometry import CaptureArea, Rect

FPS = 10
PATH_SHOWN = 20
MASK_FILL = QtGui.QColor(0, 0, 0, 70)
BLOB_COLOR = QtGui.QColor(255, 170, 0)
TRACK_COLOR = QtGui.QColor(60, 255, 90)
LEAD_COLOR = QtGui.QColor(255, 60, 255)
LANDING_COLOR = QtGui.QColor(255, 50, 50)
AIM_COLOR = QtGui.QColor(255, 230, 0)
TEXT_COLOR = QtGui.QColor(236, 229, 216)


class AimOverlay(QtWidgets.QWidget):
    # Its own capture and tracker, so it shows the same detection the aimed cast uses whether or not the bot is
    # running. Click-through and hidden from screen capture, so neither the bot nor this overlay ever sees it. A
    # thread tracks while the game has focus (the GUI thread only paints) and ends when the game window is gone.

    frameDone = QtCore.Signal()
    gameGone = QtCore.Signal()

    def __init__(self, hwnd: int) -> None:
        super().__init__(None, QtCore.Qt.WindowType.FramelessWindowHint | QtCore.Qt.WindowType.WindowStaysOnTopHint
                         | QtCore.Qt.WindowType.Tool | QtCore.Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._hwnd = hwnd
        self._region = MeasureClient(hwnd)
        self.sizeScaled = (int(self._region.width * AIM_SCALE), int(self._region.height * AIM_SCALE))
        self.tracker = MotionTracker(self.sizeScaled[1], self.sizeScaled[0])
        # The tracking thread steps the tracker while paintEvent reads it
        self._lock = threading.Lock()
        # Grabbing the whole client costs ~60 ms; a thread grabs while the previous frame is processed
        clientArea = CaptureArea(self._region, Rect(0, 0, self._region.width, self._region.height))
        self._capture = FrameCapture(clientArea, lambda: None, self._OnCaptureError, "aim-overlay-capture",
                                     periodS=1.0 / FPS)
        self._capture.SetActive(True)
        self._capture.Start()
        self._lastFrame = None
        self._tickMs = 0.0
        self._stop = threading.Event()
        self.frameDone.connect(self.update)
        self.gameGone.connect(self.Stop)
        self._thread = threading.Thread(target=self._Run, name="fishing-aim-overlay", daemon=True)

    # On the Qt thread: places the window over the game client and starts tracking.
    def Open(self) -> None:
        region = self._region
        OverlayWindow.Show(self, region.left, region.top, region.width, region.height)
        OverlayWindow.SetDisplayAffinity(self, OverlayWindow.WDA_EXCLUDEFROMCAPTURE)
        self._thread.start()

    def IsRunning(self) -> bool:
        return self._thread.is_alive()

    # On the Qt thread
    def Stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join()
        self._capture.Stop()
        self.close()

    # Called with every processed frame; subclasses add their own work
    def OnFrame(self, frame: np.ndarray) -> None:
        pass

    # The aim point to draw the dashed line to; subclasses that steer show their own target
    def AimTarget(self) -> tuple[float, float] | None:
        return self.tracker.Target()

    def StatusLines(self) -> list[str]:
        confirmed = sum(1 for track in self.tracker.tracks if track.confirmed)
        return [Locale.Get("fishing.overlay_status").format(fish=confirmed, blobs=len(self.tracker.found),
                                                             ms=f"{self._tickMs:.0f}")]

    def PaintExtra(self, painter: QtGui.QPainter) -> None:
        pass

    def _Run(self) -> None:
        while not self._stop.is_set():
            if not WindowExists(self._hwnd):
                self.gameGone.emit()
                return
            if not IsForeground(self._hwnd):
                self._stop.wait(1.0 / FPS)
                continue
            self._Tick()

    def _Tick(self) -> None:
        started = time.perf_counter()
        grabbed = self._capture.NextFrame(self._lastFrame, 1.0)
        if grabbed is None:
            return
        self._lastFrame = grabbed
        # Scaling the 4-channel grab and then dropping alpha is ~7x faster than scaling a 3-channel view of it
        frame = np.ascontiguousarray(cv2.resize(grabbed.pixels, self.sizeScaled, interpolation=cv2.INTER_AREA)[:, :, :3])
        with self._lock:
            self.tracker.Step(frame)
            self._tickMs = (time.perf_counter() - started) * 1000
            self.OnFrame(frame)
        self.frameDone.emit()

    def _OnCaptureError(self, error: BaseException) -> None:
        Logger.Log(f"Fishing overlay: capture failed: {error}", LogLevel.WARN)

    # The tracker works in frame pixels at AIM_SCALE; the window is laid out in Qt's device-independent pixels.
    def paintEvent(self, event) -> None:
        ratio = self.devicePixelRatioF()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.scale(1.0 / (AIM_SCALE * ratio), 1.0 / (AIM_SCALE * ratio))
        with self._lock:
            self._PaintMask(painter)
            self.PaintExtra(painter)
            self._PaintTracks(painter)
            self._PaintLanding(painter)
            painter.resetTransform()
            painter.scale(1.0 / ratio, 1.0 / ratio)
            self._PaintStatus(painter, ratio)

    def _PaintMask(self, painter: QtGui.QPainter) -> None:
        mask = self.tracker.mask
        ignored = np.ascontiguousarray(np.where(mask == 0, MASK_FILL.alpha(), 0).astype(np.uint8))
        image = QtGui.QImage(ignored.data, ignored.shape[1], ignored.shape[0], ignored.shape[1],
                             QtGui.QImage.Format.Format_Alpha8)
        painter.drawImage(0, 0, image)

    def _PaintTracks(self, painter: QtGui.QPainter) -> None:
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(BLOB_COLOR)
        for x, y, _ in self.tracker.found:
            painter.drawEllipse(QtCore.QPointF(x, y), 1.5, 1.5)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        for track in self.tracker.tracks:
            if not track.confirmed:
                continue
            painter.setPen(QtGui.QPen(TRACK_COLOR, 0.6))
            path = track.path[-PATH_SHOWN:]
            for start, end in itertools.pairwise(path):
                painter.drawLine(QtCore.QPointF(*start), QtCore.QPointF(*end))
            position = QtCore.QPointF(track.x, track.y)
            painter.drawEllipse(position, 6, 6)
            lead = track.LeadPoint()
            if lead is not None:
                painter.setPen(QtGui.QPen(LEAD_COLOR, 0.8))
                painter.drawLine(position, QtCore.QPointF(*lead))
                painter.drawEllipse(QtCore.QPointF(*lead), 3, 3)

    def _PaintLanding(self, painter: QtGui.QPainter) -> None:
        landing = self.tracker.landing
        if landing is None:
            return
        point = QtCore.QPointF(*landing)
        painter.setPen(QtGui.QPen(LANDING_COLOR, 1.2))
        painter.drawLine(point - QtCore.QPointF(6, 0), point + QtCore.QPointF(6, 0))
        painter.drawLine(point - QtCore.QPointF(0, 6), point + QtCore.QPointF(0, 6))
        target = self.AimTarget()
        if target is not None:
            painter.setPen(QtGui.QPen(AIM_COLOR, 0.8, QtCore.Qt.PenStyle.DashLine))
            painter.drawLine(point, QtCore.QPointF(*target))
            painter.drawEllipse(QtCore.QPointF(*target), 4, 4)

    # In screen pixels, as when the overlay was its own process without Qt's scaling
    def _PaintStatus(self, painter: QtGui.QPainter, ratio: float) -> None:
        font = painter.font()
        font.setPointSize(14)
        painter.setFont(font)
        painter.setPen(TEXT_COLOR)
        for index, line in enumerate(self.StatusLines()):
            painter.drawText(QtCore.QPointF(self.width() * ratio * 0.30, 40 + (30 * index)), line)
