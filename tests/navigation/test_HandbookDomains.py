"""Domains list of the Handbook: an entry is clicked only with the list at the end its position was measured at."""

import pytest

import gi_automaton.ui_navigation.Handbook as HandbookModule
from gi_automaton.Constants import DomainOptions
from gi_automaton.ui_navigation.Handbook import Handbook

ALL_OPTIONS = range(DomainOptions.TRAINING_GUIDE, DomainOptions.ENVISAGED_ECHOES + 1)
STAGE_OPTIONS = range(DomainOptions.ARTIFACTS, DomainOptions.TROUNCE_DOMAIN + 1)


class FakeArea:
    def GetTopLeftCoords(self):
        return [982, 230]

    def GetBottomRightCoords(self):
        return [1382, 1200]

    def GetCoords(self):
        return [1182, 715]


class FakeList:
    """The list at one of its ends or between them; `lostWheels` scrolls are dropped by the game."""

    def __init__(self) -> None:
        self.end = None
        self.selected = None
        self.lostWheels = 0
        self.wheels = []
        self.clicks = []

    def IsInScreen(self, pixels, *args):
        return pixels in (self.end, self.selected)

    def MouseWheel(self, wheel, amount):
        self.wheels.append(wheel)
        if self.lostWheels > 0:
            self.lostWheels -= 1
            return
        self.end = Handbook.Domains.LIST_TOP if (wheel == "WheelUp") else Handbook.Domains.LIST_BOTTOM

    def ClickUntil(self, coords, waitPixel, *args):
        self.clicks.append((waitPixel, self.end))
        self.selected = waitPixel


@pytest.fixture
def screen(monkeypatch):
    fake = FakeList()
    for name in ("IsInScreen", "MouseWheel", "ClickUntil"):
        monkeypatch.setattr(HandbookModule, name, getattr(fake, name))
    monkeypatch.setattr(HandbookModule, "MouseMove", lambda *args: None)
    monkeypatch.setattr(HandbookModule.PixelDef, "Require", lambda self: FakeArea())
    monkeypatch.setattr(HandbookModule.ScrollShift, "Capture", lambda *args: [])
    monkeypatch.setattr(HandbookModule.ScrollShift, "WaitSettled", lambda *args: [])
    return fake


def test_EveryOptionHasItsPosition():
    assert sorted({**Handbook.Domains.OPTIONS_AT_TOP, **Handbook.Domains.OPTIONS_AT_BOTTOM}) == list(ALL_OPTIONS)


@pytest.mark.parametrize("option", ALL_OPTIONS)
def test_BetweenTheEndsTheListIsScrolledFirst(screen, option):
    Handbook.ClickOnDomainOption(option)
    domains = Handbook.Domains
    if option == DomainOptions.TRAINING_GUIDE:
        assert screen.clicks == [(domains.OPTIONS_AT_TOP[option], domains.LIST_TOP)]
    else:
        assert screen.clicks == [(domains.OPTIONS_AT_BOTTOM[option], domains.LIST_BOTTOM)]


@pytest.mark.parametrize("option", STAGE_OPTIONS)
def test_AStageTypeIsClickedAtEitherEndWithoutAScroll(screen, option):
    domains = Handbook.Domains
    for end, options in ((domains.LIST_TOP, domains.OPTIONS_AT_TOP), (domains.LIST_BOTTOM, domains.OPTIONS_AT_BOTTOM)):
        screen.end = end
        Handbook.ClickOnDomainOption(option)
        assert screen.clicks[-1] == (options[option], end)
    assert screen.wheels == []


def test_ALostScrollIsRepeated(screen):
    screen.lostWheels = 1
    Handbook.ClickOnDomainOption(DomainOptions.SPIRAL_ABYSS)
    assert screen.wheels == ["WheelDown", "WheelDown"]
    assert len(screen.clicks) == 1


def test_NothingIsClickedWhenTheListDoesNotScroll(screen):
    screen.lostWheels = 99
    with pytest.raises(HandbookModule.ScreenNavError):
        Handbook.ClickOnDomainOption(DomainOptions.SPIRAL_ABYSS)
    assert screen.clicks == []
