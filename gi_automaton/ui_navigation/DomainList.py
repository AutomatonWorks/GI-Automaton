from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ClickWhile, MouseWheel
from automaton_commons.libs.Ocr import OCR
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.screen.capture.LibOCR import DEFAULT_SCALES, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, GetGameClientOrigin, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import UI_TIMEOUT_MS, BackToScreen, ScreenNavError
from automaton_commons.screen.navigation.ScrollShift import ScrollShift
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import DomainOptions
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Handbook import Handbook
from gi_automaton.ui_navigation.MapNavigation import MapNavigation
from gi_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep


# Stretched past an end, the list takes a while to spring back
class DomainListShift(ScrollShift):
    SETTLE_MAX_POLLS = 60


@dataclass
class DomainRow:
    pinY: int
    lines: list[str] = field(default_factory=list)


# The right side of the Handbook's Domains tab: finds a domain by its name and opens the map at it
class DomainList:
    # From the names to the pins
    LIST = PixelDef("", Position.C, AspectRatio.U, "DomainList.LIST", {
        Resolution.FHD: [1081, 261, 1892, 883, Offset.NONE],
        Resolution.QHD: [1455, 348, 2536, 1177, Offset.NONE],
    })
    # Trounce Domain has a bar with the discounts left above its list
    LIST_TROUNCE = PixelDef("", Position.C, AspectRatio.U, "DomainList.LIST_TROUNCE", {
        Resolution.FHD: [1081, 300, 1892, 883, Offset.NONE],
        Resolution.QHD: [1455, 400, 2536, 1177, Offset.NONE],
    })
    # Only the x counts for these two, the y comes from the list and from the row
    NAMES = PixelDef("", Position.C, AspectRatio.U, "DomainList.NAMES", {
        Resolution.FHD: [1081, 261, 1409, 883, Offset.NONE],
        Resolution.QHD: [1455, 348, 1892, 1177, Offset.NONE],
    })
    PINS = PixelDef("0x846040", Position.C, AspectRatio.U, "DomainList.PINS", {
        Resolution.FHD: [1854, 261, 1892, 883, Offset.NONE],
        Resolution.QHD: [2485, 348, 2536, 1177, Offset.NONE],
    })
    PIN_VARIATION = 16
    PIN_MIN_PIXELS = 3

    NAME_THRESHOLD = 0.30  # highest LibOCR.Score of a misread name

    # Three rows, less than a page shows in full, so no row is skipped
    PAGE_ROWS = 3
    ROW_NOTCHES = 8
    # Many notches in one burst make Windows beep. No whole rows, so the rows stand in place only after the last burst.
    BURST_NOTCHES = 10
    BURST_PAUSE_MS = 20
    ROWS_POLLS = 20
    ROWS_STILL_POLLS = 2
    PAGE_NOTCHES = PAGE_ROWS * ROW_NOTCHES
    # Half a row. Notches sent past an end stretch the list far out before it springs back, so never many at once.
    STEP_NOTCHES = 4
    STEP_POLLS = 6
    STEP_POLL_MS = 10
    STEP_SLACK_PX = 4
    MAX_PAGES = 30
    HOVER_MS = 300  # the row under the mouse changes its colour
    PIN_RETRY_MS = 2000

    # On the opened Domains tab: opens the map at the domain, with its Teleport button showing. `name` as the game
    # writes it; otherNames: the other domains of the option, which tell alike names apart.
    @classmethod
    def OpenOnMap(cls, option: int, name: str, otherNames=()) -> None:
        Logger.Log(f"+=+=+ OpenOnMap {option}, {name} +=+=+", LogLevel.DEBUG)
        Handbook.ClickOnDomainOption(option)
        row = cls._FindRow(option, name, otherNames)
        if row is None:
            cls._Abort("stage_select.abort_row", name)
        pins = cls.PINS.Require()
        pinX = (pins.GetTopLeftCoords()[0] + pins.GetBottomRightCoords()[0]) // 2
        Logger.Log(f"Clicking the pin at [{pinX}, {row.pinY}]", LogLevel.VERBOSE)
        try:
            ClickWhile([pinX, row.pinY], Handbook.CLOSE_BUTTON, 300, Handbook.VARIATION, UI_TIMEOUT_MS,
                       retryMs=cls.PIN_RETRY_MS)
            opened = MapNavigation.TpPossible()
        except RuntimeError as err:
            Logger.Log(str(err), LogLevel.ERROR)
            opened = False
        if not opened:
            cls._Abort("stage_select.abort_teleport", name)

    # The list keeps its place between visits, so it is searched from where it stands. The Training Guide moves domains to the
    # front, so a row's place is never known.
    @classmethod
    def _FindRow(cls, option: int, name: str, otherNames) -> DomainRow | None:
        area = (cls.LIST_TROUNCE if (option == DomainOptions.TROUNCE_DOMAIN) else cls.LIST).Require()
        top = int(area.GetTopLeftCoords()[1])
        bottom = int(area.GetBottomRightCoords()[1])
        names = cls.NAMES.Require()
        MouseMove((names.GetTopLeftCoords()[0] + names.GetBottomRightCoords()[0]) // 2, (top + bottom) // 2)
        Sleep(cls.HOVER_MS)

        row = cls._ReadPage(top, bottom, name, otherNames)
        if row is not None:
            return row
        # One row less than there are, as the page shows a part of one more
        hiddenRows = len(otherNames) - len(cls._PinRows(top, bottom))
        atOtherEnd = not cls._Scroll(top, bottom, "WheelUp", 1)
        # A list opens at its top unless it was scrolled before, so down comes first
        for wheel in ("WheelDown", "WheelUp"):
            row = cls._SearchTowards(top, bottom, wheel, hiddenRows if atOtherEnd else 0, name, otherNames)
            if row is not None:
                return row
            atOtherEnd = True
        return None

    # rowsLeft: rows sure to follow before the end, which can be scrolled without a look at every step
    @classmethod
    def _SearchTowards(cls, top: int, bottom: int, wheel: str, rowsLeft: int, name: str, otherNames) -> DomainRow | None:
        atEnd = False
        for _ in range(cls.MAX_PAGES):
            if rowsLeft > 0:
                rows = min(cls.PAGE_ROWS, rowsLeft)
                rowsLeft = (rowsLeft - rows) if cls._ScrollRows(top, bottom, wheel, rows) else 0
            else:
                atEnd = cls._ScrollPage(top, bottom, wheel)
            row = cls._ReadPage(top, bottom, name, otherNames)
            if (row is not None) or atEnd:
                return row
        return None

    # =====================================================
    # Scrolling
    # =====================================================

    # Only for rows known to be there: whether the list moved
    @classmethod
    def _ScrollRows(cls, top: int, bottom: int, wheel: str, rows: int) -> bool:
        strip = cls._Strip(top, bottom)
        pins = cls._PinRows(top, bottom)
        notches = rows * cls.ROW_NOTCHES
        for sent in range(0, notches, cls.BURST_NOTCHES):
            MouseWheel(wheel, min(cls.BURST_NOTCHES, notches - sent))
            Sleep(cls.BURST_PAUSE_MS)
        moved = cls._IsInPlace(top, bottom, strip, pins) or cls._HasMoved(top, bottom, strip)
        Logger.Log(f"{wheel} {rows} rows: {'moved' if moved else 'nothing moved'}", LogLevel.VERBOSE)
        return moved

    # Whether other rows soon stand where the rows stood
    @classmethod
    def _IsInPlace(cls, top: int, bottom: int, strip: list[float], pins: list[int]) -> bool:
        still = 0
        for _ in range(cls.ROWS_POLLS):
            isOff = cls._IsOffBy(0, pins, cls._PinRows(top, bottom))
            still = (still + 1) if (isOff and cls._Differs(strip, cls._Strip(top, bottom))) else 0
            if still >= cls.ROWS_STILL_POLLS:
                return True
            Sleep(cls.STEP_POLL_MS)
        return False

    # A page further, or less at an end: whether the list is at its end
    @classmethod
    def _ScrollPage(cls, top: int, bottom: int, wheel: str) -> bool:
        for sent in range(cls.STEP_NOTCHES, cls.PAGE_NOTCHES + 1, cls.STEP_NOTCHES):
            # The page is read after its last step, so that one waits until the list stands still
            isLast = sent >= cls.PAGE_NOTCHES
            # A scroll the game dropped looks like the end, so one more notch has to prove it
            if not (cls._Step(top, bottom, wheel, isLast) or cls._Scroll(top, bottom, wheel, 1)):
                Logger.Log(f"{wheel}: at its end", LogLevel.VERBOSE)
                return True
        return False

    # Whether the list moved. Away from its ends it jumps the whole step at once, so only a last step has to settle.
    @classmethod
    def _Step(cls, top: int, bottom: int, wheel: str, isLast: bool) -> bool:
        if isLast:
            return cls._Scroll(top, bottom, wheel, cls.STEP_NOTCHES)
        strip = cls._Strip(top, bottom)
        pins = cls._PinRows(top, bottom)
        MouseWheel(wheel, cls.STEP_NOTCHES)
        for _ in range(cls.STEP_POLLS):
            Sleep(cls.STEP_POLL_MS)
            if cls._IsOffBy(Offset.DOMAIN_ROW_PITCH.Get() // 2, pins, cls._PinRows(top, bottom)):
                return True
        return cls._HasMoved(top, bottom, strip)

    # Whether the rows stand that far from where they stood, whole rows aside
    @classmethod
    def _IsOffBy(cls, pixels: int, before: list[int], after: list[int]) -> bool:
        if (not before) or (not after):
            return False
        pitch = Offset.DOMAIN_ROW_PITCH.Get()
        off = (after[0] - before[0] - pixels) % pitch
        return min(off, pitch - off) <= cls.STEP_SLACK_PX

    # Returns once the list stands still: whether it moved
    @classmethod
    def _Scroll(cls, top: int, bottom: int, wheel: str, notches: int) -> bool:
        before = cls._Strip(top, bottom)
        MouseWheel(wheel, notches)
        return cls._HasMoved(top, bottom, before)

    @classmethod
    def _HasMoved(cls, top: int, bottom: int, before: list[float]) -> bool:
        after = DomainListShift.WaitSettled(cls._StripX(), top, bottom, before)
        return cls._Differs(before, after)

    @staticmethod
    def _Differs(before: list[float], after: list[float]) -> bool:
        return float(np.abs(np.subtract(after, before)).mean()) > DomainListShift.SETTLED_DIFF

    @classmethod
    def _Strip(cls, top: int, bottom: int) -> list[float]:
        return DomainListShift.Capture(cls._StripX(), top, bottom)

    @classmethod
    def _StripX(cls) -> int:
        return int(cls.NAMES.Require().GetTopLeftCoords()[0]) + Offset.DOMAIN_NAME_STRIP.Get()

    # =====================================================
    # Reading
    # =====================================================

    # The wanted row, None when this page does not show it in full. Another scale is tried only while a row reads like no known domain.
    @classmethod
    def _ReadPage(cls, top: int, bottom: int, name: str, otherNames) -> DomainRow | None:
        pins = cls._PinRows(top, bottom)
        for scale in DEFAULT_SCALES:
            rows = cls._ReadRows(top, bottom, pins, scale)
            Logger.Log(f"Rows at scale {scale}: {[(row.pinY, row.lines) for row in rows]}", LogLevel.VERBOSE)
            for row in rows:
                if cls._IsRow(row, name, otherNames):
                    return row
            if otherNames and all(cls._IsKnown(row, otherNames) for row in rows):
                break
        return None

    # The middle of every pin whose row shows in full, client y
    @classmethod
    def _PinRows(cls, top: int, bottom: int) -> list[int]:
        area = cls.PINS.Require()
        left = int(area.GetTopLeftCoords()[0])
        pixels = ScreenSnapshot.AreaPixels(left, top, int(area.GetBottomRightCoords()[0]) - left, bottom - top)
        color = int(area.color, 16)
        wanted = np.array([color & 0xFF, (color >> 8) & 0xFF, color >> 16])
        isPin = (np.abs(pixels[:, :, :3].astype(int) - wanted) <= cls.PIN_VARIATION).all(axis=2)
        lit = np.flatnonzero(isPin.sum(axis=1) >= cls.PIN_MIN_PIXELS)
        if len(lit) == 0:
            return []
        half = Offset.DOMAIN_ROW_HALF.Get()
        groups = np.split(lit, np.flatnonzero(np.diff(lit) > (half // 2)) + 1)
        centers = [int(group[0] + group[-1]) // 2 for group in groups]
        return [top + center for center in centers if half <= center <= ((bottom - top) - half)]

    # The names are read in one go and shared out by the pin beside them: a long name takes two lines
    @classmethod
    def _ReadRows(cls, top: int, bottom: int, pins: list[int], scale: float) -> list[DomainRow]:
        rows = [DomainRow(pinY) for pinY in pins]
        origin = GetGameClientOrigin()
        names = cls.NAMES.Require()
        left = int(names.GetTopLeftCoords()[0])
        width = int(names.GetBottomRightCoords()[0]) - left
        result = OCR.FromRect(origin[0] + left, origin[1] + top, width, bottom - top,
                              {"scale": scale, "lang": Locale.OcrLanguage()})
        if not result:
            return rows
        half = Offset.DOMAIN_ROW_HALF.Get()
        for line in sorted(result.lines, key=lambda line: line.boundingRect.y):
            rect = line.boundingRect
            middle = rect.y + (rect.h // 2) - origin[1]
            for row in rows:
                if abs(middle - row.pinY) <= half:
                    row.lines.append(line.text)
        return rows

    @classmethod
    def _IsRow(cls, row: DomainRow, name: str, otherNames) -> bool:
        score = cls._Score(row, name)
        return (score <= cls.NAME_THRESHOLD) and all(score < cls._Score(row, other) for other in otherNames)

    @classmethod
    def _IsKnown(cls, row: DomainRow, names) -> bool:
        return any(cls._Score(row, name) <= cls.NAME_THRESHOLD for name in names)

    # The best score of any lines in a row: the region stands below the name, a Training Guide ribbon above it
    @staticmethod
    def _Score(row: DomainRow, name: str) -> float:
        wanted = LibOCR.NormalizeName(name)
        count = len(row.lines)
        texts = [LibOCR.NormalizeName(" ".join(row.lines[first:last]))
                 for first in range(count) for last in range(first + 1, count + 1)]
        return min((LibOCR.Score(text, wanted) for text in texts), default=1.0)

    # Backs out to the game, alerts the user and raises instead of clicking blind.
    # The log and the exception stay in English; only the alert is localized.
    @classmethod
    def _Abort(cls, messageKey: str, name: str) -> None:
        message = Lang_en.STRINGS[messageKey].replace("{name}", name)
        Logger.Log(message, LogLevel.ERROR)
        try:
            BackToScreen(Game.UI.IN_GAME, 10, 1000, 400)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)
        # nobody is there to close it; the exception reaches the report
        if not RemoteRuns.IsUnattended():
            alertText = Locale.Get(messageKey).replace("{name}", name)
            GuiBridge.Alert(alertText + "\n" + Locale.Get("stage_select.abort_blind"),
                            Locale.Get("stage_select.abort_title"))
        raise RuntimeError("DomainList: " + message)
