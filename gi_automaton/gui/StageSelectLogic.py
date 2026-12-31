from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus.StageSelectCore import SaveState, StageSelectHooksCore
from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from gi_automaton.Constants import Condensed
from gi_automaton.types.StageDatabase import RESIN_STEP, StageDatabase
from gi_automaton.types.StageTeams import StageTeams
from gi_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from gi_automaton.types.State import State


# StageSelect: resin math and the Genshin hooks of the shared picker flow in StageSelectCore.
class StageSelectHooks(StageSelectHooksCore):
    @staticmethod
    def EnergyLabel() -> str:
        return Locale.Get("gui.stage_select.energy")

    # The amounts the picker starts at: what ReadResin found, one run when it found nothing
    @staticmethod
    def BeforePick(preset: bool) -> None:
        gameState = State.GetInstance()
        resin = gameState.GetOcrResin()
        gameState.SetResin(resin if isinstance(resin, int) else RESIN_STEP)
        gameState.SetCondensedRuns(min(gameState.GetCondensedResin() or 0, Condensed.MAX_OWNED))

    @staticmethod
    def DefaultAmount(typeID) -> int:
        return StageDatabase.GetInstance().GetDefaultEnergy(typeID)

    @staticmethod
    def OnPicked(reply: dict) -> None:
        count = GuiBridge.JsonNum(reply, "itemCount")
        State.GetInstance().SetCondensedRuns(0 if (count == "") else count)

    # Fills the state for the run and shows the confirmation. False on Cancel: the picker opens again with the same amounts.
    @staticmethod
    def ProcessSelection(typeID, stageID, amount) -> bool:
        gameState = State.GetInstance()
        pickerResin = gameState.GetResin()

        PlanRuns(typeID, stageID, amount)
        SaveState()
        if ShowConfirmMsgBox():
            return True
        # a boss has a set price, which is not an amount for the other types
        if typeID == StageType.TROUNCE_DOMAINS:
            gameState.SetResin(pickerResin)
        Logger.Log("Stage not confirmed, back to the picker", LogLevel.DEBUG)
        return False


# Leaves the stage, its runs for `amount` resin and its team in the state. The condensed runs are set apart.
def PlanRuns(typeID, stageID, amount) -> None:
    gameState = State.GetInstance()
    stageDB = StageDatabase.GetInstance()
    gameState.SetStageTypeID(typeID)
    gameState.SetStageID(stageID)
    gameState.SetResin(stageDB.RoundEnergy(amount, typeID))
    gameState.SetRuns(stageDB.SplitEnergy(gameState.GetResin(), typeID, stageID))
    gameState.SetTeamPreset(StageTeams.TeamFor(typeID, stageID))


# The summary of the pick as OK/Cancel. True on OK.
def ShowConfirmMsgBox() -> bool:
    gameState = State.GetInstance()
    stageDB = StageDatabase.GetInstance()
    typeID = gameState.GetStageTypeID()
    stageID = gameState.GetStageID()
    condensed = gameState.GetCondensedRuns()
    runs = [str(run) for run in gameState.GetRuns()]

    rows = [{"label": Locale.Get("gui.stage_select.energy"), "value": str(gameState.GetResin())}]
    if condensed > 0:
        rows.append({"label": Locale.Get("stage_picker.condensed_resin"), "value": str(condensed)})
        runs.insert(0, f"{condensed} {Locale.Get('stage_picker.condensed_runs')}")
    rows.append({"label": Locale.Get("gui.stage_select.runs"),
                 "value": f"{condensed + len(gameState.GetRuns())} ({', '.join(runs)})"})

    image = ""
    try:
        image = ImageLoader.Get(stageDB.GetImageByIDs(typeID, stageID) + ".png")
    except RuntimeError:
        pass
    return GuiBridge.Confirm("", "", 0, "", {
        "image": image, "heading": stageDB.GetNameByID(typeID, stageID),
        "subheading": StageTypeDatabase.GetInstance().GetNameByID(typeID), "rows": rows,
    })
