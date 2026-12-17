from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey, SendKeyUntil
from automaton_commons.screen.LibScreen import GetGameClientSize
from automaton_commons.screen.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.utils import Logger as LoggerModule
from automaton_commons.utils.HumanWait import HumanWait
from automaton_commons.utils.Logger import Logger, LogLevel
from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.ui_navigation.Navigation import Back, Cancel
from gi_automaton.utils.Key import Key
from gi_automaton.utils.Lock import Lock
from yorha import Sleep


class MiliastraRewards(Miliastra):
    # =======================================
    # Claim rewards
    # =======================================
    @classmethod
    def ClaimPendingRewards(cls):
        Logger.Log("+=+=+ ClaimPendingRewards +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_claiming_rewards"))
        if (not IsInScreen(Miliastra.PAIMON_ICON, 25)) and IsInScreen(Game.UI.IN_GAME, 75):
            cls.EnterMiliastra()
        cls.ClaimOutfit()
        cls.ClaimBattlePass()

    @classmethod
    def ClaimOutfit(cls):
        Logger.Log("+=+=+ ClaimOutfit +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_claiming_outfit"))
        if not IsInScreen(Miliastra.PopularMW.STAR, 200):
            if not cls.PS_ICON.Wait(201, 0, LoggerModule.LOG_WAIT):
                Logger.Log("No red mark on the Popular Wonderlands icon, nothing to claim", LogLevel.DEBUG)
                return
            SendKeyUntil(Key.MWPopular, Miliastra.PopularMW.STAR)
        if IsInScreen(Miliastra.PopularMW.STAR, 200):
            if not cls.PopularMW.OUTFIT_TAB_ALERT.Wait(300, 0, LoggerModule.LOG_WAIT):
                Logger.Log("No outfit alert on the tab bar, nothing to claim", LogLevel.DEBUG)
                BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
                return
            maxTabPresses = 4
            tabFound = cls.PopularMW.OUTFIT_TAB_ACTIVE.Wait(150, 0, LoggerModule.LOG_WAIT)
            for _ in range(maxTabPresses):
                if tabFound:
                    break
                SendKey("e")
                Sleep(200)
                tabFound = cls.PopularMW.OUTFIT_TAB_ACTIVE.Wait(150, 0, LoggerModule.LOG_WAIT)
            if not tabFound:
                Logger.Log(f"Outfit tab NOT reached after {maxTabPresses} presses, aborting", LogLevel.DEBUG)
                BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
                return
            if cls.ClaimDailyPoint() and Lock.IsUnlocked(Lock.MILIASTRA_DAILY):
                Lock.UpdateLock(Lock.MILIASTRA_DAILY)
            cls.ClaimOutfitPieces()
            cls.ClaimBattlePassFromPopular()
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)
        else:
            BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

    # True when today's point is claimed, by this run or earlier by hand.
    @classmethod
    def ClaimDailyPoint(cls):
        if cls.PopularMW.DAILY_CLAIMED.Wait(150, 24, LoggerModule.LOG_WAIT):
            Logger.Log("Daily outfit point was already claimed", LogLevel.DEBUG)
            return True
        # Clicking again also closes the rewards popup that can hide the check mark
        maxClicks = 4
        for _ in range(maxClicks):
            Click(cls.PopularMW.CLAIM_DAILY, 450)
            if cls.PopularMW.DAILY_CLAIMED.Wait(1000, 24, LoggerModule.LOG_WAIT):
                return True
        Logger.Log(f"Daily outfit point NOT claimed after {maxClicks} clicks", LogLevel.DEBUG)
        return False

    # Each piece has its own red badge, so the badge is searched again after every claim.
    @classmethod
    def ClaimOutfitPieces(cls):
        scale = GetGameClientSize()[1] / 1080
        maxPieces = 6
        for index in range(1, maxPieces + 1):
            badge = cls.PopularMW.CLAIM_OUTFIT.Wait(1500, 24, LoggerModule.LOG_WAIT)
            if not badge:
                return
            Logger.Log(f"Claiming outfit piece {index}", LogLevel.DEBUG)
            outfitIcon = [badge[0] + (cls.PopularMW.BADGE_TO_ICON_DX * scale), badge[1] + (cls.PopularMW.BADGE_TO_ICON_DY * scale)]
            Click(outfitIcon, 300)
            # The first piece of a Set asks to lock in the selected Set
            hintClaim = cls.PopularMW.SET_HINT_CLAIM.Wait(1000, 24, LoggerModule.LOG_WAIT)
            if hintClaim:
                Logger.Log("Set hint shown, confirming the claim", LogLevel.DEBUG)
                Click(hintClaim, 300)
            Sleep(1000)
            # Rewards popup over the screen, any click closes it
            if not IsInScreen(Miliastra.PopularMW.STAR, 1000):
                Click(outfitIcon, 300)
                IsInScreen(Miliastra.PopularMW.STAR, 3000)

    @classmethod
    def ClaimBattlePassFromPopular(cls):
        Logger.Log("+=+=+ ClaimBattlePassFromPopular +=+=+", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("miliastra.step_bp_from_popular"))
        SendKey("q")
        Sleep(200)
        SendKey("q")
        Sleep(300)
        if not cls.PopularMW.WEEKLY_ALERT.Wait(300, 0, LoggerModule.LOG_WAIT):
            Logger.Log("No red mark on Weekly Quests, no BP to claim from here", LogLevel.DEBUG)
            return
        Click(cls.PopularMW.WEEKLY_ICON, 300)
        cls.ClaimBattlePassScreen()

    @classmethod
    def ClaimBattlePass(cls):
        Logger.Log("+=+=+ ClaimBattlePass +=+=+", LogLevel.INFO)
        StatusOverlay.Step(Locale.Get("miliastra.step_claiming_bp"))

        if IsInScreen(Miliastra.PAIMON_ICON, 201) and cls.BP_ICON.Wait(201, 0, LoggerModule.LOG_WAIT):
            Logger.Log("== BP was detected", LogLevel.DEBUG)
            SendKey(Key.MWPass)
            cls.ClaimBattlePassScreen()
        else:
            Logger.Log("== BP was not detected", LogLevel.DEBUG)

    @classmethod
    def ClaimBattlePassScreen(cls):
        StatusOverlay.Step(Locale.Get("miliastra.step_bp_rewards"))
        # wait until InBPScreen
        if Back.MILIASTRA.Wait(3001, 0, LoggerModule.LOG_WAIT):

            # Missions to be claimed
            mission_tab = cls.BP.MISSION.Wait(102, 0, LoggerModule.LOG_WAIT)
            Logger.Log(f"Missions Tab: {mission_tab}", LogLevel.DEBUG)
            if mission_tab:
                SendKey("e")
            # Currently possible to have 1 BP reward screen + 5 Blue gem reward screen in a row
            missions_claimable = mission_tab
            while missions_claimable:
                Logger.Log("Claiming BP (XP or Blue Gems).", LogLevel.DEBUG)
                Click(cls.BP.CLAIM, 670)
                Sleep(250)  # delay for allowing reward screen to appear
                # If a reward screen appears
                if not Back.MILIASTRA.Wait(1001, 0, LoggerModule.LOG_WAIT):
                    SendKey("esc")  # Cancel animation of reward screen
                Back.MILIASTRA.Wait(2001, 0, LoggerModule.LOG_WAIT)  # BP Level Up Screen
                missions_claimable = cls.BP.MISSION.Wait(102, 0, LoggerModule.LOG_WAIT)

            # BP Reward (like an outfit!) to be claimed
            cronicles_tab = cls.BP.REWARDS.Wait(101, 0, LoggerModule.LOG_WAIT)
            Logger.Log(f"Cronicles Tab: {cronicles_tab}", LogLevel.DEBUG)
            if cronicles_tab:
                if mission_tab:
                    Sleep(500)
                    SendKey("q")
                cls.ClaimChronicles()
        BackToScreen(Miliastra.PAIMON_ICON, 10, 500, 400)

    # A reward choice interrupts Claim All, so after each claim the tab is checked again for leftovers.
    @classmethod
    def ClaimChronicles(cls):
        maxClaims = 5
        for index in range(1, maxClaims + 1):
            Click(cls.BP.CLAIM, 400)
            if Cancel.MW_2_OPTIONS.Wait():
                Logger.Log("BP reward needs a choice, waiting for a human", LogLevel.WARN)
                GuiBridge.Alert(Locale.Get("miliastra.alert_claim_reward"), Locale.Get("alert.miliastra_title"))
                if HumanWait.ForPopup(Cancel.MW_2_OPTIONS, Locale.Get("miliastra.human_choose_reward")):
                    return
            # Reward screen covering the BP screen
            if not Back.MILIASTRA.Wait(1001, 0, LoggerModule.LOG_WAIT):
                SendKey("esc")
            Back.MILIASTRA.Wait(2001, 0, LoggerModule.LOG_WAIT)
            if not cls.BP.REWARDS.Wait(301, 0, LoggerModule.LOG_WAIT):
                return
            Logger.Log(f"Chronicles tab still has rewards, claiming again ({index}/{maxClaims})", LogLevel.DEBUG)
