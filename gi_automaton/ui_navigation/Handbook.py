from automaton_commons.LibCommon import ClickUntil, MouseWheel
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import (
    UI_TIMEOUT_MS,
    BackToScreen,
    IsInScreen,
    OpenByKey,
    ScreenNavError,
)
from automaton_commons.screen.navigation.ScrollShift import ScrollShift
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.Constants import DomainOptions
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Game import Game
from gi_automaton.utils.hotkeys.Key import Key
from gi_automaton.utils.resin.ResinCheck import ResinCheck
from yorha.vision.PixelGroup import AllOf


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

    class Domains:
        # The + beside the Original Resin, which keeps its place whatever the amounts: its circle and its dark sign
        RESIN_BUTTON = PixelDef("0xECE5D8", Position.C, AspectRatio.U, "Handbook.Domains.RESIN_BUTTON", {
            Resolution.FHD: [1820, 210, Offset.NONE],
            Resolution.QHD: [2440, 280, Offset.NONE],
        })
        RESIN_PLUS = PixelDef("0x3B4354", Position.C, AspectRatio.U, "Handbook.Domains.RESIN_PLUS", {
            Resolution.FHD: [1820, 221, Offset.NONE],
            Resolution.QHD: [2440, 294, Offset.NONE],
        })
        RESIN_SHOWN = AllOf(RESIN_BUTTON, RESIN_PLUS)
        # From the icon column to the right edge of the entries
        LIST = PixelDef("", Position.C, AspectRatio.U, "Handbook.Domains.LIST", {
            Resolution.FHD: [727, 173, 1027, 900, Offset.NONE],
            Resolution.QHD: [982, 230, 1382, 1200, Offset.NONE],
        })
        # Cyan of an entry's icon, at this spot only while the list is scrolled to that end
        LIST_TOP = PixelDef("0x00FFFF", Position.C, AspectRatio.U, "Handbook.Domains.LIST_TOP", {
            Resolution.FHD: [727, 532, Offset.NONE],
            Resolution.QHD: [982, 710, Offset.NONE],
        })
        ARTIFACTS_ICON = PixelDef("0x00FFFF", Position.C, AspectRatio.U, "Handbook.Domains.ARTIFACTS_ICON", {
            Resolution.FHD: [727, 237, Offset.NONE],
            Resolution.QHD: [982, 316, Offset.NONE],
        })
        TROUNCE_ICON = PixelDef("0x00FFFF", Position.C, AspectRatio.U, "Handbook.Domains.TROUNCE_ICON", {
            Resolution.FHD: [727, 539, Offset.NONE],
            Resolution.QHD: [981, 719, Offset.NONE],
        })
        # Both: a row further on, the like icon of the next entry sits where the Artifacts one was
        LIST_BOTTOM = AllOf(ARTIFACTS_ICON, TROUNCE_ICON)
        # Strip above an entry's text, brown only while the entry is selected. The game moves the list when a cut off
        # entry is clicked, so each end has only entries it shows in full.
        OPTIONS_AT_TOP = {
            DomainOptions.TRAINING_GUIDE: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.TRAINING_GUIDE", {
                Resolution.FHD: [815, 205, 1025, 209, Offset.NONE],
                Resolution.QHD: [1100, 273, 1380, 279, Offset.NONE],
            }),
            DomainOptions.ARTIFACTS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.ARTIFACTS_AT_TOP", {
                Resolution.FHD: [815, 320, 1025, 324, Offset.NONE],
                Resolution.QHD: [1100, 427, 1380, 433, Offset.NONE],
            }),
            DomainOptions.WEAPON_MATERIALS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.WEAPON_MATERIALS_AT_TOP", {
                Resolution.FHD: [815, 411, 1025, 415, Offset.NONE],
                Resolution.QHD: [1100, 548, 1380, 554, Offset.NONE],
            }),
            DomainOptions.TALENT_MATERIALS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.TALENT_MATERIALS_AT_TOP", {
                Resolution.FHD: [815, 502, 1025, 506, Offset.NONE],
                Resolution.QHD: [1100, 670, 1380, 676, Offset.NONE],
            }),
            DomainOptions.TROUNCE_DOMAIN: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.TROUNCE_DOMAIN_AT_TOP", {
                Resolution.FHD: [815, 617, 1025, 621, Offset.NONE],
                Resolution.QHD: [1100, 823, 1380, 829, Offset.NONE],
            }),
        }
        OPTIONS_AT_BOTTOM = {
            DomainOptions.ARTIFACTS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.ARTIFACTS", {
                Resolution.FHD: [815, 207, 1025, 211, Offset.NONE],
                Resolution.QHD: [1100, 276, 1380, 282, Offset.NONE],
            }),
            DomainOptions.WEAPON_MATERIALS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.WEAPON_MATERIALS", {
                Resolution.FHD: [815, 298, 1025, 302, Offset.NONE],
                Resolution.QHD: [1100, 397, 1380, 403, Offset.NONE],
            }),
            DomainOptions.TALENT_MATERIALS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.TALENT_MATERIALS", {
                Resolution.FHD: [815, 389, 1025, 393, Offset.NONE],
                Resolution.QHD: [1100, 519, 1380, 525, Offset.NONE],
            }),
            DomainOptions.TROUNCE_DOMAIN: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.TROUNCE_DOMAIN", {
                Resolution.FHD: [815, 504, 1025, 508, Offset.NONE],
                Resolution.QHD: [1100, 672, 1380, 678, Offset.NONE],
            }),
            DomainOptions.SPIRAL_ABYSS: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.SPIRAL_ABYSS", {
                Resolution.FHD: [815, 620, 1025, 624, Offset.NONE],
                Resolution.QHD: [1100, 826, 1380, 832, Offset.NONE],
            }),
            DomainOptions.IMAGINARIUM_THEATER: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.IMAGINARIUM_THEATER", {
                Resolution.FHD: [815, 711, 1025, 715, Offset.NONE],
                Resolution.QHD: [1100, 948, 1380, 954, Offset.NONE],
            }),
            DomainOptions.ENVISAGED_ECHOES: PixelDef("0xAB927A", Position.C, AspectRatio.U, "Handbook.Domains.ENVISAGED_ECHOES", {
                Resolution.FHD: [815, 802, 1025, 806, Offset.NONE],
                Resolution.QHD: [1100, 1069, 1380, 1075, Offset.NONE],
            }),
        }

    TAB_RETRY_MS = 1000
    SCROLL_NOTCHES = 2  # more would stretch the list far past its end
    SCROLL_TRIES = 15
    VARIATION = 10
    RESIN_SHOW_MS = 1000

    # From anywhere in the world or its menus
    @classmethod
    def OpenOnDomains(cls) -> None:
        if not IsInScreen(cls.CLOSE_BUTTON, 50, cls.VARIATION):
            BackToScreen(Game.UI.IN_GAME, 10, 500, 300)
        OpenByKey(Key.Handbook, cls.CLOSE_BUTTON, Game.UI.IN_GAME, 5000, 50, 20000, 0, cls.VARIATION)
        cls.ClickOnDomainsTab()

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

    # =====================================================
    # Navigate the left list of the Domains tab (options)
    # =====================================================

    # The list keeps its place between visits and bounces at its ends, so it is read only once it holds still
    @classmethod
    def _ScrollDomainsTo(cls, end: PixelDef | AllOf, wheel: str) -> None:
        if IsInScreen(end, 50, cls.VARIATION):
            return
        area = cls.Domains.LIST.Require()
        x, top = area.GetTopLeftCoords()
        bottom = area.GetBottomRightCoords()[1]
        middle = area.GetCoords()
        for _ in range(cls.SCROLL_TRIES):
            MouseMove(middle[0], middle[1])
            before = ScrollShift.Capture(x, top, bottom)
            MouseWheel(wheel, cls.SCROLL_NOTCHES)
            ScrollShift.WaitSettled(x, top, bottom, before)
            if IsInScreen(end, 50, cls.VARIATION):
                return
        raise ScreenNavError(f"Could not scroll the Domains list to its end ({wheel})")

    @classmethod
    def ClickOnDomainOption(cls, option: int) -> None:
        Logger.Log(f"+=+=+ ClickOnDomainOption {option} +=+=+", LogLevel.DEBUG)
        domains = cls.Domains
        if option not in domains.OPTIONS_AT_BOTTOM:
            cls._ScrollDomainsTo(domains.LIST_TOP, "WheelUp")
            cls._ClickOnTab(domains.OPTIONS_AT_TOP[option])
        elif (option in domains.OPTIONS_AT_TOP) and IsInScreen(domains.LIST_TOP, 50, cls.VARIATION):
            cls._ClickOnTab(domains.OPTIONS_AT_TOP[option])
        else:
            cls._ScrollDomainsTo(domains.LIST_BOTTOM, "WheelDown")
            cls._ClickOnTab(domains.OPTIONS_AT_BOTTOM[option])

    # =====================================================
    # Resin at the top right of the Domains tab
    # =====================================================

    # On the opened Domains tab: (Original Resin, Condensed Resin), each None when unread. The tab opens on the entry
    # used last, and not every one has to show both: Artifacts does.
    @classmethod
    def ReadResinBar(cls) -> tuple:
        resin, condensed = cls._ReadShownResin(cls.RESIN_SHOW_MS)
        if (resin is not None) and (condensed is not None):
            return resin, condensed
        try:
            cls.ClickOnDomainOption(DomainOptions.ARTIFACTS)
        except ScreenNavError as error:
            Logger.Log(f"The resin stays unread: {error}", LogLevel.ERROR)
            return resin, condensed
        shownResin, condensed = cls._ReadShownResin(UI_TIMEOUT_MS)
        return (resin if (shownResin is None) else shownResin), condensed

    @classmethod
    def _ReadShownResin(cls, waitMs: int) -> tuple:
        if not IsInScreen(cls.Domains.RESIN_SHOWN, waitMs, cls.VARIATION):
            Logger.Log("No resin on this screen", LogLevel.DEBUG)
            return None, None
        return ResinCheck.ReadResinBar()
