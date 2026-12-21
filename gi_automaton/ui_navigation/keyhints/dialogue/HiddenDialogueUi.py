from automaton_commons.screen.capture.LibScreen import GetGameCenter
from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from gi_automaton.ui_navigation.keyhints.dialogue.DialogueKey import DialogueKey
from yorha import MouseGetPos


# After H hides the dialogue UI only a left click brings it back, so H, Esc and right click click the screen center.
# Nothing on screen marks this state: it is remembered from the H press and forgotten as soon as
# the dialogue buttons show again, or the open world does (auto-play can end the dialogue hidden).
class HiddenDialogueUi:

    hidden = False

    def __init__(self, dialogueLayouts) -> None:
        self.name = "HiddenDialogueUi"
        self.layouts = dialogueLayouts

    @staticmethod
    def Remember():
        HiddenDialogueUi.hidden = True

    @staticmethod
    def Forget():
        HiddenDialogueUi.hidden = False

    def IsOnScreen(self):
        if not HiddenDialogueUi.hidden:
            return False
        if self._DialogueShown():
            HiddenDialogueUi.hidden = False
            return False
        return True

    def Hints(self):
        return []

    def Keys(self):
        return {DialogueKey.HideUi: self._ShowUi, "Esc": self._ShowUi, "Space": self._ShowUi, "RButton": self._ShowUi}

    def _DialogueShown(self):
        for layout in self.layouts:
            if layout.IsOnScreen():
                return True
        return False

    # Not the commons Click(): its 100 ms sleep makes repeated presses sluggish.
    def _ShowUi(self):
        mouseX, mouseY = MouseGetPos()
        center = GetGameCenter()
        MouseClick("left", center[0], center[1], 1, 0)
        MouseMove(mouseX, mouseY, 0)
        HiddenDialogueUi.hidden = False
