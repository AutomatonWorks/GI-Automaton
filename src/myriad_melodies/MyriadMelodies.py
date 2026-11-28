import os

from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.AccountSettings import AccountSettings
from automaton_commons.utils.AppBootstrap import AppBootstrap
from automaton_commons.utils.FileHelper import FileHelper
from automaton_commons.utils.IniValidator import IniValidator
from automaton_commons.utils.Logger import Logger, LogLevel
from automaton_commons.utils.SettingsCache import SettingsCache
from gi_automaton.Constants import Ini
from gi_automaton.myriad_melodies.App import Session
from gi_automaton.myriad_melodies.Options import Options
from yorha import Hotkey, RequestStop, Sleep, TickCount, WinExist
from yorha.KeyCodes import EXTENDED_SCAN_FLAG, GetKeyCode, ScanCode

# Runs the bot (myriad_melodies/Bot.py) on its own threads; this side only gates it on the pause icon and stops it.


class MyriadMelodies:

    # Tuning
    HIT_OFFSET_MS = 0
    TAP_MS = 15
    HOLD_TIMEOUT_MS = 30000
    SONG_WAIT_TIMEOUT_MS = 120000
    # Only for calibrating a new resolution: saves myriad_calibration.png next to the log.
    CALIBRATION_PNG = False
    # Debugging only: each closing gate saves the last 5 s the bot saw to myriad_dumps next to the log.
    FRAME_DUMP = False
    POLL_MS = 50
    GATE_CLOSE_DEBOUNCE_MS = 300
    DEFAULT_KEYS = ["a", "s", "d", "j", "k", "l"]
    # No "~": the press must not reach the game, where F8 may toggle the XXMI mods
    STOP_KEY = "F8"
    STOP_GRACE_MS = 3000

    PAUSE_ICON = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "MyriadMelodies.PAUSE_ICON", {
        Resolution.FHD: [2424, 51, -72],
        Resolution.QHD: [3258, 68, -96],
    })

    _session: Session | None = None
    _armed = False
    _gateOpen = -1
    _taps = 0
    _holds = 0

    @classmethod
    def Run(cls):
        if cls._session is not None:
            Logger.Log("Myriad Melodies: already running, ignoring the second start.", LogLevel.WARN)
            return
        StatusOverlay.Step(Locale.Get("myriad.step_starting"))
        keys = cls._ReadKeys()
        if keys is None:
            return
        gameHwnd = WinExist(f"ahk_pid {FileHelper.GetGamePID()}")
        if not gameHwnd:
            Logger.Log("Myriad Melodies: the game window was not found.", LogLevel.ERROR)
            return
        cls._Arm()
        try:
            if cls._Launch(keys, gameHwnd):
                cls._Watch()
        finally:
            cls._StopBot()

    @classmethod
    def RequestStop(cls):
        RequestStop()

    @classmethod
    def _Arm(cls):
        if cls._armed:
            return
        cls._armed = True
        StatusOverlay.AddField("myriad_notes", lambda: MyriadMelodies._NotesText())

    # The lane keys as scan codes, None when one is not a valid key or repeats another
    @classmethod
    def _ReadKeys(cls):
        confFile = FileHelper.GetConfFileLocation()
        codes = []
        for index, default in enumerate(cls.DEFAULT_KEYS, start=1):
            name = f"myriad_key_{index}"
            key = IniValidator.ValidateKey(SettingsCache.Read(confFile, Ini.Config.Section.GAME_KEYS, name, default))
            code = cls._ScanCode(key)
            if not code:
                Logger.Log(f"Myriad Melodies: {name} is not a valid key.", LogLevel.ERROR)
                return None
            if code in codes:
                Logger.Log(f"Myriad Melodies: {name} repeats another lane key.", LogLevel.ERROR)
                return None
            codes.append(code)
        return tuple(codes)

    # AHK's GetKeySC: 0x1xx for an extended key, 0 for a key with no scan code (mouse buttons, invalid names)
    @staticmethod
    def _ScanCode(key):
        keyCode = GetKeyCode(key) if isinstance(key, str) else None
        if keyCode is None:
            return 0
        code = ScanCode(keyCode)
        if code and keyCode.isExtended:
            code |= EXTENDED_SCAN_FLAG
        return code

    # MyriadMisses (notes missed on purpose per song) and MyriadMissesExtra (up to that many more) of the active account.
    @staticmethod
    def _ReadMisses(key):
        raw = AccountSettings.Read(key, 0)
        try:
            value = int(str(raw).strip())
        except ValueError:
            value = -1
        if value < 0:
            Logger.Log(f"Myriad Melodies: {key} must be 0 or more, got '{raw}'; using 0.", LogLevel.WARN)
            return 0
        return value

    @classmethod
    def _Launch(cls, keys, gameHwnd):
        logDir = os.path.dirname(FileHelper.GetLogFileLocation())
        options = Options(
            gameHwnd=gameHwnd,
            keys=keys,
            hitOffsetMs=cls.HIT_OFFSET_MS,
            tapMs=cls.TAP_MS,
            holdTimeoutMs=cls.HOLD_TIMEOUT_MS,
            calibratePng=os.path.join(logDir, "myriad_calibration.png") if cls.CALIBRATION_PNG else None,
            frameDumpDir=os.path.join(logDir, "myriad_dumps") if cls.FRAME_DUMP else None,
            misses=cls._ReadMisses("MyriadMisses"),
            missesExtra=cls._ReadMisses("MyriadMissesExtra"),
        )
        cls._gateOpen = -1
        cls._taps = 0
        cls._holds = 0
        session = Session(options)
        if not session.Start():
            code, reason = session.Result()
            Logger.Log(f"Myriad Melodies: the bot exited before it was ready: code {int(code)} ({reason}).",
                       LogLevel.ERROR)
            return False
        cls._session = session
        Hotkey(cls.STOP_KEY, lambda *_: RequestStop(), "On")
        AppBootstrap.LockHotkeysTo([cls.STOP_KEY])
        return True

    @classmethod
    def _Watch(cls):
        closedSince = TickCount()
        lastSeen = TickCount() - cls.GATE_CLOSE_DEBOUNCE_MS
        while cls._KeepWatching():
            cls._ReadStats()
            if cls.PAUSE_ICON.Wait(1, 0, False):
                lastSeen = TickCount()
            isOpen = 1 if ((TickCount() - lastSeen) < cls.GATE_CLOSE_DEBOUNCE_MS) else 0
            if isOpen != cls._gateOpen:
                cls._gateOpen = isOpen
                cls._session.SetGate(isOpen == 1)
            if isOpen:
                closedSince = TickCount()
                StatusOverlay.Step(Locale.Get("myriad.step_playing").format(key=cls.STOP_KEY))
            else:
                StatusOverlay.Step(Locale.Get("myriad.step_waiting").format(key=cls.STOP_KEY))
                if (TickCount() - closedSince) > cls.SONG_WAIT_TIMEOUT_MS:
                    Logger.Log(f"Myriad Melodies: no song for {cls.SONG_WAIT_TIMEOUT_MS} ms, stopping.", LogLevel.INFO)
                    return
            Sleep(cls.POLL_MS)

    # True while the bot runs; logs why it ended otherwise.
    @classmethod
    def _KeepWatching(cls):
        session = cls._session
        if session.IsRunning():
            return True
        code, reason = session.Result()
        Logger.Log(f"Myriad Melodies: the bot stopped ({reason}, code {int(code)}).", LogLevel.INFO)
        return False

    # A stop or a reload raises out of the watch's Sleep: the bot ends here and lets go of every lane key.
    @classmethod
    def _StopBot(cls):
        session = cls._session
        if session is None:
            return
        StatusOverlay.Step(Locale.Get("myriad.step_stopping"))
        session.Stop()
        if not session.Join(cls.STOP_GRACE_MS / 1000):
            Logger.Log("Myriad Melodies: the bot did not stop in time.", LogLevel.WARN)
        cls._ReadStats()
        cls._session = None
        AppBootstrap.UnlockHotkeys()
        Hotkey(cls.STOP_KEY, lambda *_: RequestStop(), "Off")

    @classmethod
    def _ReadStats(cls):
        cls._taps, cls._holds = cls._session.Counts()

    @classmethod
    def _NotesText(cls):
        return Locale.Get("myriad.field_notes").format(count=cls._taps + cls._holds) if (cls._session is not None) else ""
