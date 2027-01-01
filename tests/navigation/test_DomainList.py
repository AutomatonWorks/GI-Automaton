"""Right side of the Handbook's Domains tab: a domain is found by its name, and nothing is clicked without it."""

from types import SimpleNamespace

import numpy as np
import pytest

import gi_automaton.ui_navigation.DomainList as DomainListModule
from gi_automaton.Constants import DomainOptions
from gi_automaton.ui_navigation.DomainList import DomainList, DomainRow

DOMAINS = ["Cecilia Garden", "Scars of Cursed Obsession", "Lost Mooncourt", "Ancient Watchtower",
           "Echoes of the Deep Tides", "Tower of Abject Pride", "Court of Flowing Sand",
           "Hidden Palace of Lianshan Formula"]
ROWS_SHOWN = 4
ROW_NOTCHES = 8
END_NOTCHES = (len(DOMAINS) - ROWS_SHOWN) * ROW_NOTCHES
TOP, BOTTOM = 348, 1177
PIN_COLOR = (0x40, 0x60, 0x84)


class FakeArea:
    color = "0x846040"

    def GetTopLeftCoords(self):
        return [1455, TOP]

    def GetBottomRightCoords(self):
        return [1892, BOTTOM]


class FakeList:
    """`place` is in notches from the top; `lostScrolls` scrolls are dropped by the game."""

    def __init__(self) -> None:
        self.place = 0
        self.pastEnd = 0
        self.wholePages = 0
        self.lostScrolls = 0
        self.scrolls = []
        self.clicks = []
        self.aborts = []
        self.mapOpens = True

    def ReadRows(self, top, bottom, pins, scale):
        rows = [((index * ROW_NOTCHES) - self.place, name) for index, name in enumerate(DOMAINS)]
        return [DomainRow(443 + (24 * notch), [*name.rsplit(" ", 1), "Mondstadt"]) for notch, name in rows
                if (0 <= notch <= ((ROWS_SHOWN - 1) * ROW_NOTCHES))]

    def Scroll(self, top, bottom, wheel, notches):
        self.scrolls.append(wheel)
        if self.lostScrolls > 0:
            self.lostScrolls -= 1
            return False
        before = self.place
        wanted = before + (notches if (wheel == "WheelDown") else -notches)
        self.place = max(0, min(END_NOTCHES, wanted))
        self.pastEnd = max(self.pastEnd, abs(wanted - self.place))
        return self.place != before

    def ScrollRows(self, top, bottom, wheel, rows):
        self.wholePages += 1
        return self.Scroll(top, bottom, wheel, rows * ROW_NOTCHES)

    def PinRows(self, top, bottom):
        return [row.pinY for row in self.ReadRows(top, bottom, [], 1.0)]

    def ClickWhile(self, coords, *args, **kwargs):
        self.clicks.append(coords)

    def Abort(self, messageKey, name):
        self.aborts.append(messageKey)
        raise RuntimeError(messageKey)


