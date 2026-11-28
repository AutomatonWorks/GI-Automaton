from automaton_commons.utils.ReportCore import ReportCore


class Report(ReportCore):
    MAIL = ReportCore.listPrefix + "Mail"
    KATH = ReportCore.listPrefix + "Katherine"
    RESIN = ReportCore.listPrefix + "Resin"
    FORGE = ReportCore.listPrefix + "Forge"
    MILIASTRA_DAILIES = ReportCore.listPrefix + "Miliastra Dailies"
    MILIASTRA_EXTRA = ReportCore.listPrefix + "Miliastra Extra stage"
    MILIASTRA_EXP = ReportCore.listPrefix + "Miliastra EXP"
    MILIASTRA_SKIPPED = ReportCore.listPrefix + "Miliastra skipped, "

    FULL_AUTO = "\n" + ReportCore.comboMacroPrefix + "Full Auto"
    MILIASTRA_COMBO = "\n" + ReportCore.comboMacroPrefix + "Miliastra Combo"


GlobalReport = Report()
