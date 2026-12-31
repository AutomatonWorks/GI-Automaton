# ==============================================
# App constants
# ==============================================

class App:
    name = "Genshin-Automaton"
    gameExecutable = "GenshinImpact.exe"
    minCommons = "2.84.0"
    # GitHub repo whose releases carry the exe (updates.AppUpdater)
    releaseRepo = "AutomatonWorks/GI-Automaton"
    ZOOM_AMOUNT = 70
    ZOOM_MAX_AMOUNT = 200
    # Genshin has no exclamation-mark detection
    exclamationColor = ""
    calendarUrl = "https://raw.githubusercontent.com/AutomatonWorks/API/main/gi-calendar.json"


class Ini:
    class Accounts:
        NAME = "Accounts"

        class Section:
            ACCOUNT = "Account"

    class Config:
        NAME = App.name

        class Section:
            GENERAL = "General"
            EVENT_REMINDERS = "EventReminders"
            GAME_KEYS = "GameKeySettings"
            HOTKEYS = "HotkeySettings"
            DEV = "Dev"

    class Events:
        NAME = "Events"

    class Save:
        NAME = App.name

        class Section:
            STATE = "State"


class Vector:
    X = 1
    Y = 2  # AHK wrote `y`; AHK names are case-insensitive and callers use Vector.Y


class Nation:
    MONDSTADT = 1
    LIYUE = 2
    INAZUMA = 3
    SUMERU = 4
    FONTAINE = 5
    NATLAN = 6
    NOD_KRAI = 7
    SNEZHNAYA = 8
    # ----
    ENKA = 9
    CHASM = 10
    REMURIA = 11
    VOLCANO = 12
    TEMPLE_SPACE = 13
    MOON = 14
    # ----
    TEAPOT = 15
    MW_LOBBY = 16
    # The train in Snezhnaya
    TRAIN = 17


# Left list of the Handbook's Domains tab, top to bottom
class Condensed:
    # The most Condensed Resin an account can hold
    MAX_OWNED = 5


class DomainOptions:
    TRAINING_GUIDE = 1
    ARTIFACTS = 2
    WEAPON_MATERIALS = 3
    TALENT_MATERIALS = 4
    TROUNCE_DOMAIN = 5
    SPIRAL_ABYSS = 6
    IMAGINARIUM_THEATER = 7
    ENVISAGED_ECHOES = 8
