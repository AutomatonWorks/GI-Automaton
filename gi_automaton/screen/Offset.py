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
