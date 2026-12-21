import os

from automaton_commons.gui.keyhints.KeyCapStyle import KeyCapStyle
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton.Constants import Ini

# Personal-use license: loaded from the user's install, never copied into the repo.
FONT_IN_GAME_PATH = ("GenshinImpact_Data", "StreamingAssets", "MiHoYoSDKRes", "HttpServerResources", "font", "zh-cn.ttf")


GAME_EXE = SettingsCache.Read(FileHelper.GetConfFileLocation(), Ini.Config.Section.GENERAL, "game_exe", "")
GAME_FONT_FILE = os.path.join(os.path.dirname(GAME_EXE), *FONT_IN_GAME_PATH)


class KeyCaps:

    STYLE = KeyCapStyle({
        "shape": "circle",
        "size": 48,
        "gap": 8,
        "fill": 0xFFECE5D8,
        "accent": 0,
        "text": 0xFF3B4255,
        "font": "SDK_SC_Web",
        "fontFile": GAME_FONT_FILE,
        "fontStyle": 0,
        "fontSize": 21,
        "arrowColor": 0xFF606470,
        "arrowSize": 13,
        "pressedFill": 0xFF3B4255,
        "pressedText": 0xFFECE5D8,
        "pressedArrowColor": 0xFFD2CDC5,
    })

    # As tall as the game's own buttons, for a row that sits beside them
    BUTTON_ROW = KeyCapStyle({
        "shape": "circle",
        "size": 60,
        "gap": 8,
        "fill": 0xFFECE5D8,
        "accent": 0,
        "text": 0xFF3B4255,
        "font": "SDK_SC_Web",
        "fontFile": GAME_FONT_FILE,
        "fontStyle": 0,
        "fontSize": 26,
        "arrowColor": 0xFF606470,
        "arrowSize": 16,
        "pressedFill": 0xFF3B4255,
        "pressedText": 0xFFECE5D8,
        "pressedArrowColor": 0xFFD2CDC5,
    })

    CORNER = KeyCapStyle({
        "shape": "rounded",
        "size": 22,
        "cornerRadius": 5,
        "fill": 0xFFF2EFE9,
        "ring": 0xFF2B2B2B,
        "ringWidth": 1.5,
        "accent": 0,
        "text": 0xFF1E1E1E,
        "font": "SDK_SC_Web",
        "fontFile": GAME_FONT_FILE,
        "fontStyle": 0,
        "fontSize": 14,
        "pressedFill": 0xFFB9B4AA,
        "pressedText": 0xFF1E1E1E,
    })

    CORNER_ESC = KeyCapStyle({
        "shape": "rounded",
        "size": 22,
        "cornerRadius": 5,
        "fill": 0xFFF2EFE9,
        "ring": 0xFF2B2B2B,
        "ringWidth": 1.5,
        "accent": 0,
        "text": 0xFF1E1E1E,
        "font": "SDK_SC_Web",
        "fontFile": GAME_FONT_FILE,
        "fontStyle": 0,
        "fontSize": 10,
        "pressedFill": 0xFFB9B4AA,
        "pressedText": 0xFF1E1E1E,
    })

    # The dialogue buttons' cream disc and slate icon; the slate ring parts it from the button it overlaps
    DIALOGUE = KeyCapStyle({
        "shape": "circle",
        "size": 20,
        "fill": 0xFFECE5D8,
        "ring": 0xFF3B4354,
        "ringWidth": 1.2,
        "accent": 0,
        "text": 0xFF3B4354,
        "font": "SDK_SC_Web",
        "fontFile": GAME_FONT_FILE,
        "fontStyle": 0,
        "fontSize": 12,
        # 1 px right and down at 1440p
        "textShiftX": 0.0375,
        "textShiftY": 0.0375,
        "pressedFill": 0xFF3B4354,
        "pressedText": 0xFFECE5D8,
    })

    @classmethod
    def WasdHint(cls, at) -> dict:
        return {
            "rows": [
                [QoLKey.Cap(QoLKey.Up, "up")],
                [QoLKey.Cap(QoLKey.Left, "left"), QoLKey.Cap(QoLKey.Down, "down"), QoLKey.Cap(QoLKey.Right, "right")],
            ],
            "at": at,
            "style": cls.STYLE,
        }

    # W A S D side by side, for screens with no room for the inverted T
    @classmethod
    def WasdRowHint(cls, at) -> dict:
        return {
            "rows": [
                [QoLKey.Cap(QoLKey.Up, "up"), QoLKey.Cap(QoLKey.Left, "left"),
                 QoLKey.Cap(QoLKey.Down, "down"), QoLKey.Cap(QoLKey.Right, "right")],
            ],
            "at": at,
            "style": cls.BUTTON_ROW,
        }
