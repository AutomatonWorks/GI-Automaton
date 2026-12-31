"""PresetNotice: the card shown while the game starts for a preset run."""

from automaton_commons.gui.ConfigPayloadCore import StageIcon
from automaton_commons.gui.overlay.NoticeCard import NoticeCard, NoticeInfo
from automaton_commons.gui.overlay.OverlayNotice import OverlayNotice
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.miliastra.MiliastraFarm import MiliastraFarm
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.locks.Lock import Lock

END_SCREENS = ("bag", "events", "map", "battle_preparation")


class PresetNotice:

    # everything: the Miliastra combo follows the preset run
    @classmethod
    def Show(cls, typeID: int, stageID: int, everything: bool) -> None:
        stageDB = StageDatabase.GetInstance()
        infos = [NoticeInfo(Locale.Get("notice_card.account"), AccountSettings.DisplayName(AccountSettings.GetActive()))]
        if everything and cls._HasMiliastra():
            infos.append(NoticeInfo(Locale.Get("notice_card.afterwards"), Locale.Get("report.miliastra")))
        if not RemoteRuns.IsFollowed():
            infos.append(NoticeInfo(Locale.Get("gui.account_settings.end_screen.label"),
                                    Locale.Get("gui.account_settings.end_screen.option_" + cls._EndScreen())))
        OverlayNotice.ShowCard(NoticeCard(
            title=Locale.Get("notice_card.title"),
            name=stageDB.GetNameByID(typeID, stageID),
            typeName=StageTypeDatabase.GetInstance().GetNameByID(typeID),
            badge="",
            image=StageIcon(stageDB.GetImageByIDs(typeID, stageID)),
            portraits=(),
            infos=tuple(infos),
            events=Reminder.CardEvents(),
        ))

    # The cases where MiliastraCombo goes in
    @staticmethod
    def _HasMiliastra() -> bool:
        if Lock.IsUnlocked(Lock.MILIASTRA_DAILY):
            return True
        return MiliastraFarm.IsExperienceEnabled() and Lock.IsUnlocked(Lock.MILIASTRA_WEEKLY_EXP)

    # Where Game.EndLikeARun ends
    @staticmethod
    def _EndScreen() -> str:
        if Game.EndsInStygian():
            return "battle_preparation"
        location, screen = Game.EndLocationChoice(), Game.EndScreenChoice()
        if location == Game.LOCATION_MILIASTRA:
            return "popular"
        if (screen == Game.SCREEN_BATTLE_PREPARATION) and (location != Game.LOCATION_STYGIAN):
            return "events"
        return END_SCREENS[screen]
