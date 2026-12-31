from automaton_commons.i18n.Locale import LocaleText
from automaton_commons.utils.reporting.ReportCore import ReportCore


class Report(ReportCore):
    BATTLEPASS = LocaleText("report.battlepass")
    MAIL = LocaleText("step.mail")
    KATH = LocaleText("step.katherine")
    RESIN = LocaleText("report.resin")
    FORGE = LocaleText("step.forge")
    MILIASTRA = LocaleText("report.miliastra")
    MILIASTRA_DAILIES = LocaleText("report.miliastra_dailies")
    MILIASTRA_EXTRA = LocaleText("report.miliastra_extra")
    MILIASTRA_EXP = LocaleText("report.miliastra_exp")
    MACRO = LocaleText("report.macro")
    COMBAT = LocaleText("report.combat")

    ALREADY_CLAIMED = LocaleText("report.already_claimed")
    NOTHING_TO_CLAIM = LocaleText("report.nothing_to_claim")
    NOT_BUILT = LocaleText("report.not_built")
    NO_RESIN = LocaleText("report.no_resin")
    RESIN_UNREAD = LocaleText("report.resin_unread")

    DAILIES_ONLY = LocaleText("gui.keybinds.do_dailies")
    DAILIES_MILIASTRA = LocaleText("gui.keybinds.do_dailies_miliastra")
    DAILIES_ENERGY = LocaleText("gui.keybinds.do_dailies_energy")
    DAILIES_ENERGY_PRESET = LocaleText("gui.keybinds.do_dailies_energy_preset")
    EVERYTHING = LocaleText("macro.label.do_everything")
    MILIASTRA_COMBO = LocaleText("report.miliastra_combo")
    ENTER_GAME = LocaleText("report.enter_game")

    # Header of the report window: the picked stage with its artwork
    @staticmethod
    def CombatHeader() -> dict:
        from automaton_commons.gui.ConfigPayloadCore import StageIcon
        from gi_automaton.types.StageDatabase import StageDatabase
        from gi_automaton.types.StageTypeDatabase import StageTypeDatabase
        from gi_automaton.types.State import State

        pick = (State.GetInstance().GetStageTypeID(), State.GetInstance().GetStageID())
        stageDB = StageDatabase.GetInstance()
        return {"image": StageIcon(stageDB.GetImageByIDs(*pick)), "heading": stageDB.GetNameByID(*pick),
                "subheading": StageTypeDatabase.GetInstance().GetNameByID(pick[0]), "rows": []}


GlobalReport = Report()
