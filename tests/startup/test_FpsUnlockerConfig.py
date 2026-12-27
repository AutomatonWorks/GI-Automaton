import codecs
import json

from automaton_commons.utils.launch.LaunchDisplay import LaunchDisplay
from gi_automaton.utils.launch import FpsUnlockerConfig

USER_CONFIG = {
    "GamePath": "D:\\Games\\GenshinImpact.exe",
    "PopupWindow": False,
    "Fullscreen": True,
    "UseCustomRes": False,
    "CustomResX": 1920,
    "CustomResY": 1080,
    "MonitorNum": 1,
    "FPSTarget": 226,
}


def test_SetSettingsOverwriteTheirKeys():
    patched = FpsUnlockerConfig.Patched(USER_CONFIG, (3440, 1440), True, 2)
    assert patched == {**USER_CONFIG, "UseCustomRes": True, "CustomResX": 3440, "CustomResY": 1440,
                       "PopupWindow": True, "Fullscreen": False, "MonitorNum": 2}


def test_UnsetSettingsKeepTheUsersValues():
    assert FpsUnlockerConfig.Patched(USER_CONFIG, None, False, 0) == USER_CONFIG


def test_ApplyKeepsTheBomAndOtherKeys(tmp_path, monkeypatch):
    config = tmp_path / FpsUnlockerConfig.CONFIG_NAME
    config.write_bytes(codecs.BOM_UTF8 + json.dumps(USER_CONFIG).encode("utf-8"))
    monkeypatch.setattr(LaunchDisplay, "Resolution", classmethod(lambda cls: (3440, 1440)))
    monkeypatch.setattr(LaunchDisplay, "Borderless", classmethod(lambda cls: True))
    monkeypatch.setattr(LaunchDisplay, "TargetMonitor", classmethod(lambda cls: 0))

    FpsUnlockerConfig.Apply(str(tmp_path / "unlockfps_nc.exe"))

    raw = config.read_bytes()
    assert raw.startswith(codecs.BOM_UTF8)
    written = json.loads(raw.decode("utf-8-sig"))
    assert written["CustomResX"] == 3440
    assert written["PopupWindow"] is True
    assert written["MonitorNum"] == 1
    assert written["FPSTarget"] == 226


def test_AnOldCustomResIsMadeToFitTheMonitor(tmp_path, monkeypatch):
    config = tmp_path / FpsUnlockerConfig.CONFIG_NAME
    config.write_text(json.dumps({**USER_CONFIG, "UseCustomRes": True, "CustomResX": 3440, "CustomResY": 1440}), encoding="utf-8")
    monkeypatch.setattr(LaunchDisplay, "Resolution", classmethod(lambda cls: None))
    monkeypatch.setattr(LaunchDisplay, "Fitting", classmethod(lambda cls, size: (min(size[0], 1920), min(size[1], 1080))))
    monkeypatch.setattr(LaunchDisplay, "Borderless", classmethod(lambda cls: False))
    monkeypatch.setattr(LaunchDisplay, "TargetMonitor", classmethod(lambda cls: 0))

    FpsUnlockerConfig.Apply(str(tmp_path / "unlockfps_nc.exe"))

    assert json.loads(config.read_text(encoding="utf-8")) == {**USER_CONFIG, "UseCustomRes": True}