@pytest.fixture
def screen(monkeypatch):
    fake = FakeList()
    monkeypatch.setattr(DomainListModule.PixelDef, "Require", lambda self: FakeArea())
    monkeypatch.setattr(DomainListModule, "MouseMove", lambda *args: None)
    monkeypatch.setattr(DomainListModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(DomainListModule, "ClickWhile", fake.ClickWhile)
    monkeypatch.setattr(DomainListModule.Handbook, "ClickOnDomainOption", lambda option: None)
    monkeypatch.setattr(DomainListModule.MapNavigation, "TpPossible", lambda: fake.mapOpens)
    monkeypatch.setattr(DomainList, "_PinRows", fake.PinRows)
    monkeypatch.setattr(DomainList, "_ReadRows", fake.ReadRows)
    monkeypatch.setattr(DomainList, "_Scroll", fake.Scroll)
    monkeypatch.setattr(DomainList, "_ScrollRows", fake.ScrollRows)
    monkeypatch.setattr(DomainList, "_Step",
                        lambda top, bottom, wheel, isLast: fake.Scroll(top, bottom, wheel, DomainList.STEP_NOTCHES))
    monkeypatch.setattr(DomainList, "_Abort", fake.Abort)
    return fake


def Open(name):
    DomainList.OpenOnMap(DomainOptions.WEAPON_MATERIALS, name, [other for other in DOMAINS if (other != name)])


@pytest.mark.parametrize("place", [0, 13, END_NOTCHES])
@pytest.mark.parametrize("name", DOMAINS)
def test_EveryDomainIsFoundWhereverTheListStands(screen, name, place):
    screen.place = place
    Open(name)
    assert len(screen.clicks) == 1
    assert DOMAINS[(screen.place + ((screen.clicks[0][1] - 443) // 24)) // ROW_NOTCHES] == name


def test_AVisibleDomainNeedsNoScroll(screen):
    screen.place = END_NOTCHES
    Open("Court of Flowing Sand")
    assert screen.scrolls == []


@pytest.mark.parametrize(("after", "inside"), [
    ([540, 732], True), ([539, 731], True), ([444, 636], False), ([518, 710], False), ([], False),
])
def test_OnlyAWholeStepCountsAsInsideTheList(monkeypatch, after, inside):
    monkeypatch.setattr(type(DomainListModule.Offset.DOMAIN_ROW_PITCH), "Get", lambda self: 192)
    assert DomainList._IsOffBy(96, [444, 636], after) == inside


@pytest.mark.parametrize("pinsAfter", [[540, 732], [470, 662]])
def test_AStepIsSentOnce(monkeypatch, pinsAfter):
    wheels = []
    pins = iter([[444, 636]])
    monkeypatch.setattr(type(DomainListModule.Offset.DOMAIN_ROW_PITCH), "Get", lambda self: 192)
    monkeypatch.setattr(DomainListModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(DomainListModule, "MouseWheel", lambda wheel, amount: wheels.append((wheel, amount)))
    monkeypatch.setattr(DomainList, "_Strip", lambda top, bottom: [])
    monkeypatch.setattr(DomainList, "_HasMoved", lambda top, bottom, before: True)
    monkeypatch.setattr(DomainList, "_PinRows", lambda top, bottom: next(pins, pinsAfter))
    assert DomainList._Step(TOP, BOTTOM, "WheelDown", False)
    assert wheels == [("WheelDown", DomainList.STEP_NOTCHES)]


@pytest.mark.parametrize("place", range(END_NOTCHES + 1))
def test_AListIsHardlyPushedPastItsEnds(screen, place):
    screen.place = place
    with pytest.raises(RuntimeError):
        DomainList.OpenOnMap(DomainOptions.WEAPON_MATERIALS, "Midsummer Courtyard", DOMAINS[1:])
    assert screen.pastEnd <= DomainList.STEP_NOTCHES


@pytest.mark.parametrize(("place", "wholePages"), [(0, 1), (1, 0)])
def test_WholePagesAreScrolledOnlyFromAKnownEnd(screen, place, wholePages):
    screen.place = place
    Open("Court of Flowing Sand")
    assert screen.wholePages == wholePages


# The last capture before the rows stand in place shows them on their way, or not moved yet
@pytest.mark.parametrize(("pinsOnTheWay", "stripOnTheWay"), [([492, 684], [9.0]), ([444, 636], [0.0])])
def test_RowsAreReadOnceTheyStandInPlace(monkeypatch, pinsOnTheWay, stripOnTheWay):
    wheels = []
    pins = iter([[444, 636], pinsOnTheWay])
    strips = iter([[0.0], stripOnTheWay] if (pinsOnTheWay == [444, 636]) else [[0.0]])
    slept = []
    monkeypatch.setattr(type(DomainListModule.Offset.DOMAIN_ROW_PITCH), "Get", lambda self: 192)
    monkeypatch.setattr(DomainListModule, "Sleep", slept.append)
    monkeypatch.setattr(DomainListModule, "MouseWheel", lambda wheel, amount: wheels.append((wheel, amount)))
    monkeypatch.setattr(DomainList, "_Strip", lambda top, bottom: next(strips, [9.0]))
    monkeypatch.setattr(DomainList, "_PinRows", lambda top, bottom: next(pins, [445, 637]))
    monkeypatch.setattr(DomainList, "_HasMoved", lambda top, bottom, before: pytest.fail("no need to wait longer"))
    assert DomainList._ScrollRows(TOP, BOTTOM, "WheelDown", 3)
    assert wheels == [("WheelDown", 10), ("WheelDown", 10), ("WheelDown", 4)]
    assert slept.count(DomainList.STEP_POLL_MS) == 2


def test_ALostScrollIsNotTheEndOfTheList(screen):
    screen.lostScrolls = 1
    Open("Hidden Palace of Lianshan Formula")
    assert len(screen.clicks) == 1


def test_NothingIsClickedForAMissingDomain(screen):
    with pytest.raises(RuntimeError):
        Open("Midsummer Courtyard")
    assert screen.clicks == []
    assert screen.aborts == ["stage_select.abort_row"]


def test_AMapWithoutTeleportFails(screen):
    screen.mapOpens = False
    with pytest.raises(RuntimeError):
        Open("Cecilia Garden")
    assert screen.aborts == ["stage_select.abort_teleport"]


def test_ACloserNameWins():
    row = DomainRow(500, ["Hidden Palace of", "Zhou Formula", "Liyue"])
    assert DomainList._IsRow(row, "Hidden Palace of Zhou Formula", ["Hidden Palace of Lianshan Formula"])
    assert not DomainList._IsRow(row, "Hidden Palace of Lianshan Formula", ["Hidden Palace of Zhou Formula"])


def test_ARowCutOffAtAnEndDoesNotCount(monkeypatch):
    pixels = np.zeros((BOTTOM - TOP, 437, 4), dtype=np.uint8)
    for middle in (30, 220, 412, 800):
        pixels[middle - 20:middle + 21, 200:230, :3] = PIN_COLOR
        # the hole of the pin
        pixels[middle - 8:middle, 200:230, :3] = 0
    monkeypatch.setattr(DomainListModule.PixelDef, "Require", lambda self: FakeArea())
    monkeypatch.setattr(DomainListModule.ScreenSnapshot, "AreaPixels", lambda *args: pixels)
    monkeypatch.setattr(type(DomainListModule.Offset.DOMAIN_ROW_HALF), "Get", lambda self: 72)
    assert DomainList._PinRows(TOP, BOTTOM) == [TOP + 220, TOP + 412]


def test_ALineBelongsToThePinBesideIt(monkeypatch):
    def Line(text, y):
        return SimpleNamespace(text=text, boundingRect=SimpleNamespace(x=0, y=y, w=100, h=30))

    lines = [Line("Snezhnaya", 675), Line("Obsession", 630), Line("Cecilia Garden", 415), Line("Scars of Cursed", 585)]
    monkeypatch.setattr(DomainListModule.PixelDef, "Require", lambda self: FakeArea())
    monkeypatch.setattr(DomainListModule, "GetGameClientOrigin", lambda: (0, 0))
    monkeypatch.setattr(DomainListModule.Locale, "OcrLanguage", lambda: "en-us")
    monkeypatch.setattr(DomainListModule.OCR, "FromRect", lambda *args: SimpleNamespace(lines=lines))
    monkeypatch.setattr(type(DomainListModule.Offset.DOMAIN_ROW_HALF), "Get", lambda self: 72)
    rows = DomainList._ReadRows(TOP, BOTTOM, [443, 636], 3)
    assert [row.lines for row in rows] == [["Cecilia Garden"], ["Scars of Cursed", "Obsession", "Snezhnaya"]]
