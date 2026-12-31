from automaton_commons.gui.ConfigPayloadCore import ConfigBlockCore, StageTablesJson
from gi_automaton.gui import GameConf
from gi_automaton.types.DailyNation import DailyNation
from gi_automaton.types.StageTeams import StageTeams

# ConfigPayload: the shared config block for show_launch/show_macro.

def ConfigBlock() -> dict:
    extras = {
        "dailies_areas": _ConfigDailiesJson(),
        "dailies_default": 0,
        **StageTablesJson(),
        "stage_teams": StageTeams.PayloadJson(),
    }
    # no events editor in Genshin
    return ConfigBlockCore("Genshin-Automaton", extras, False)


def _ConfigDailiesJson() -> dict:
    return {place: _ConfigChoicesJson(DailyNation.Choices(place)) for place in ["CraftingBench", "Kath", "Forge"]}


def _ConfigChoicesJson(choices) -> list[list]:
    return [[pair[0], pair[1]] for pair in choices]


# The account form with the choices the config block sends, for the settings the manager may change.
def AccountForm(strings: dict | None) -> list:
    return GameConf.AccountSchema(_ConfigDailiesJson(), 0, strings=strings)
