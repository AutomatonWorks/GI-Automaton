from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.lifecycle.AppBootstrap import AppBootstrap
from automaton_commons.utils.storage.FileHelper import FileHelper
from automaton_commons.worker.GameWindow import WindowUnavailable
from gi_automaton.fishing.aim.AimOverlay import AimOverlay
from yorha import WinExist

# Dev overlay of the fishing aim (FishingOverlayHK): AimOverlay draws the fish, their lead points and the landing
# ring over the game. Toggled by its hotkey; it also closes when a fishing run ends or the game closes.


class FishingOverlay:

    _overlay: AimOverlay | None = None

    @classmethod
    def Toggle(cls):
        if (cls._overlay is not None) and cls._overlay.IsRunning():
            cls.Stop()
            return
        cls._Start()

    @classmethod
    def Stop(cls):
        overlay = cls._overlay
        if (overlay is not None) and overlay.IsRunning():
            AppBootstrap.RunOnQt(overlay.Stop)
            Logger.Log("Fishing overlay: closed.", LogLevel.INFO)
        cls._overlay = None

    @classmethod
    def _Start(cls):
        gameHwnd = WinExist(f"ahk_pid {FileHelper.GetGamePID()}")
        if not gameHwnd:
            Logger.Log("Fishing overlay: the game window is not open.", LogLevel.WARN)
            return
        AppBootstrap.RunOnQt(lambda: cls._Open(gameHwnd))

    # On the Qt thread, where the window lives
    @classmethod
    def _Open(cls, gameHwnd):
        try:
            overlay = AimOverlay(gameHwnd)
        except WindowUnavailable as error:
            Logger.Log(f"Fishing overlay: could not be opened: {error}", LogLevel.WARN)
            return
        overlay.Open()
        cls._overlay = overlay
        Logger.Log("Fishing overlay: started.", LogLevel.INFO)
