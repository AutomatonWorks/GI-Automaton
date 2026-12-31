from automaton_commons.i18n.Locale import Locale
from automaton_commons.types.StageTypeDatabaseCore import StageTypeDatabaseCore
from gi_automaton.Constants import Condensed, DomainOptions
from gi_automaton.types.State import State


class StageEntry:
    """A stage or stage type record: its fields as attributes, hashable by identity so a type can key the stage index."""

    def __init__(self, **fields) -> None:
        self.__dict__.update(fields)


class StageType:
    ARTIFACTS = 1
    WEAPON_MATERIALS = 2
    TALENT_MATERIALS = 3
    TROUNCE_DOMAINS = 4


class StageTypeDatabase(StageTypeDatabaseCore):
    # A boss takes one claim at a set price, everything else also takes Condensed Resin
    def ExtraJson(self, typeEntry) -> dict:
        if typeEntry.id == StageType.TROUNCE_DOMAINS:
            return {"fixedAmount": 1}
        return {"runItem": {
            "label": Locale.Get("stage_picker.condensed_resin"), "runLabel": Locale.Get("stage_picker.condensed_runs"),
            "maxCount": Condensed.MAX_OWNED, "count": State.GetInstance().GetCondensedRuns(),
        }}

    # The weekly claims are only spent on a boss someone picked
    def PresetAllowed(self, typeID) -> bool:
        return typeID != StageType.TROUNCE_DOMAINS

    def GetDomainOption(self, typeID) -> int:
        """The type's entry in the Handbook's Domains tab."""
        return self.GetById(typeID).domainOption

    def _LoadAllStageTypes(self) -> None:
        self._Add(StageEntry(id=1, name="Artifacts", domainOption=DomainOptions.ARTIFACTS))
        self._Add(StageEntry(id=2, name="Weapon Materials", domainOption=DomainOptions.WEAPON_MATERIALS))
        self._Add(StageEntry(id=3, name="Talent Materials", domainOption=DomainOptions.TALENT_MATERIALS))
        self._Add(StageEntry(id=4, name="Trounce Domains", domainOption=DomainOptions.TROUNCE_DOMAIN))
