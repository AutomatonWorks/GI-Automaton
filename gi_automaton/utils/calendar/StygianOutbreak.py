import time
from datetime import UTC, date, datetime, timedelta, timezone

from automaton_commons.LibCommon import ServerTime
from automaton_commons.utils.calendar.EventCalendar import EventCalendar
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel

# Patches go live in the morning of this zone, late the day before in UTC
PATCH_ZONE = timezone(timedelta(hours=8))


# The Disturbance Outbreak: the first days of a Stygian Onslaught, the ones with the special rewards
class StygianOutbreak:

    EVENT_ID = "stygian-onslaught-disturbance-outbreak"
    # Counted from the day of the patch, in server time
    FIRST_DAY = 7
    LAST_DAY = 17

    @classmethod
    def IsRunning(cls, account="") -> bool:
        event = cls._Event(EventCalendar.Load())
        return (event is not None) and EventCalendar.IsActive(event, account)

    # When the running one ends, in the account's server time. None when none runs.
    @classmethod
    def RunsUntil(cls, account="") -> datetime | None:
        event = cls._Event(EventCalendar.Load())
        if (event is None) or (not EventCalendar.IsActive(event, account)):
            return None
        return cls._ServerTime(event["end"], account)

    # The day the next one starts, estimated from the patch when the calendar does not list it. None without a calendar
    # of the current patch.
    @classmethod
    def NextStart(cls, account="") -> date | None:
        calendar = EventCalendar.Load()
        event = cls._Event(calendar)
        if (event is not None) and (time.time() < EventCalendar.ResolveEndpoint(event["start"], account)):
            return cls._ServerTime(event["start"], account).date()
        if (calendar is None) or (time.time() >= calendar["patch"]["end"]):
            return None
        return cls._PatchDay(calendar["patch"]["end"]) + timedelta(days=cls.FIRST_DAY)

    # The calendar's own entry, or one counted from the patch
    @classmethod
    def _Event(cls, calendar: dict | None) -> dict | None:
        if calendar is None:
            return None
        for event in EventCalendar.Events(calendar, "events"):
            if event.get("id") == cls.EVENT_ID:
                return event
        Logger.Log("The calendar does not list the Disturbance Outbreak -> counting from the patch.", LogLevel.DEBUG)
        patchStart = calendar["patch"].get("start")
        if not isinstance(patchStart, int):
            return None
        patchDay = cls._PatchDay(patchStart)
        return {
            "id": cls.EVENT_ID,
            "start": {"server": f"{patchDay + timedelta(days=cls.FIRST_DAY)}T10:00"},
            "end": {"server": f"{patchDay + timedelta(days=cls.LAST_DAY)}T03:59"},
        }

    @staticmethod
    def _PatchDay(patchTime: int) -> date:
        return datetime.fromtimestamp(patchTime, UTC).astimezone(PATCH_ZONE).date()

    @staticmethod
    def _ServerTime(endpoint: dict, account) -> datetime:
        serverZone = timezone(timedelta(hours=ServerTime.ServerUtcOffset(account)))
        return datetime.fromtimestamp(EventCalendar.ResolveEndpoint(endpoint, account), serverZone)
