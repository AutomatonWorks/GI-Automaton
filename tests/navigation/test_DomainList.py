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
TOP, BOTTOM = 348, 1177
PIN_COLOR = (0x40, 0x60, 0x84)


class FakeArea:
    color = "0x846040"

    def GetTopLeftCoords(self):
        return [1455, TOP]

    def GetBottomRightCoords(self):
        return [1892, BOTTOM]


class FakeList:
    """Four rows of the list, a page moves it by three; `lostScrolls` scrolls are dropped by the game."""

    def __init__(self) -> None:
        self.first = 0
        self.lostScrolls = 0
        self.scrolls = []
        self.clicks = []
        self.aborts = []
        self.mapOpens = True

    def ReadRows(self, top, bottom, pins, scale):
        shown = DOMAINS[self.first:self.first + ROWS_SHOWN]
        return [DomainRow(443 + (192 * place), [*name.rsplit(" ", 1), "Mondstadt"]) for place, name in enumerate(shown)]

    def Scroll(self, top, bottom, wheel, notches):
        self.scrolls.append(wheel)
        if self.lostScrolls > 0:
            self.lostScrolls -= 1
            return False
        before = self.first
        step = 3 if (wheel == "WheelDown") else -len(DOMAINS)
        self.first = max(0, min(len(DOMAINS) - ROWS_SHOWN, self.first + step))
        return self.first != before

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
    monkeypatch.setattr(DomainList, "_PinRows", lambda top, bottom: [])
    monkeypatch.setattr(DomainList, "_ReadRows", fake.ReadRows)
    monkeypatch.setattr(DomainList, "_Scroll", fake.Scroll)
    monkeypatch.setattr(DomainList, "_Abort", fake.Abort)
    return fake


def Open(name):
    DomainList.OpenOnMap(DomainOptions.WEAPON_MATERIALS, name, [other for other in DOMAINS if (other != name)])


@pytest.mark.parametrize("first", [0, 2, 4])
@pytest.mark.parametrize("name", DOMAINS)
def test_EveryDomainIsFoundWhereverTheListStands(screen, name, first):
    screen.first = first
    Open(name)
    assert len(screen.clicks) == 1
    assert DOMAINS[screen.first + ((screen.clicks[0][1] - 443) // 192)] == name


def test_AVisibleDomainNeedsNoScroll(screen):
    screen.first = 4
    Open("Court of Flowing Sand")
    assert screen.scrolls == []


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
