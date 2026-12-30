from automaton_commons.LibCommon import ClickUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import UI_TIMEOUT_MS, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset


class Handbook:
    CLOSE_BUTTON = PixelDef("0xD0B8AC", Position.C, AspectRatio.U, "Handbook.CLOSE_BUTTON", {
        Resolution.FHD: [1991, 235, Offset.NONE],
        Resolution.QHD: [2668, 313, Offset.NONE],
    })

    # Left edge of each tab, beside its text: paper coloured only while the tab is open
    EXPERIENCE_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.EXPERIENCE_TAB", {
        Resolution.FHD: [550, 257, 557, 272, Offset.NONE],
        Resolution.QHD: [746, 343, 756, 363, Offset.NONE],
    })
    COMMISSIONS_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.COMMISSIONS_TAB", {
        Resolution.FHD: [550, 358, 557, 373, Offset.NONE],
        Resolution.QHD: [746, 477, 756, 497, Offset.NONE],
    })
    DOMAINS_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.DOMAINS_TAB", {
        Resolution.FHD: [550, 459, 557, 474, Offset.NONE],
        Resolution.QHD: [746, 612, 756, 632, Offset.NONE],
    })
    ENEMIES_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.ENEMIES_TAB", {
        Resolution.FHD: [550, 560, 557, 575, Offset.NONE],
        Resolution.QHD: [746, 746, 756, 766, Offset.NONE],
    })
    GUIDE_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.GUIDE_TAB", {
        Resolution.FHD: [550, 660, 557, 675, Offset.NONE],
        Resolution.QHD: [746, 880, 756, 900, Offset.NONE],
    })
    EMBATTLE_TAB = PixelDef("0xDED2C6", Position.C, AspectRatio.U, "Handbook.EMBATTLE_TAB", {
        Resolution.FHD: [550, 761, 557, 776, Offset.NONE],
        Resolution.QHD: [746, 1015, 756, 1035, Offset.NONE],
    })

    TAB_RETRY_MS = 1000
    VARIATION = 10

    # =====================================================
    # Functions to navigate through the handbook side tabs
    # =====================================================

    @classmethod
    def _ClickOnTab(cls, tab: PixelDef) -> None:
        if IsInScreen(tab, 50, cls.VARIATION):
            return
        # As coordinates: ClickUntil clicks a coloured target only while its colour shows, and a closed tab has another
        ClickUntil(tab.GetCoords(), tab, cls.TAB_RETRY_MS, cls.VARIATION, UI_TIMEOUT_MS)

    @classmethod
    def ClickOnExperienceTab(cls):
        Logger.Log("+=+=+ ClickOnExperienceTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.EXPERIENCE_TAB)

    @classmethod
    def ClickOnCommissionsTab(cls):
        Logger.Log("+=+=+ ClickOnCommissionsTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.COMMISSIONS_TAB)

    @classmethod
    def ClickOnDomainsTab(cls):
        Logger.Log("+=+=+ ClickOnDomainsTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.DOMAINS_TAB)

    @classmethod
    def ClickOnEnemiesTab(cls):
        Logger.Log("+=+=+ ClickOnEnemiesTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.ENEMIES_TAB)

    @classmethod
    def ClickOnGuideTab(cls):
        Logger.Log("+=+=+ ClickOnGuideTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.GUIDE_TAB)

    @classmethod
    def ClickOnEmbattleTab(cls):
        Logger.Log("+=+=+ ClickOnEmbattleTab +=+=+", LogLevel.DEBUG)
        cls._ClickOnTab(cls.EMBATTLE_TAB)
