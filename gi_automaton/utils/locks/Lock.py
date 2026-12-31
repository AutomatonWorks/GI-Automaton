from automaton_commons.utils.locks.LockCore import LockCore, LockDef
from gi_automaton.types.StageTables import TROUNCE_DOMAINS


# ==============================================
# Lock system
# ==============================================
class Lock(LockCore):
    MILIASTRA_DAILY = "MiliastraDaily"
    MILIASTRA_WEEKLY_EXP = "MiliastraWeeklyExp"
    MILIASTRA_EXTRA = "MiliastraExtra"
    CRAFT_RESIN = "CraftResin"
    KATH_DAILIES = "KathDailies"
    KATH_EXPEDITIONS = "KathExpeditions"
    FORGE_QUEUE = "ForgeQueue"
    # One claim a week for each boss; the ids are Boss(key)
    BOSS_PREFIX = "Trounce"
    BOSSES = tuple("Trounce" + key for key, _name, _domain in TROUNCE_DOMAINS)

    DEFINITIONS = [
        LockDef(CRAFT_RESIN, LockDef.COOLDOWN, {"hours": 0, "quota": 2, "quotaPeriod": LockDef.DAILY}),
        LockDef(KATH_DAILIES, LockDef.DAILY),
        LockDef(KATH_EXPEDITIONS, LockDef.DAILY),
        LockDef(FORGE_QUEUE, LockDef.DAILY),
        LockDef(MILIASTRA_DAILY, LockDef.DAILY, {"quota": 5, "quotaPeriod": LockDef.WEEKLY, "group": "Miliastra"}),
        LockDef(MILIASTRA_WEEKLY_EXP, LockDef.WEEKLY, {"group": "Miliastra"}),
        LockDef(MILIASTRA_EXTRA, LockDef.WEEKLY, {"parent": MILIASTRA_DAILY, "group": "Miliastra"}),
        *(LockDef(boss, LockDef.WEEKLY, {"group": "Trounce"}) for boss in BOSSES),
    ]

    @classmethod
    def Boss(cls, key: str) -> str:
        return cls.BOSS_PREFIX + key

    @classmethod
    def ClaimedBosses(cls, summary: str = "") -> list[str]:
        return cls.LockedOf(cls.BOSSES, summary)
