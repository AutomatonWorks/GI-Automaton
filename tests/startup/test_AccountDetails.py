from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.storage import FileHelper as FileHelperModule
from automaton_commons.utils.storage.FileHelper import FileHelper
from gi_automaton import Constants
from gi_automaton.gui.AccountDetails import AccountDetails
from gi_automaton.i18n.Lang_en import Lang_en


def test_TheSelectorShowsEachAccountsNations(tmp_path, monkeypatch):
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write("[Account0]\nKathNation=3\nCraftingBenchNation=1\n[Account1]\nmail=a\n"
                   "[Account2]\nKathNation=99\n")
    SettingsCache.Invalidate()
    assert AccountDetails(0)["lines"] == [["Katheryne", "Inazuma"], ["Crafting bench", "Mondstadt"]]
    defaults = [["Katheryne", "Mondstadt"], ["Crafting bench", "Disabled"]]
    assert AccountDetails(1)["lines"] == defaults
    assert AccountDetails(2)["lines"] == defaults
    SettingsCache.Invalidate()
