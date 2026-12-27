import re
import winreg

from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.login.AccountCheckCore import AccountCheckCore
from automaton_commons.utils.login.LastLogin import SavedLogin
from gi_automaton.login.LoginManager import LoginManager
from gi_automaton.suites.LauncherSuites import LauncherSuites
from gi_automaton.types.LaunchOption import LaunchOption


class AccountCheck(AccountCheckCore):
    LAUNCHER = LauncherSuites
    LOGIN = LoginManager
    MODES = (LaunchOption.LAUNCH_LOGIN, LaunchOption.DAILIES, LaunchOption.DAILIES_MILIASTRA)
    UID = re.compile(r"(?:^|\D)(\d{9,10})$")
    # The text is pure white. On a pale background a threshold of 200 to 246 reads the same wrong digit at two scales;
    # these four never agreed on a wrong UID in 315 captures.
    TRANSFORMS = (
        {"scale": 2, "monochrome": 250, "lang": "en-us"},
        {"scale": 3, "monochrome": 250, "lang": "en-us"},
        {"scale": 2, "lang": "en-us"},
        {"scale": 3, "lang": "en-us"},
    )

    # "UID: 123456789" in the bottom right corner, under the skill keys
    UID_AREA = PixelDef("", Position.R, AspectRatio.U, "AccountCheck.UID_AREA", {
        Resolution.FHD: [2203, 1053, 2418, 1078, -90],
        Resolution.WUXGA: [2203, 1173, 2418, 1198, -90],
        Resolution.QHD: [2964, 1404, 3250, 1437, -120],
        Resolution.WQXGA: [2964, 1564, 3250, 1597, -120],
    })

    PREFS_KEY = r"Software\miHoYo\Genshin Impact"
    LAST_UID = "__LastUid___h"

    # Not the game's UidInfo.txt: it keeps the first login of a session and misses later account switches.
    @classmethod
    def GameLogin(cls) -> SavedLogin | None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cls.PREFS_KEY) as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    name, value, _kind = winreg.EnumValue(key, index)
                    if name.startswith(cls.LAST_UID):
                        uid = value.rstrip(b"\0").decode("ascii", "replace")
                        return SavedLogin(uid) if re.fullmatch(r"\d{9,10}", uid) else None
        except FileNotFoundError:
            pass
        return None
