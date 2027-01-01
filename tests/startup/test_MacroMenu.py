"""The macro menu's account row: the account dropdown, the Account switcher button and the preset stage."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QPushButton

from automaton_commons import LibCommon
from automaton_commons.gui import ConfigPayloadCore
from automaton_commons.gui.menus import MacroMenuCore
from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.types import StageDatabaseCore
from automaton_commons.utils.config import IniValidator as IniValidatorModule
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.diagnostics.DevMode import DevMode
from automaton_commons.utils.screen import ImageLoader as ImageLoaderModule
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from automaton_gui.App import GuiHost
from automaton_gui.ipc import Message
from gi_automaton import Constants
from gi_automaton.gui.ConfigPayload import ConfigBlock
from gi_automaton.gui.MacroMenu import MacroMenu
from gi_automaton.i18n.Lang_en import Lang_en
from gi_automaton.types.LaunchOption import LaunchOption
from gi_automaton.types.StageDatabase import StageDatabase
from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
from gi_automaton.utils.calendar.ResetRules import ResetRules
from gi_automaton.utils.locks.Lock import Lock

IMAGES = Path(Constants.__file__).parent / ".img"


@pytest.fixture
def savedAccounts(tmp_path, monkeypatch):
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "App", Constants.App)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))
    monkeypatch.setattr(ConfigPayloadCore, "LaunchOption", LaunchOption)
    monkeypatch.setattr(ConfigPayloadCore, "Lock", Lock)
    monkeypatch.setattr(LibCommon, "ResetRules", ResetRules)
    monkeypatch.setattr(IniValidatorModule, "ResetRules", ResetRules)
    monkeypatch.setattr(ImageLoaderModule, "IMAGE_DIR", str(IMAGES))
    monkeypatch.setattr(ConfigPayloadCore, "StageDatabase", StageDatabase)
    monkeypatch.setattr(ConfigPayloadCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(StageDatabaseCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(MacroMenuCore, "configBlock", ConfigBlock)
    with open(FileHelper.GetConfFileLocation(), "w", encoding="utf-8") as file:
        file.write("[General]\nactiveAccount=1\n")
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write("[Account0]\nAccountName=Main\nmail=main@example.com\n[Account1]\nAccountName=Second\nmail=second@example.com\n")
    SettingsCache.Invalidate()
    yield
    SettingsCache.Invalidate()


def test_TheMenuShowsTheAccountsAndTheirSwitcher(qapp, savedAccounts, monkeypatch):
    monkeypatch.setattr(DevMode, "IsEnabled", staticmethod(lambda: True))
    sent = []
    host = GuiHost(qapp, sent.append)
    host.Handle(Message("show_macro", MacroMenu._Payload()), lambda *_: None)
    menu = host._ShownMacroMenu()

    combo = menu._accountCombo
    assert [combo.itemText(index) for index in range(combo.count())] == ["Main", "Second"]
    assert combo.currentText() == "Second"
    assert menu._presetButton.text() == "not set"
    assert [button.text() for button in menu._buttons if button.notWorking] == ["Do dailies and resin", "Do everything"]

    switcher = next(button for button in menu.findChildren(QPushButton) if button.text() == "Account switcher")
    switcher.click()
    assert [message.type for message in sent] == ["macro_accounts"]
