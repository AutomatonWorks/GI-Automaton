from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.dialogue.DialogueKey import DialogueKey
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# N on the lone notes button some dialogues show top right, Alt-revealed like the other dialogue keys.
# Placed from chat screenshots by eye; same size as the top-left buttons.
class DialogueNotesKey(ButtonKeys):

    PIXEL_VARIATION = 10
    REVEAL_KEY = "Alt"

    BUTTON = PixelDef("", Position.R, AspectRatio.U, "DialogueNotesKey.BUTTON", {
        Resolution.FHD: [2344, 48, Offset.NONE],
        Resolution.QHD: [3153, 64, Offset.NONE],
    })
    # Cream of the disc below the icon
    DISC = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "DialogueNotesKey.DISC", {
        Resolution.FHD: [2344, 63, Offset.NONE],
        Resolution.QHD: [3153, 84, Offset.NONE],
    })
    # Same spot on the rim as DialogueScreen.CAP_OFFSET
    CAP = PixelDef("", Position.R, AspectRatio.U, "DialogueNotesKey.CAP", {
        Resolution.FHD: [2326, 65, Offset.NONE],
        Resolution.QHD: [3129, 87, Offset.NONE],
    })

    def __init__(self, dialogueLayouts) -> None:
        self.layouts = dialogueLayouts
        marker = PixelMarker([DialogueNotesKey.DISC], DialogueNotesKey.PIXEL_VARIATION)
        super().__init__("DialogueNotesKey", marker, {DialogueKey.Notes: DialogueNotesKey.BUTTON}, KeyCaps.DIALOGUE,
                         {DialogueKey.Notes: DialogueNotesKey.CAP}, DialogueNotesKey.REVEAL_KEY)

    # The disc alone is too little to tell a dialogue apart from any cream corner
    def IsOnScreen(self):
        if not super().IsOnScreen():
            return False
        for layout in self.layouts:
            if layout.IsOnScreen():
                return True
        return False
