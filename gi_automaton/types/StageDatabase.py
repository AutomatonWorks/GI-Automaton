from automaton_commons.i18n.Locale import Locale
from automaton_commons.types.StageDatabaseCore import StageDatabaseCore
from gi_automaton.types.StageTables import ARTIFACTS, TALENT_MATERIALS, TROUNCE_DOMAINS, WEAPON_MATERIALS
from gi_automaton.types.StageTypeDatabase import StageEntry, StageType, StageTypeDatabase
from gi_automaton.types.State import State
from gi_automaton.utils.calendar.DomainDays import DomainDays
from gi_automaton.utils.locks.Lock import Lock

RESIN_STEP = 20
# The first three trounce claims of a week are cheaper
TROUNCE_CHEAP_CLAIMS = 3
TROUNCE_CHEAP_COST = 30
TROUNCE_COST = 60

# What the list shows for names too long for it
SHORTENED = (("Philosophies of ", ""), (" in the Echoing Woods", ""), ("A Day Carved From Rising Winds", "Rising Winds"))


class StageDatabase(StageDatabaseCore):
    # =========================
    # Energy hooks (StageEnergyCore)
    # =========================

    RunSplit = "fill"
    EnergyStepper = True

    def GetEnergyStepByType(self, typeID) -> int:
        """Resin of the smallest run."""
        return self._TrounceCost() if (typeID == StageType.TROUNCE_DOMAINS) else RESIN_STEP

    def GetMaxUnitsPerRun(self, typeID, stageID=0) -> int:
        return 1 if (typeID == StageType.TROUNCE_DOMAINS) else 2

    # 0 resin is fine: Condensed Resin can pay for all the runs
    def GetEnergyRange(self, typeID) -> list[int]:
        if typeID == StageType.TROUNCE_DOMAINS:
            cost = self._TrounceCost()
            return [cost, cost]
        return [0, super().GetEnergyRange(typeID)[1]]

    def GetDefaultEnergy(self, typeID) -> int:
        if typeID == StageType.TROUNCE_DOMAINS:
            return self._TrounceCost()
        resin = State.GetInstance().GetResin()
        return resin - (resin % RESIN_STEP)

    def RoundEnergy(self, amount, typeID, bonus=0) -> int:
        low, high = self.GetEnergyRange(typeID)
        return max(low, min(high, amount - (amount % self.GetEnergyStepByType(typeID))))

    def EnergyNote(self, typeID) -> str:
        if typeID != StageType.TROUNCE_DOMAINS:
            return ""
        cheapLeft = self._CheapClaimsLeft()
        if cheapLeft == 0:
            return ""
        return Locale.Get("stage_picker.cheap_claims_left").format(
            left=cheapLeft, max=TROUNCE_CHEAP_CLAIMS, cost=TROUNCE_CHEAP_COST)

    # Built once for each picker, so the claims get one log line there
    def EnergyPayloadJson(self, bonusJson: dict | None = None) -> dict:
        Lock.ClaimedBosses("Trounce claims")
        return super().EnergyPayloadJson(bonusJson)

    @staticmethod
    def _CheapClaimsLeft() -> int:
        return max(0, TROUNCE_CHEAP_CLAIMS - len(Lock.ClaimedBosses()))

    @classmethod
    def _TrounceCost(cls) -> int:
        return TROUNCE_CHEAP_COST if (cls._CheapClaimsLeft() > 0) else TROUNCE_COST

    # =========================
    # Availability
    # =========================

    def UnavailableReason(self, stage) -> str:
        """Why the stage cannot run today, "" when it can."""
        if hasattr(stage, "rotation") and (not DomainDays.IsOpen(stage.rotation)):
            return Locale.Get("stage_picker.only_open_on").format(days=", ".join(DomainDays.Names(stage.rotation)))
        if hasattr(stage, "lock") and (len(Lock.LockedOf([stage.lock])) > 0):
            return Locale.Get("stage_picker.already_claimed")
        return ""

    def ExtraJson(self, stage) -> dict:
        extra = super().ExtraJson(stage)
        reason = self.UnavailableReason(stage)
        label = self._ShortName(stage.name)
        if reason != "":
            extra["unavailable"] = reason
        if hasattr(stage, "rotation"):
            if reason == "":
                extra["status"] = Locale.Get("stage_picker.open_today")
            else:
                label += f" ({'/'.join(DomainDays.Names(stage.rotation))})"
        elif reason != "":
            extra["status"] = Locale.Get("stage_picker.claimed")
        if label != stage.name:
            extra["label"] = label
        return extra

    @staticmethod
    def _ShortName(name: str) -> str:
        for long, short in SHORTENED:
            name = name.replace(long, short)
        return name

    # =========================
    # Domains
    # =========================

    def GetDomain(self, typeID, stageID) -> str:
        """The stage's domain, as the Handbook lists it."""
        return self.GetByIDs(typeID, stageID).domain

    def GetOtherDomains(self, typeID, stageID) -> list[str]:
        """The other domains the Handbook lists under the same entry."""
        own = self.GetDomain(typeID, stageID)
        return sorted({stage.domain for stage in self.GetByTypeID(typeID).values()} - {own})

    # =========================
    # Data load
    # =========================

    # Newest artifacts first; the other lists follow the regions
    def _IsDescending(self, typeID) -> bool:
        return typeID == StageType.ARTIFACTS

    def _LoadAllStages(self) -> None:
        types = StageTypeDatabase.GetInstance()
        artifacts = types.GetById(StageType.ARTIFACTS)
        for stageID, (name, domain) in enumerate(ARTIFACTS, start=1):
            self._Add(StageEntry(id=stageID, type=artifacts, name=name, domain=domain, image=f"Artifacts-{stageID:03d}"))
        self._AddSeries(types.GetById(StageType.WEAPON_MATERIALS), WEAPON_MATERIALS, "Weapons")
        self._AddSeries(types.GetById(StageType.TALENT_MATERIALS), TALENT_MATERIALS, "Talents")
        trounce = types.GetById(StageType.TROUNCE_DOMAINS)
        for stageID, (key, name, domain) in enumerate(TROUNCE_DOMAINS, start=1):
            self._Add(StageEntry(id=stageID, type=trounce, name=name, domain=domain, lock=Lock.Boss(key),
                                 image=f"Trounce-{stageID:03d}"))

    def _AddSeries(self, stageType, table, art: str) -> None:
        stageID = 0
        for domain, series in table:
            for rotation, name in enumerate(series):
                stageID += 1
                self._Add(StageEntry(id=stageID, type=stageType, name=name, domain=domain, rotation=rotation,
                                     image=f"{art}-{stageID:03d}"))
