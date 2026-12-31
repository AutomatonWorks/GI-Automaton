from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import MoveCamera, SendKey
from automaton_commons.screen.input.GameInput import Send
from automaton_commons.screen.navigation.ScreenNav import IsInScreen, WaitGone
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.ui_navigation.MinimapArrow import AngleBetween, MinimapArrow
from gi_automaton.utils.hotkeys.Key import Key
from yorha import Sleep, TickCount


# In-World Movement Functions
class WorldMovement:
    FACE_TOLERANCE = 4
    FACE_TRIES = 12
    # So many turns in a row that leave the arrow where it was: the minimap turns instead of the arrow
    STUCK_TRIES = 3
    STUCK_TOLERANCE = 1
    # Mouse counts for one degree on the PC it was measured on; Face lowers the turns where the camera is faster
    COUNTS_PER_DEGREE = 10
    # Longer mouse moves would reach the edge of a small window
    MAX_TURN = 90
    # A smaller share of the asked turn means the game dropped the tap
    TAP_TAKEN_SHARE = 0.1
    # The camera swings on for a moment: a tap before it stands takes a direction on the way
    CAMERA_TURN_MS = 120
    FACE_TAP_MS = 60
    TURN_START_MS = 50
    TURN_POLL_MS = 50
    TURN_TIMEOUT_MS = 1500
    STEP_MS = 100
    PROMPT_IN_MS = 300
    PROMPT_VARIATION = 40
    WALK_PROMPT_VARIATION = 10
    STAND_STILL_MS = 400
    INTERACT_AGAIN_MS = 1500
    INTERACT_TIMEOUT_MS = 4500

    @staticmethod
    def ResetCamera():
        SendKey(Key.ResetCamera, 50)
        Sleep(400)

    # Turns the character and the camera behind it to that many degrees clockwise from north. The minimap must have
    # north at the top. A tap forward makes the character take the camera's direction.
    @classmethod
    def Face(cls, degrees: float) -> bool:
        countsPerDegree = cls.COUNTS_PER_DEGREE
        cls.ResetCamera()
        facing = cls._SettledFacing()
        stuck = 0
        for attempt in range(1, cls.FACE_TRIES + 1):
            if facing is None:
                Logger.Log("No arrow on the minimap, the character keeps its direction", LogLevel.ERROR)
                return False
            missing = AngleBetween(facing, degrees)
            Logger.Log(f"Facing {facing}, {missing} degrees to go, try {attempt}", LogLevel.DEBUG)
            if abs(missing) <= cls.FACE_TOLERANCE:
                return True
            asked = max(-cls.MAX_TURN, min(cls.MAX_TURN, missing))
            MoveCamera(asked * countsPerDegree)
            Sleep(cls.CAMERA_TURN_MS)
            SendKey(Key.MoveForward, cls.FACE_TAP_MS)
            Sleep(cls.TURN_START_MS)
            before, facing = facing, cls._SettledFacing()
            if facing is None:
                continue
            stuck = (stuck + 1) if (abs(AngleBetween(before, facing)) <= cls.STUCK_TOLERANCE) else 0
            if stuck >= cls.STUCK_TRIES:
                raise RuntimeError(Locale.Get("movement.error.minimap_rotates"))
            # A fast camera can turn past 180 degrees, so the turn is counted from where it should have ended
            share = (asked + AngleBetween(before + asked, facing)) / asked
            if share < cls.TAP_TAKEN_SHARE:
                cls.ResetCamera()
            elif abs(asked) >= (cls.MAX_TURN / 4):
                # The game drops part of some camera moves, so only a turn that went too far tells the camera's speed
                countsPerDegree /= max(1, share)
        Logger.Log(f"The character does not turn to {degrees} degrees", LogLevel.ERROR)
        return False

    # The arrow's angle once it stands still
    @classmethod
    def _SettledFacing(cls) -> float | None:
        start = TickCount()
        facing = MinimapArrow.Read()
        while (TickCount() - start) < cls.TURN_TIMEOUT_MS:
            Sleep(cls.TURN_POLL_MS)
            last, facing = facing, MinimapArrow.Read()
            if (facing is not None) and (facing == last):
                break
        return facing

    # Steps in that direction until the prompt shows, at most so many
    @classmethod
    def StepUntilPrompt(cls, direction, prompt, steps: int) -> bool:
        for step in range(steps + 1):
            if prompt.Wait(cls.PROMPT_IN_MS, cls.PROMPT_VARIATION):
                # The last step can still carry the character on to the next prompt
                Sleep(cls.STAND_STILL_MS)
                if prompt.Wait(1, cls.PROMPT_VARIATION):
                    Logger.Log(f"The prompt is there after {step} steps", LogLevel.DEBUG)
                    return True
            if step < steps:
                SendKey(direction, cls.STEP_MS)
        Logger.Log(f"No prompt after {steps} steps", LogLevel.DEBUG)
        return False

    # Holds forward until any interact prompt shows
    @classmethod
    def WalkToPrompt(cls, timeout: int = 5000) -> bool:
        from gi_automaton.ui_navigation.Game import Game

        Send("{" + Key.MoveForward + " down}")
        try:
            atPrompt = bool(IsInScreen(Game.UI.INTERACT_PROMPT, timeout, cls.WALK_PROMPT_VARIATION))
        finally:
            Send("{" + Key.MoveForward + " up}")
        Logger.Log("At the prompt" if atPrompt else f"No prompt after walking {timeout} ms",
                   LogLevel.DEBUG if atPrompt else LogLevel.ERROR)
        return atPrompt

    # True once the HUD is gone, which takes a moment. The game drops some keys.
    @classmethod
    def Interact(cls) -> bool:
        from gi_automaton.ui_navigation.Bag import Bag
        from gi_automaton.ui_navigation.Game import Game

        sawPrompt = Bag.DIALOGUE_BOX.Wait(1)
        start = TickCount()
        SendKey(Key.Interact)
        while not WaitGone(Game.UI.IN_GAME, cls.INTERACT_AGAIN_MS):
            if (TickCount() - start) >= cls.INTERACT_TIMEOUT_MS:
                Logger.Log("Nothing opened on the interact key", LogLevel.ERROR)
                return False
            # Without its prompt the key was taken, by a seat for example, and another one could pick a dialogue option
            if (not sawPrompt) or Bag.DIALOGUE_BOX.Wait(1):
                SendKey(Key.Interact)
        return True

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
