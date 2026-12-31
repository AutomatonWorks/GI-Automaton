from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.input.GameInput import Send
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.movement.Legs import Legs
from gi_automaton.movement.WorldMovement import WorldMovement
from gi_automaton.teleport.Anchor import Anchor
from gi_automaton.ui_navigation.PromptIcon import PromptIcon
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep


class CraftingBenchMovement:
    # Difficulty (left easy, right hard):
    # Liyue > Mond > Fonta > rest not worth
    @staticmethod
    def WalkToCraftFromMondstadtWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        SendKey(Key.MoveForward, 3500)
        Sleep(47)
        Send("{" + Key.MoveLeft + " down}")
        Sleep(1250)
        Send("{" + Key.MoveForward + " down}")
        Sleep(78)
        Send("{" + Key.MoveLeft + " up}")
        Sleep(328)
        Send("{" + Key.MoveForward + " up}")
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("a")

    @staticmethod
    def WalkToCraftFromLiyueWaypoint():
        from gi_automaton.ui_navigation.Bag import Bag

        SendKey(Key.MoveForward, 400)
        Sleep(50)
        SendKey(Key.MoveLeft, 1890)
        return Bag.DIALOGUE_BOX.Wait(500) or WorldMovement.WalkUntilDialogue("a")

    # Far enough to run into the bench: a shorter walk passes it and ends at the wall
    @staticmethod
    def WalkToCraftFromTrainWaypoint():
        SendKey(Key.MoveForward, 900)
        # On the carpet the prompt switches between the bench and Katheryne
        SendKey(Key.MoveRight, 200)
        return WorldMovement.StepUntilPrompt(Key.MoveRight, PromptIcon.CRAFT, 6)

    @staticmethod
    def WalkToCraftingBench(selectedNation):
        Logger.Log("+=+=+ WalkToCraftingBench +=+=+", LogLevel.DEBUG)
        if not Legs.Has(selectedNation, Legs.START, "CraftingBench"):
            raise RuntimeError("Not implemented for this Nation yet.")

        if Legs.Walk(selectedNation, Legs.START, "CraftingBench"):
            Logger.Log("Crafting bench was found.", LogLevel.DEBUG)
            return True
        Logger.Log("Crafting bench was NOT found.", LogLevel.DEBUG)
        return False

    @staticmethod
    def ToNationCraftingBench(selectedNation):
        Logger.Log("+=+=+ ToNationCraftingBench +=+=+", LogLevel.DEBUG)
        if not Anchor.Teleport(selectedNation):
            return False
        return CraftingBenchMovement.WalkToCraftingBench(selectedNation)
