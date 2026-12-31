import math

from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.types.PixelColorArea import PixelColorArea
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import LogLevel
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.CursorBackKeys import CursorBackKeys
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps
from yorha import MouseGetPos


class EventsScreen(CursorBackKeys):

    TITLE = PixelDef("", Position.L, AspectRatio.U, "EventsScreen.TITLE", {
        Resolution.FHD: [180, 128, 465, 184, Offset.NONE],
        Resolution.QHD: [240, 170, 620, 245, Offset.NONE],
    })
    # The close button and the slate event list, checked before the OCR
    CLOSE_DISC = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "EventsScreen.CLOSE_DISC", {
        Resolution.FHD: [2412, 138, Offset.NONE],
        Resolution.QHD: [3241, 184, Offset.NONE],
    })
    LIST_PANEL = PixelDef("0x4A5366", Position.C, AspectRatio.U, "EventsScreen.LIST_PANEL", {
        Resolution.FHD: [768, 602, Offset.NONE],
        Resolution.QHD: [1032, 803, Offset.NONE],
    })
    RIGHT_LABEL = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.RIGHT_LABEL", {
        Resolution.FHD: [1740, 780, 2028, 842, Offset.NONE],
        Resolution.QHD: [2333, 1040, 2718, 1122, Offset.NONE],
    })
    # Dark disc of the right button's icon, where short labels like "Go" are too small for the OCR
    NORMAL_DISC_LEFT = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.NORMAL_DISC_LEFT", {
        Resolution.FHD: [1775, 810, Offset.NONE],
        Resolution.QHD: [2380, 1080, Offset.NONE],
    })
    NORMAL_DISC_RIGHT = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.NORMAL_DISC_RIGHT", {
        Resolution.FHD: [1807, 810, Offset.NONE],
        Resolution.QHD: [2422, 1080, Offset.NONE],
    })
    # Top and bottom too: a letter of the label can be as dark as the disc
    NORMAL_DISC_TOP = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.NORMAL_DISC_TOP", {
        Resolution.FHD: [1791, 794, Offset.NONE],
        Resolution.QHD: [2401, 1059, Offset.NONE],
    })
    NORMAL_DISC_BOTTOM = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.NORMAL_DISC_BOTTOM", {
        Resolution.FHD: [1791, 826, Offset.NONE],
        Resolution.QHD: [2401, 1101, Offset.NONE],
    })
    # "Go to Quest" alone on the page sits further left than with a button beside it
    QUEST_DISC_LEFT = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.QUEST_DISC_LEFT", {
        Resolution.FHD: [1718, 810, Offset.NONE],
        Resolution.QHD: [2304, 1080, Offset.NONE],
    })
    QUEST_DISC_RIGHT = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.QUEST_DISC_RIGHT", {
        Resolution.FHD: [1750, 810, Offset.NONE],
        Resolution.QHD: [2346, 1080, Offset.NONE],
    })
    QUEST_DISC_TOP = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.QUEST_DISC_TOP", {
        Resolution.FHD: [1734, 794, Offset.NONE],
        Resolution.QHD: [2325, 1059, Offset.NONE],
    })
    QUEST_DISC_BOTTOM = PixelDef("0x313131", Position.C, AspectRatio.U, "EventsScreen.QUEST_DISC_BOTTOM", {
        Resolution.FHD: [1734, 826, Offset.NONE],
        Resolution.QHD: [2325, 1101, Offset.NONE],
    })
    NORMAL_DISC = [NORMAL_DISC_LEFT, NORMAL_DISC_RIGHT, NORMAL_DISC_TOP, NORMAL_DISC_BOTTOM]
    QUEST_DISC = [QUEST_DISC_LEFT, QUEST_DISC_RIGHT, QUEST_DISC_TOP, QUEST_DISC_BOTTOM]
    LEFT_LABEL = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.LEFT_LABEL", {
        Resolution.FHD: [1474, 780, 1745, 842, Offset.NONE],
        Resolution.QHD: [1978, 1040, 2340, 1122, Offset.NONE],
    })
    RIGHT_BUTTON = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.RIGHT_BUTTON", {
        Resolution.FHD: [1900, 812, Offset.NONE],
        Resolution.QHD: [2546, 1082, Offset.NONE],
    })
    LEFT_BUTTON = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.LEFT_BUTTON", {
        Resolution.FHD: [1603, 812, Offset.NONE],
        Resolution.QHD: [2150, 1082, Offset.NONE],
    })

    F_CAP_QUEST = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.F_CAP_QUEST", {
        Resolution.FHD: [1714, 830, Offset.NONE],
        Resolution.QHD: [2299, 1106, Offset.NONE],
    })
    F_CAP_NORMAL = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.F_CAP_NORMAL", {
        Resolution.FHD: [1771, 830, Offset.NONE],
        Resolution.QHD: [2375, 1106, Offset.NONE],
    })
    # "Go to Challenge" with no icon, a wider button that starts further left
    F_CAP_WIDE = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.F_CAP_WIDE", {
        Resolution.FHD: [1728, 830, Offset.NONE],
        Resolution.QHD: [2318, 1106, Offset.NONE],
    })
    R_CAP_PILL = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.R_CAP_PILL", {
        Resolution.FHD: [1484, 830, Offset.NONE],
        Resolution.QHD: [1992, 1106, Offset.NONE],
    })
    R_CAP_PREVIEW = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.R_CAP_PREVIEW", {
        Resolution.FHD: [1451, 830, Offset.NONE],
        Resolution.QHD: [1948, 1106, Offset.NONE],
    })
    Q_CAP = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.Q_CAP", {
        Resolution.FHD: [1486, 346, Offset.NONE],
        Resolution.QHD: [1995, 461, Offset.NONE],
    })
    E_CAP = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.E_CAP", {
        Resolution.FHD: [2002, 346, Offset.NONE],
        Resolution.QHD: [2683, 461, Offset.NONE],
    })

    BUBBLE_FIRST = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.BUBBLE_FIRST", {
        Resolution.FHD: [1555, 346, Offset.NONE],
        Resolution.QHD: [2087, 461, Offset.NONE],
    })
    BUBBLE_SECOND = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.BUBBLE_SECOND", {
        Resolution.FHD: [1652, 346, Offset.NONE],
        Resolution.QHD: [2216, 461, Offset.NONE],
    })
    # Only the selected bubble has the cyan bar under it
    UNDERLINE = PixelDef("0x69E0FF", Position.C, AspectRatio.U, "EventsScreen.UNDERLINE", {
        Resolution.FHD: [1490, 392, 2075, 396, Offset.NONE],
        Resolution.QHD: [2000, 523, 2780, 527, Offset.NONE],
    })
    UNDERLINE_FIRST = PixelDef("", Position.C, AspectRatio.U, "EventsScreen.UNDERLINE_FIRST", {
        Resolution.FHD: [1508, 394, Offset.NONE],
        Resolution.QHD: [2024, 525, Offset.NONE],
    })

    # The first match wins, so "quest" goes first: its button sits further left than the others
    RIGHT_BUTTONS = [
        ["quest", "events.go_to_quest"],
        ["normal", "events.view_progress"],
        ["normal", "events.go"],
        ["normal", "events.try"],
        ["normal", "events.go_to_odes"],
        ["challenge", "events.go_to_challenge"],
    ]
    LEFT_BUTTONS = [
        ["pill", "events.select_stella"],
        ["pill", "events.go_to_miliastra"],
        ["pill", "events.reward_preview"],
        ["preview", "events.character_preview"],
    ]
    F_CAPS = {"quest": F_CAP_QUEST, "normal": F_CAP_NORMAL, "wide": F_CAP_WIDE}
    R_CAPS = {"pill": R_CAP_PILL, "preview": R_CAP_PREVIEW}
    PIXEL_VARIATION = 14

    MAX_BUBBLES = 6
    # PixelDef.Wait loops forever on 0
    SEARCH_MS = 1
    UNDERLINE_VARIATION = 32

    def __init__(self) -> None:
        marker = AllMarkers(
            PixelMarker([EventsScreen.CLOSE_DISC, EventsScreen.LIST_PANEL], EventsScreen.PIXEL_VARIATION),
            OcrMarker(EventsScreen.TITLE, "screen.events_overview"))
        super().__init__("EventsScreen", marker, {}, KeyCaps.CORNER)
        self.right = ""
        self.left = ""
        self._hintSets = {}
        self._lastLabels = ""

    def IsOnScreen(self):
        if not self.marker.IsOnScreen():
            return False
        # Both labels are read by OCR; while they look the same as last time the last reading stands
        signature = self._LabelSignature()
        if (signature == "") or (signature != self._lastLabels):
            self.right = self._ReadRight()
            self.left = self._ReadButton(EventsScreen.LEFT_LABEL, EventsScreen.LEFT_BUTTONS)
            self._lastLabels = signature
        return True

    @staticmethod
    def _LabelSignature():
        signature = ""
        for label in [EventsScreen.RIGHT_LABEL, EventsScreen.LEFT_LABEL, EventsScreen.QUEST_DISC_LEFT,
                      EventsScreen.NORMAL_DISC_LEFT]:
            area = label.Get()
            if not area:
                return ""
            if isinstance(area, PixelColorArea):
                topLeft = area.GetTopLeftCoords()
                bottomRight = area.GetBottomRightCoords()
            else:
                topLeft = area.GetCoords()
                bottomRight = topLeft
            part = ScreenSnapshot.Signature(topLeft[0], topLeft[1], bottomRight[0], bottomRight[1])
            if part == "":
                return ""
            signature += f"{part},"
        return signature

    def _ReadRight(self):
        label = self._ReadButton(EventsScreen.RIGHT_LABEL, EventsScreen.RIGHT_BUTTONS)
        if label == "quest":
            return "quest" if self._DiscOn(EventsScreen.QUEST_DISC) else "normal"
        if label == "challenge":
            return "normal" if self._DiscOn(EventsScreen.NORMAL_DISC) else "wide"
        if (label == "") and self._DiscOn(EventsScreen.NORMAL_DISC):
            return "normal"
        return label

    @staticmethod
    def _DiscOn(disc):
        return PixelMarker(disc, EventsScreen.PIXEL_VARIATION).IsOnScreen()

    def Hints(self):
        signature = f"{self.right}|{self.left}"
        if signature not in self._hintSets:
            self._hintSets[signature] = self._BuildHints()
        return self._hintSets[signature]

    def Keys(self):
        keys = {}
        if self.right != "":
            keys[QoLKey.MainAction] = lambda: self._ClickIf(self.right, EventsScreen.RIGHT_BUTTON)
        if self.left != "":
            keys[QoLKey.SecondAction] = self._ClickLeft
        if self.left == "preview":
            keys[QoLKey.Previous] = lambda: self._MoveBubble(-1)
            keys[QoLKey.Next] = lambda: self._MoveBubble(1)
        return keys

    @staticmethod
    def _ReadButton(area, buttons):
        result = LibOCR.FromArea(area)
        if not result:
            return ""
        for button in buttons:
            if LibOCR.NameMatches(result.text, Locale.Get(button[1]), 0.30, LogLevel.VERYVERBOSE):
                return button[0]
        return ""

    def _BuildHints(self):
        hints = []
        if self.right != "":
            hints.append(self._Cap(QoLKey.MainAction, EventsScreen.F_CAPS[self.right]))
        if self.left != "":
            hints.append(self._Cap(QoLKey.SecondAction, EventsScreen.R_CAPS[self.left]))
        if self.left == "preview":
            hints.append(self._Cap(QoLKey.Previous, EventsScreen.Q_CAP))
            hints.append(self._Cap(QoLKey.Next, EventsScreen.E_CAP))
        return hints

    @staticmethod
    def _Cap(key, at):
        return {"rows": [[{"key": key, "label": key.upper()}]], "at": at, "style": KeyCaps.CORNER}

    # The press re-reads the screen, so the variant can be gone by then
    def _ClickIf(self, variant, button):
        if variant != "":
            self._Click(button)

    def _ClickLeft(self):
        if self.left != "":
            self.ClickAndReturn(*EventsScreen.LEFT_BUTTON.GetCoords()[:2])

    def _MoveBubble(self, step):
        if self.left != "preview":
            return
        hit = EventsScreen.UNDERLINE.Wait(EventsScreen.SEARCH_MS, EventsScreen.UNDERLINE_VARIATION, False)
        if not hit:
            return
        first = EventsScreen.BUBBLE_FIRST.GetCoords()
        pitch = EventsScreen.BUBBLE_SECOND.GetCoords()[0] - first[0]
        selected = math.floor(((hit[0] - EventsScreen.UNDERLINE_FIRST.GetCoords()[0]) / pitch) + 0.5) + 1
        target = selected + step
        if (target < 1) or (target > EventsScreen.MAX_BUBBLES):
            return
        mouseX, mouseY = MouseGetPos()
        MouseClick("left", first[0] + ((target - 1) * pitch), first[1], 1, 0)
        MouseMove(mouseX, mouseY, 0)

    @staticmethod
    def All() -> list:
        return [EventsScreen()]
