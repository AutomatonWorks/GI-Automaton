from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from yorha import MouseGetPos, Sleep


# ButtonKeys whose second and third action (R and T) put the cursor back where it was.
class CursorBackKeys(ButtonKeys):
    # The game reads the cursor once per frame: moved back sooner, the click can be lost.
    CURSOR_BACK_MS = 40

    def Keys(self) -> dict:
        keys = super().Keys()
        for key in (QoLKey.SecondAction, QoLKey.ThirdAction):
            if key in self.buttons:
                keys[key] = self._ClickBackAction(self.buttons[key])
        return keys

    # A method so each closure captures its own button.
    def _ClickBackAction(self, button):
        return lambda: self.ClickAndReturn(*button.GetCoords()[:2])

    @staticmethod
    def ClickAndReturn(x: int, y: int) -> None:
        mouseX, mouseY = MouseGetPos()
        MouseClick("left", x, y, 1, 0)
        Sleep(CursorBackKeys.CURSOR_BACK_MS)
        MouseMove(mouseX, mouseY, 0)
