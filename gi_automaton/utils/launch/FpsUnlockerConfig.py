"""FpsUnlockerConfig: puts the conf's launch display settings into unlockfps_nc's fps_config.json.
The unlocker starts Genshin with its own command line built from that file and takes no args itself,
so this is the only way the launch resolution, borderless and display reach a launch through it.
Only the keys a setting is set for change; everything else in the file stays the user's.
The unlocker reads the file when it starts, so call this right before running it.
"""

from __future__ import annotations

import codecs
import json
import ntpath
import os

from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.LaunchDisplay import LaunchDisplay

CONFIG_NAME = "fps_config.json"
JSON_INDENT = 2


def Apply(unlockerPath: str) -> None:
    path = ntpath.join(ntpath.dirname(unlockerPath), CONFIG_NAME)
    if not os.path.exists(path):
        Logger.Log("FPS Unlocker config not found, launch display options not applied: " + path, LogLevel.WARN)
        return
    with open(path, "rb") as file:
        raw = file.read()
    hasBom = raw.startswith(codecs.BOM_UTF8)
    try:
        config = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError) as e:
        Logger.Log(f"FPS Unlocker config unreadable, launch display options not applied: {e}", LogLevel.WARN)
        return
    resolution = LaunchDisplay.Resolution() or _FittingCustomRes(config)
    patched = Patched(config, resolution, LaunchDisplay.Borderless(), LaunchDisplay.TargetMonitor())
    if patched == config:
        return
    with open(path, "w", encoding="utf-8-sig" if hasBom else "utf-8", newline="") as file:
        json.dump(patched, file, indent=JSON_INDENT, ensure_ascii=False)
    Logger.Log("Wrote the launch display options into the FPS Unlocker config", LogLevel.DEBUG)


# The unlocker keeps the last resolution written here, and the monitor may be smaller by now.
def _FittingCustomRes(config: dict) -> tuple[int, int] | None:
    if not config.get("UseCustomRes"):
        return None
    return LaunchDisplay.Fitting((config["CustomResX"], config["CustomResY"]))


# The config with the launch settings that are set written over it; a setting left empty keeps the file's value.
def Patched(config: dict, resolution: tuple[int, int] | None, borderless: bool, monitor: int) -> dict:
    patched = dict(config)
    if resolution is not None:
        patched["UseCustomRes"] = True
        patched["CustomResX"], patched["CustomResY"] = resolution
    if borderless:
        patched["PopupWindow"] = True
        patched["Fullscreen"] = False
    if monitor:
        patched["MonitorNum"] = monitor
    return patched
