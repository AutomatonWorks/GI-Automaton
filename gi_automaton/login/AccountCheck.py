import os
import re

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

    UID_FILE = r"~\AppData\LocalLow\miHoYo\Genshin Impact\UidInfo.txt"

    # The game writes the file at every login.
    @classmethod
    def GameLogin(cls) -> SavedLogin | None:
        path = os.path.expanduser(cls.UID_FILE)
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                uid = file.read().strip()
            return SavedLogin(uid, os.path.getmtime(path)) if re.fullmatch(r"\d{9,10}", uid) else None
        except FileNotFoundError:
            return None
