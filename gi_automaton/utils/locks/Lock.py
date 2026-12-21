from automaton_commons.utils.locks.LockCore import LockCore, LockDef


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

    DEFINITIONS = [
        LockDef(CRAFT_RESIN, LockDef.COOLDOWN, {"hours": 0, "quota": 2, "quotaPeriod": LockDef.DAILY}),
        LockDef(KATH_DAILIES, LockDef.DAILY),
        LockDef(KATH_EXPEDITIONS, LockDef.DAILY),
        LockDef(FORGE_QUEUE, LockDef.DAILY),
        LockDef(MILIASTRA_DAILY, LockDef.DAILY, {"quota": 5, "quotaPeriod": LockDef.WEEKLY, "group": "Miliastra"}),
        LockDef(MILIASTRA_WEEKLY_EXP, LockDef.WEEKLY, {"group": "Miliastra"}),
        LockDef(MILIASTRA_EXTRA, LockDef.WEEKLY, {"parent": MILIASTRA_DAILY, "group": "Miliastra"}),
    ]
