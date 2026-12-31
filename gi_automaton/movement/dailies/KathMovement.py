from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.input.GameInput import Send
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import Nation
from gi_automaton.movement.Legs import Legs
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.teleport.Anchor import Anchor
from gi_automaton.types.DailyNation import DailyNation
from gi_automaton.ui_navigation.PromptIcon import PromptIcon
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep


class KathMovement:
    # Difficulty (left easy, right hard):
    # Nod > Fontaine > Inazuma > rest not worth
    # Liyue and Sumeru are too hard.
    KATH_PRIORITY = [Nation.SNEZHNAYA, Nation.NOD_KRAI, Nation.FONTAINE, Nation.NATLAN, Nation.INAZUMA, Nation.MONDSTADT]

    @staticmethod
    def WalkToKathFromMondstadtWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        Send("{" + Key.MoveForward + " down}")
        Sleep(7600)
        SendKey(Key.MoveLeft, 580)
        Sleep(720)
        SendKey(Key.MoveLeft, 110)
        Sleep(1660)
        Send("{" + Key.MoveForward + " up}")
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("w")

    @staticmethod
    def WalkToKathFromInazumaWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        Send("{" + Key.MoveRight + " down}")
        Sleep(344)
        Send("{" + Key.MoveForward + " down}")
        Sleep(94)
        Send("{" + Key.MoveRight + " up}")
        Sleep(6050)
        Send("{" + Key.MoveForward + " up}")
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("w")

    @staticmethod
    def WalkToKathFromFontaineWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        Send("{" + Key.MoveLeft + " down}")
        Sleep(980)
        Send("{" + Key.MoveForward + " down}")
        Sleep(150)
        Send("{" + Key.MoveLeft + " up}")
        Sleep(1900)
        Send("{" + Key.MoveForward + " up}")
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("w")

    @staticmethod
    def WalkToKathFromNatlanWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        Send("{" + Key.MoveRight + " down}")
        Sleep(250)
        Send("{" + Key.MoveForward + " down}")
        Sleep(80)
        Send("{" + Key.MoveRight + " up}")
        Sleep(3370)
        Send("{" + Key.MoveForward + " up}")
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("w")

    @staticmethod
    def WalkToKathFromNodKraiWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        SendKey(Key.MoveForward, 560)
        Sleep(50)
        SendKey(Key.MoveRight, 650)
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("d")

    @staticmethod
    def WalkToKathFromSnezhnayaWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        SendKey(Key.MoveForward, 750)
        SendKey(Key.MoveRight, 650)
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("d")

    # The Prime Ice Communicator on the left table. The carriage door beside it has a prompt too.
    @staticmethod
    def WalkToKathFromTrainWaypoint():
        # Shorter ends beside the chair, whose "Sit" takes over the prompt; longer at the carriage door
        SendKey(Key.MoveForward, 800)
        # The prompt can show from the middle of the carpet already: go up to the table anyway
        SendKey(Key.MoveLeft, 100)
        return WorldMovement.StepUntilPrompt(Key.MoveLeft, PromptIcon.COMMUNICATOR, 6)

    # The character faces the bench, the communicator is behind it
    @staticmethod
    def WalkToKathFromTrainCraftingBench():
        return WorldMovement.StepUntilPrompt(Key.MoveBackward, PromptIcon.COMMUNICATOR, 8)

    @staticmethod
    def WalkToKath(selectedNation):
        Logger.Log("+=+=+ WalkToKath +=+=+", LogLevel.DEBUG)
        if not Legs.Has(selectedNation, Legs.START, "Kath"):
            raise RuntimeError("Not implemented for this Nation yet.")

        if Legs.Walk(selectedNation, Legs.START, "Kath"):
            Logger.Log("Kath was found.", LogLevel.DEBUG)
            return True
        Logger.Log("Kath was NOT found.", LogLevel.DEBUG)
        return False

    @staticmethod
    def ToNationKath(selectedNation):
        Logger.Log("+=+=+ ToNationKath +=+=+", LogLevel.DEBUG)
        if not Anchor.Teleport(selectedNation):
            return False
        return KathMovement.WalkToKath(selectedNation)

    @staticmethod
    def ToKath():
        Logger.Log("+=+=+ ToKath +=+=+", LogLevel.DEBUG)
        for candidate in DailyNation.Candidates("Kath"):
            if KathMovement.ToNationKath(candidate):
                return candidate
        return 0
