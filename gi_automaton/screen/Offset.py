from automaton_commons.screen.capture.LibScreen import Resolution
from automaton_commons.screen.resolution.OffsetDef import OffsetDef


class Offset:
    NONE = 0
    KATH = OffsetDef({
        Resolution.FHD: 109,
        Resolution.QHD: 142
    })
    LEFT = OffsetDef({
        Resolution.FHD: 72,
        Resolution.QHD: 94
    })
    ONE = OffsetDef({
        Resolution.FHD: 1,
        Resolution.QHD: 1
    })

    BAG_ITEM_SPACING_X = OffsetDef({
        Resolution.FHD: 140,
        Resolution.QHD: 189
    })

    MAP_MENU_X = OffsetDef({
        Resolution.FHD: 298,
        Resolution.QHD: 397
    })

    MAP_MENU_Y = OffsetDef({
        Resolution.FHD: 103,
        Resolution.QHD: 138
    })

    MAP_MENU_GROUP_GAP = OffsetDef({
        Resolution.FHD: 16,
        Resolution.QHD: 21
    })

    MAP_MENU_HEADER_LINE = OffsetDef({
        Resolution.FHD: 38,
        Resolution.QHD: 51
    })

    # Vertical spacing between achievement rows in the Miliastra Collection reset menu.
    ACHIEVEMENT_ROW = OffsetDef({
        Resolution.FHD: 96,
        Resolution.QHD: 128
    })

    # Handbook, Domains: from the middle of a row to where its name and region end
    DOMAIN_ROW_HALF = OffsetDef({
        Resolution.FHD: 54,
        Resolution.QHD: 72
    })
    # From one domain to the next
    DOMAIN_ROW_PITCH = OffsetDef({
        Resolution.FHD: 144,
        Resolution.QHD: 192
    })
    # From the left edge of the names to a column that every name crosses
    DOMAIN_NAME_STRIP = OffsetDef({
        Resolution.FHD: 34,
        Resolution.QHD: 45
    })

    # The Condensed Resin is one digit in a readout of its own: both ends of its area, measured back from the first
    # digit of the Original Resin
    CONDENSED_LEFT = OffsetDef({
        Resolution.FHD: 113,
        Resolution.QHD: 151
    })
    CONDENSED_RIGHT = OffsetDef({
        Resolution.FHD: 88,
        Resolution.QHD: 118
    })
    # What is read around the resin's own digits, clear of its icon and its +
    RESIN_PAD_LEFT = OffsetDef({
        Resolution.FHD: 8,
        Resolution.QHD: 10
    })
    RESIN_PAD_RIGHT = OffsetDef({
        Resolution.FHD: 4,
        Resolution.QHD: 6
    })
