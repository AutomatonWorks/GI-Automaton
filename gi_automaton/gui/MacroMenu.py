from automaton_commons.gui.menus.MacroMenuCore import MacroMenuCore
from automaton_commons.gui.menus.StageSelectCore import PresetSkipReady
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenNav import IsInScreen


def _BattlePass():
    from gi_automaton.dailies.BattlePass import BattlePass
    from gi_automaton.miliastra.MiliastraRewards import MiliastraRewards
    from gi_automaton.ui_navigation.Game import Game
    if IsInScreen(Game.UI.IN_GAME, 25):
        return BattlePass.ClaimBattlePass()
    return MiliastraRewards.ClaimBattlePass()


def _Mail():
    from gi_automaton.dailies.Mail import Mail
    return Mail.ClaimAllMail()


def _Commissions():
    from gi_automaton.dailies.Dailies import Dailies
    return Dailies.DoDailies()


def _Myriad():
    from gi_automaton.myriad_melodies.MyriadMelodies import MyriadMelodies
    return MyriadMelodies.Run()


def _Fishing():
    from gi_automaton.fishing.Fishing import Fishing
    return Fishing


def _Suites():
    from gi_automaton.suites.MacroSuites import MacroSuites
    return MacroSuites


class MacroMenu(MacroMenuCore):
    PresetRow = True

    # Item fields are described in MacroMenuCore; gui true = the macro opens an interactive GUI,
    # so it can't run unattended from the web remote.
    @classmethod
    def Sections(cls) -> list[dict]:
        return [
            {"title": Locale.Get("macro.section.unique"), "cols": 3, "items": [
                {"id": "battle_pass", "label": Locale.Get("macro.label.battle_pass"), "run": _BattlePass},
                {"id": "mail", "label": Locale.Get("macro.label.mail"), "run": _Mail},
                {"id": "craft_resin", "label": Locale.Get("macro.label.craft_resin"),
                 "run": lambda: _Suites().CraftResin()},
                {"id": "do_kath", "label": Locale.Get("macro.label.do_kath"), "run": lambda: _Suites().ClaimKath()},
                {"id": "queue_forge", "label": Locale.Get("macro.label.do_forge"),
                 "run": lambda: _Suites().CraftOre()},
                {"id": "myriad_melodies", "label": Locale.Get("macro.label.myriad_melodies"), "run": _Myriad,
                 "gui": True},
            ]},
            {"title": Locale.Get("macro.section.fishing"), "cols": 3, "items": [
                {"id": "fishing_basic", "label": Locale.Get("macro.label.fishing_basic"),
                 "run": lambda: _Fishing().RunBasic(), "gui": True},
                {"id": "fishing", "label": Locale.Get("macro.label.fishing_advanced"),
                 "run": lambda: _Fishing().RunAdvanced(), "gui": True},
                {"id": "fishing_auto_aim", "label": Locale.Get("macro.label.fishing_auto_aim"),
                 "run": lambda: _Fishing().RunAutoAim(), "gui": True},
            ]},
            {"title": Locale.Get("macro.section.combo"), "cols": 3, "rows": [3, 2], "items": [
                {"id": "do_commissions", "label": Locale.Get("macro.label.do_commissions"), "run": _Commissions},
                {"id": "miliastra_combo", "label": Locale.Get("macro.label.miliastra_combo"),
                 "run": lambda: _Suites().MiliastraCombo()},
                {"id": "only_miliastra", "label": Locale.Get("macro.label.only_miliastra"),
                 "run": lambda: _Suites().OnlyMiliastraEXP()},
                {"id": "do_dailies_energy", "label": Locale.Get("macro.label.do_dailies_energy"),
                 "run": lambda: _Suites().DoDailiesEnergy(),
                 "menuRun": lambda: (_Suites().DoDailiesEnergyPreset() if PresetSkipReady()
                                     else _Suites().DoDailiesEnergy()),
                 "gui": True, "notWorking": True},
                {"id": "do_everything", "label": Locale.Get("macro.label.do_everything"),
                 "run": lambda: _Suites().DoEverything(),
                 "menuRun": lambda: _Suites().DoEverything(PresetSkipReady()),
                 "gui": True, "notWorking": True},
            ]},
        ]


# Serialize a Sections() table of [label, action] items to the show_macro `sections` list. Kept here
# (rather than in MacroMenuCore, which does the same inline for MacroMenu itself) because NavigationMenu,
# a structurally similar but unrelated GUI, needs it too.
def SectionsJson(sections: list[dict]) -> list[dict]:
    out = []
    for section in sections:
        items = []
        for item in section["items"]:
            label = item[0]
            items.append({"id": label, "label": label, "enabled": label not in section.get("disabled", ())})
        out.append({"title": section["title"], "columns": section["cols"], "items": items,
                    "note": section.get("note", "")})
    return out
