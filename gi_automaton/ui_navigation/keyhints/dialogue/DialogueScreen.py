from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from gi_automaton.screen.Offset import Offset
from gi_automaton.ui_navigation.keyhints.dialogue.DialogueKey import DialogueKey
from gi_automaton.ui_navigation.keyhints.dialogue.DialogueNotesKey import DialogueNotesKey
from gi_automaton.ui_navigation.keyhints.dialogue.HiddenDialogueUi import HiddenDialogueUi
from gi_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Top-left dialogue buttons. Caps sit on each button's rim at its bottom-left (45 degrees)
# and only show while Alt is held.
# While auto-play runs the label reads "Playing" instead of "Auto" and pushes the other three
# buttons right, so each label gets its own layout.
class DialogueScreen(ButtonKeys):

    PIXEL_VARIATION = 10
    REVEAL_KEY = "Alt"
    DISC_COLOR = "0xECE5D8"

    # Measured from a "Playing" screenshot at 1440p; 1080p is the same layout scaled
    PLAYING_SHIFT = {"fhd": 35, "qhd": 46}
    # Log and Audio grey out on some dialogue steps, so only Hide UI marks the screen:
    # cream of its disc below and above the icon, plus the dark eye glyph
    MARKER_BUTTON = "HIDE_UI"
    GLYPH_COLOR = "0x3B4354"
    MARKER_POINTS = [
        {"color": DISC_COLOR, "suffix": "_DISC_LOW", "offset": {"fhd": [0, 14], "qhd": [0, 19]}},
        {"color": DISC_COLOR, "suffix": "_DISC_HIGH", "offset": {"fhd": [0, -14], "qhd": [0, -19]}},
        {"color": GLYPH_COLOR, "suffix": "_GLYPH", "offset": {"fhd": [-8, -2], "qhd": [-12, -3]}},
    ]
    # On the rim at 45 degrees, then 5 px (QHD) further down and left
    CAP_OFFSET = {"fhd": [-18, 17], "qhd": [-24, 23]}

    # Button centers in the "Auto" layout; `moves` = shifted by the label width. Read when a layout is built, so the
    # keys follow the settings.
    @staticmethod
    def Buttons() -> list:
        return [
            {"key": DialogueKey.Auto, "name": "AUTO", "fhd": [214, 48], "qhd": [286, 64], "moves": False},
            {"key": DialogueKey.Log, "name": "LOG", "fhd": [359, 48], "qhd": [479, 64], "moves": True},
            {"key": DialogueKey.HideUi, "name": "HIDE_UI", "fhd": [433, 48], "qhd": [578, 64], "moves": True},
            {"key": DialogueKey.Audio, "name": "AUDIO", "fhd": [508, 48], "qhd": [677, 64], "moves": True},
        ]

    def __init__(self, layoutName, shift) -> None:
        buttons = {}
        caps = {}
        markerPixels = []
        for button in DialogueScreen.Buttons():
            shiftNow = shift if button["moves"] else {"fhd": 0, "qhd": 0}
            name = f"DialogueScreen.{layoutName}.{button['name']}"
            buttons[button["key"]] = DialogueScreen._At("", name, button, shiftNow, {"fhd": [0, 0], "qhd": [0, 0]})
            caps[button["key"]] = DialogueScreen._At("", name + "_CAP", button, shiftNow, DialogueScreen.CAP_OFFSET)
            if button["name"] == DialogueScreen.MARKER_BUTTON:
                for point in DialogueScreen.MARKER_POINTS:
                    markerPixels.append(DialogueScreen._At(point["color"], name + point["suffix"], button, shiftNow,
                                                           point["offset"]))
        marker = PixelMarker(markerPixels, DialogueScreen.PIXEL_VARIATION)
        super().__init__("DialogueScreen." + layoutName, marker, buttons, KeyCaps.DIALOGUE, caps,
                         DialogueScreen.REVEAL_KEY)

    def Keys(self):
        keys = super().Keys()
        hideUi = keys[DialogueKey.HideUi]
        keys[DialogueKey.HideUi] = lambda: self._HideUi(hideUi)
        return keys

    @staticmethod
    def _HideUi(hideUi):
        hideUi()
        HiddenDialogueUi.Remember()

    @staticmethod
    def _At(color, name, button, shift, nudge):
        return PixelDef(color, Position.L, AspectRatio.U, name, {
            Resolution.FHD: [button["fhd"][0] + shift["fhd"] + nudge["fhd"][0], button["fhd"][1] + nudge["fhd"][1],
                             Offset.NONE],
            Resolution.QHD: [button["qhd"][0] + shift["qhd"] + nudge["qhd"][0], button["qhd"][1] + nudge["qhd"][1],
                             Offset.NONE],
        })

    @staticmethod
    def All() -> list:
        layouts = [DialogueScreen("Auto", {"fhd": 0, "qhd": 0}), DialogueScreen("Playing", DialogueScreen.PLAYING_SHIFT)]
        return [layouts[0], layouts[1], HiddenDialogueUi(layouts), DialogueNotesKey(layouts)]
