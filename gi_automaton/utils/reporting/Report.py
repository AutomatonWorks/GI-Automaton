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

    ALREADY_CLAIMED = LocaleText("report.already_claimed")
    NOTHING_TO_CLAIM = LocaleText("report.nothing_to_claim")

    DAILIES_ONLY = LocaleText("gui.keybinds.do_dailies")
    DAILIES_MILIASTRA = LocaleText("gui.keybinds.do_dailies_miliastra")
    MILIASTRA_COMBO = LocaleText("report.miliastra_combo")
    ENTER_GAME = LocaleText("report.enter_game")


GlobalReport = Report()
