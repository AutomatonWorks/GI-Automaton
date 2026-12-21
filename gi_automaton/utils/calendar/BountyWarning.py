from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.overlay.OverlayNotice import OverlayNotice
from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.calendar.EventCalendar import EventCalendar


# Genshin has no stage select to badge, so a live drop-bonus event (the calendar's bounties) gets a notice instead,
# once per run, before the launch menu.
class BountyWarning:
    # calendar bounty ids with a Locale text reminder.bounty.<id>, in display order
    IDS = ["LeyLineOverflow", "OverflowingAbundance", "OverflowingMastery", "OverflowingFavor"]

    shown = False

    @classmethod
    def ShowOnce(cls) -> None:
        if cls.shown:
            return
        cls.shown = True
        text = cls.Text()
        if text != "":
            GuiBridge.Alert(text, Locale.Get("bounty_warning.title"))

    @classmethod
    def Text(cls) -> str:
        calendar = EventCalendar.Load()
        if calendar is None:
            return ""
        live = {}
        for event in EventCalendar.Events(calendar, "bounties"):
            if EventCalendar.IsActive(event):
                live[event.get("id")] = event.get("multiplier", 0)

        lines = ""
        for bountyID in cls.IDS:
            if live.get(bountyID, 0) > 0:
                lines += f"{OverlayNotice.ARROW} x{live[bountyID]} {Locale.Get('reminder.bounty.' + bountyID)}\n"
        if lines == "":
            return ""
        return Locale.Get("bounty_warning.message").replace("{1}", lines)
