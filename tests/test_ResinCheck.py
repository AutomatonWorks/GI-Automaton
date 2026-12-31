"""Original and Condensed Resin are read on the Handbook's Domains tab and kept in the State."""

from types import SimpleNamespace

import numpy as np
import pytest

import gi_automaton.suites.MacroSuites as MacroSuitesModule
import gi_automaton.ui_navigation.Handbook as HandbookModule
import gi_automaton.utils.resin.ResinCheck as ResinCheckModule
from automaton_commons.libs.Ocr import OCR, Line, Rect, Result, Word
from automaton_commons.screen.capture import LibScreen
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.navigation.ScreenNav import ScreenNavError
from automaton_commons.utils.diagnostics.Logger import Logger
from gi_automaton.Constants import DomainOptions
from gi_automaton.types.State import State
from gi_automaton.ui_navigation.Handbook import Handbook
from gi_automaton.utils.resin.ResinCheck import ResinCheck

READOUT = 181
PAGE = 220


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    monkeypatch.setattr(Logger, "Log", classmethod(lambda cls, message, level=None: None))


@pytest.fixture
def bar(monkeypatch):
    """bar(read, joinedReads, digitBackground): the band reads read(options), the joined line's passes read the texts in
    turn. Returns (options the band was read with, areas captured, images the passes were given)."""
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    monkeypatch.setattr("automaton_commons.screen.capture.LibOCR.GetGameClientOrigin", lambda: [0, 0])
    monkeypatch.setattr(ResinCheckModule, "GetGameClientOrigin", lambda: [0, 0])

    def Show(read, joinedReads=("0 53/200",), digitBackground=READOUT):
        optionsSeen, areas, given = [], [], []

        def FromRect(cls, x, y, w, h, options=None):
            optionsSeen.append(options)
            text = read(options)
            return Result([Line(text, [Word(text, Rect(2281, y, 121, h))])], text)

        def AreaPixels(x, y, w, h):
            areas.append((x, y, w, h))
            pixels = np.full((h, w, 4), READOUT, np.uint8)
            pixels[:, :40] = digitBackground
            pixels[8:24, -60:-50] = 255
            return pixels

        def Recognize(image):
            given.append(image)
            return SimpleNamespace(text=joinedReads[(len(given) - 1) % len(joinedReads)])

        monkeypatch.setattr(OCR, "FromRect", classmethod(FromRect))
        monkeypatch.setattr(OCR, "Recognize", staticmethod(Recognize))
        monkeypatch.setattr(ScreenSnapshot, "AreaPixels", staticmethod(AreaPixels))
        return optionsSeen, areas, given

    return Show


@pytest.mark.parametrize(("text", "resin"), [
    ("53/200", 53), ("53 / 200", 53), ("0/200", 0), ("200/200", 200), ("2000/200", 2000), ("K. 53/200", 53),
])
def test_TheResinIsReadAtItsOwnSizeFirst(bar, text, resin):
    optionsSeen = bar(lambda options: text)[0]
    assert ResinCheck.ReadResin() == resin
    assert optionsSeen == [{"scale": 1}]


# a slash read as a 1, and an icon that swallowed the first digit of 114
@pytest.mark.parametrize(("misread", "text", "resin"), [("691200", "69/200", 69), ("KT14/200", "114/200", 114)])
def test_AMisreadPassGivesWayToTheNext(bar, misread, text, resin):
    bar(lambda options: misread if (options["scale"] == 1) else text)
    assert ResinCheck.ReadResin() == resin


@pytest.mark.parametrize("text", ["", "53200", "531200", "53"])
def test_AReadoutWithoutItsFractionIsUnread(bar, text):
    given = bar(lambda options: text)[2]
    assert ResinCheck.ReadResinBar() == (None, None)
    assert given == []


@pytest.mark.parametrize(("reads", "condensed"), [
    (["0 53/200"], 0), (["o, 53/200"], 0), (["l 531200"], 1), (["5 53 / 200"], 5),
    (["3 53/200", "3 53/200", "5 53/200"], 3),
    (["3 53/200", "5 53/200"], None),
    # nothing, over the cap, another resin, both numbers merged
    ([""], None), (["8 53/200"], None), (["3 58/200"], None), (["353/200"], None),
])
def test_AFailedCondensedResinNeverCostsTheResin(bar, reads, condensed):
    bar(lambda options: "53/200", reads)
    assert ResinCheck.ReadResinBar() == (53, condensed)


def test_TheCondensedResinIsTakenFromItsPlaceBesideTheResin(bar):
    areas = bar(lambda options: "53/200")[1]
    ResinCheck.ReadResinBar()
    assert areas == [(2281 - 151, 277, 151 + 121 + 6, 32)]


def test_TheBlankPageIsNoZero(bar):
    given = bar(lambda options: "53/200", digitBackground=PAGE)[2]
    assert ResinCheck.ReadResinBar() == (53, None)
    assert given == []


@pytest.fixture
def handbook(monkeypatch):
    """handbook(reads, isShown, isClickLost): what each look at the tab reads. Returns the options clicked."""
    def Show(reads, isShown=True, isClickLost=False):
        clicked = []

        def Click(option):
            clicked.append(option)
            if isClickLost:
                raise ScreenNavError("no end of the list")

        monkeypatch.setattr(HandbookModule, "IsInScreen", lambda *args: isShown or bool(clicked))
        monkeypatch.setattr(Handbook, "ClickOnDomainOption", Click)
        monkeypatch.setattr(ResinCheck, "ReadResinBar", lambda: reads.pop(0))
        return clicked

    return Show


@pytest.mark.parametrize(("reads", "isShown", "isClickLost", "expected", "clicks"), [
    ([(53, 0)], True, False, (53, 0), 0),
    ([(53, None), (53, 2)], True, False, (53, 2), 1),
    ([(53, None), (None, None)], True, False, (53, None), 1),
    ([(53, None)], True, True, (53, None), 1),
    ([(53, 2)], False, False, (53, 2), 1),
])
def test_TheHandbookOpensArtifactsForWhatItsEntryDoesNotShow(handbook, reads, isShown, isClickLost, expected, clicks):
    clicked = handbook(reads, isShown, isClickLost)
    assert Handbook.ReadResinBar() == expected
    assert clicked == ([DomainOptions.ARTIFACTS] * clicks)


@pytest.mark.parametrize(("bar_", "amount"), [((53, 0), 53), ((0, 5), 0), ((None, None), 0)])
def test_TheStepOpensDomainsAndKeepsBothAmounts(monkeypatch, bar_, amount):
    steps = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(MacroSuitesModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(MacroSuitesModule.Locale, "Get", lambda key: key)
    monkeypatch.setattr(Handbook, "OpenOnDomains", lambda: steps.append("domains"))
    monkeypatch.setattr(Handbook, "ReadResinBar", lambda: steps.append("read") or bar_)
    MacroSuitesModule.MacroSuites.ReadResin()
    gameState = State.GetInstance()
    assert steps == ["domains", "read"]
    assert (gameState.GetOcrResin(), gameState.GetCondensedResin(), gameState.GetResin()) == (*bar_, amount)
