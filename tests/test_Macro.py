from Fakes import FAKE_SECTIONS

from automaton_gui.screens.Macro import (
    MacroItem,
    MacroMenu,
    MacroSection,
    OpenMacroGui,
)


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _NoNotify(message):
    return None


def _AllItems():
    return [item for section in FAKE_SECTIONS for item in section.items]


def test_ButtonGridMatchesSections(qapp):
    window = MacroMenu(FAKE_SECTIONS)
    items = _AllItems()
    assert len(window._buttons) == len(items)
    assert [b.text() for b in window._buttons] == [i.label for i in items]


def test_SingleClickChoosesWithoutRun(qapp):
    chosen = []
    window = MacroMenu(FAKE_SECTIONS, onChoose=lambda i, r: chosen.append((i, r)))
    window._buttons[0].singleClicked.emit()
    assert chosen == [(_AllItems()[0].id, False)]


def test_DoubleClickRunsNow(qapp):
    chosen = []
    window = MacroMenu(FAKE_SECTIONS, onChoose=lambda i, r: chosen.append((i, r)))
    window._buttons[2].doubleClicked.emit()
    assert chosen == [(_AllItems()[2].id, True)]


def test_OpenMacroGuiRepliesChosen(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window._buttons[1].singleClicked.emit()
    item = _AllItems()[1]
    assert reply.replies == [("macro_chosen", {"id": item.id, "run": False})]


def test_OpenMacroGuiRepliesRunNow(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window._buttons[4].doubleClicked.emit()
    item = _AllItems()[4]
    assert reply.replies == [("macro_chosen", {"id": item.id, "run": True})]


def test_DismissRepliesGuiClosed(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window.close()
    assert reply.replies == [("gui_closed", {"which": "macro"})]


def test_ChooseThenCloseDoesNotDoubleReport(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window._buttons[0].singleClicked.emit()
    window.close()
    assert reply.replies == [("macro_chosen", {"id": _AllItems()[0].id, "run": False})]


def test_GridLayoutUsesSectionColumns(qapp):
    sections = [MacroSection("Two", 2, [MacroItem(str(n), str(n)) for n in range(5)])]
    window = MacroMenu(sections)
    assert len(window._buttons) == 5


def test_PresetRowHiddenByDefault(qapp):
    window = MacroMenu(FAKE_SECTIONS)
    assert window._accountCombo is None
