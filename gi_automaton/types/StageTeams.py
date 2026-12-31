import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.login.AccountSettings import AccountSettings

# Teams the game lets an account set up
HIGHEST_TEAM = 20
# The picker's entry for the team already selected in the game. Not 0, which the picker reads as nothing remembered.
CURRENT_TEAM = 99


# The team each stage remembers, picked in the stage picker. Stored per account as
# StageTeams=<typeId>-<stageId>:<teamId>,... (the picker writes it on confirm).
class StageTeams:
    KEY = "StageTeams"

    @classmethod
    def TeamFor(cls, typeID, stageID) -> int:
        """The number of the stage's team, 0 for the one selected in the game."""
        team = cls._Saved().get(f"{typeID}-{stageID}", CURRENT_TEAM)
        return team if (1 <= team <= HIGHEST_TEAM) else 0

    @classmethod
    def _Saved(cls) -> dict[str, int]:
        return {stage: int(team) for stage, team in re.findall(r"(\d+-\d+):(\d+)", str(AccountSettings.Read(cls.KEY, "")))}

    # Without setting keys every team is always offered and Team settings stays away
    @classmethod
    def PayloadJson(cls) -> dict:
        teams = [{"id": CURRENT_TEAM, "label": Locale.Get("stage_picker.current_team")}]
        teams += [{"id": number, "label": Locale.Get("stage_picker.team_number").format(number=number)}
                  for number in range(1, HIGHEST_TEAM + 1)]
        return {"key": cls.KEY, "default": CURRENT_TEAM, "teams": teams}
