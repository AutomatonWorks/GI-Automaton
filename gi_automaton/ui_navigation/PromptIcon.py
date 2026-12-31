from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.Bag import Bag
from yorha.vision.PixelGroup import AllOf


def _White(name: str, fhd: tuple[int, int], qhd: tuple[int, int]) -> PixelDef:
    return PixelDef("0xFFFFFF", Position.C, AspectRatio.U, f"PromptIcon.{name}", {
        Resolution.FHD: [*fhd, Offset.NONE],
        Resolution.QHD: [*qhd, Offset.NONE],
    })


class PromptIcon:
    """What a single interact prompt offers, told by the icon in front of its text."""

    # Four arms of the star; a carriage door's gear has its hole there
    COMMUNICATOR = AllOf(
        Bag.DIALOGUE_BOX,
        _White("STAR_TOP", (1610, 534), (2160, 711)),
        _White("STAR_LEFT", (1604, 539), (2152, 719)),
        _White("STAR_RIGHT", (1616, 539), (2168, 719)),
        _White("STAR_BOTTOM", (1610, 545), (2160, 727)),
    )
    # The two dots on the outer ring and the lower edge of the inner one
    CRAFT = AllOf(
        Bag.DIALOGUE_BOX,
        _White("DOT_LEFT", (1594, 535), (2138, 713)),
        _White("DOT_RIGHT", (1622, 526), (2176, 701)),
        _White("INNER_RING", (1611, 541), (2161, 721)),
    )
