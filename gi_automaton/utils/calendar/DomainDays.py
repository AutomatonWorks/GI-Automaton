from datetime import timedelta

from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ServerTime
from gi_automaton.utils.calendar.ResetRules import ResetRules
from yorha import ANow, ParseTimestamp

DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SUNDAY = 6


class DomainDays:
    """Which of a weapon or talent domain's three series drops today. Rotation 0 is Monday and Thursday, 1 Tuesday
    and Friday, 2 Wednesday and Saturday; Sunday has all three."""

    # The server's day, which starts at its daily reset
    @staticmethod
    def Today() -> int:
        serverNow = ParseTimestamp(ServerTime.ToServer(ANow()))
        return (serverNow - timedelta(hours=ResetRules.HOUR)).weekday()

    @staticmethod
    def Days(rotation: int) -> tuple[int, int, int]:
        return (rotation, rotation + 3, SUNDAY)

    @classmethod
    def IsOpen(cls, rotation: int) -> bool:
        return cls.Today() in cls.Days(rotation)

    @classmethod
    def Names(cls, rotation: int) -> list[str]:
        return [Locale.Get(f"weekday.{DAY_KEYS[day]}") for day in cls.Days(rotation)]
