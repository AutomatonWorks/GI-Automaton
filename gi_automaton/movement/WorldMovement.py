from automaton_commons.LibCommon import SendKey
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep, TickCount


# In-World Movement Functions
class WorldMovement:
    @staticmethod
    def ResetCamera():
        SendKey(Key.ResetCamera, 50)
        Sleep(400)

    @staticmethod
    def WalkUntilDialogue(direction, timeout=10000, checkInterval=250, checkDuration=250):
        from gi_automaton.ui_navigation.Bag import Bag

        start = TickCount()
        while (TickCount() - start) < timeout:
            SendKey(direction, checkInterval)
            if Bag.DIALOGUE_BOX.Wait(checkDuration):
                return True
        Logger.Log(f"WalkUntilDialogue: timed out after {timeout} ms", LogLevel.DEBUG)
        return False
