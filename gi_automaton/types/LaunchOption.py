from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs
from automaton_commons.types.LaunchOptionCore import LaunchOptionCore
from gi_automaton.types.StageDatabase import StageDatabase


# ==============================================
# LaunchOption: the launch modes plus their display labels and hover help.
#
# Single source of truth, shared by the launch menu (button grid) and the
# config editor (launchMode dropdown), so both always show the same names.
# ==============================================
class LaunchOption(LaunchOptionCore):
    LAUNCH = "open_game"
    LAUNCH_LOGIN = "log_in"
    DAILIES = "dailies"
    DAILIES_ENERGY = "dailies_energy"
    DAILIES_MILIASTRA = "dailies_miliastra"
    EVERYTHING = "everything"

    # key -> {label, tip, ...}, fields described in LaunchOptionCore. Order here is the launch menu order.
    BUTTONS = {
        LAUNCH: {"endsInGame": True, "label": "Open the game",
            "tip": "Just starts Genshin and stops at the login screen so you can log in yourself."},
        LAUNCH_LOGIN: {"endsInGame": True, "label": "Log in",
            "tip": "Starts Genshin, logs in and leaves you in the open world."},
        DAILIES: {"label": "Do dailies",
            "tip": "Starts Genshin, logs in and claims your Battle Pass and mail."},
        DAILIES_ENERGY: {"needsStage": True, "notWorking": True, "label": "Do dailies and resin",
            "tip": lambda: ("Not finished yet: starts Genshin, logs in, goes to the domain of your stage without fighting, "
                "then claims Battle Pass and mail.\n"
                "Currently configured auto-farm stage: " + LaunchOption.SelectedPresetStage())},
        DAILIES_MILIASTRA: {"label": "Do dailies and Miliastra",
            "tip": "Starts Genshin, logs in, claims Battle Pass and mail, then runs the Miliastra combo."},
        EVERYTHING: {"needsStage": True, "notWorking": True, "label": "Do everything",
            "tip": lambda: ("Not finished yet: starts Genshin, logs in, goes to the domain of your stage without fighting, "
                "then claims Battle Pass and mail and runs the Miliastra combo.\n"
                "Currently configured auto-farm stage: " + LaunchOption.SelectedPresetStage())},
    }

    @staticmethod
    def SelectedPresetStage() -> str:
        typeID, stageID = PresetStageIDs()
        if (typeID == 0) or (stageID == 0):
            return "not configured yet"
        return StageDatabase.GetInstance().GetNameByID(typeID, stageID)
