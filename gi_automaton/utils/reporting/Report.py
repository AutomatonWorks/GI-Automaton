from automaton_commons.utils.reporting.ReportCore import ReportCore


class Report(ReportCore):
    MAIL = ReportCore.listPrefix + "Mail"
    KATH = ReportCore.listPrefix + "Katherine"
    RESIN = ReportCore.listPrefix + "Resin"
    FORGE = ReportCore.listPrefix + "Forge"
    MILIASTRA_DAILIES = ReportCore.listPrefix + "Miliastra Dailies"
    MILIASTRA_EXTRA = ReportCore.listPrefix + "Miliastra Extra stage"
    MILIASTRA_EXP = ReportCore.listPrefix + "Miliastra EXP"
    MILIASTRA_SKIPPED = ReportCore.listPrefix + "Miliastra skipped, "

    DAILIES_MILIASTRA = "\n" + ReportCore.comboMacroPrefix + "Do dailies and Miliastra"
    MILIASTRA_COMBO = "\n" + ReportCore.comboMacroPrefix + "Miliastra Combo"

    # `name` is one of the lines above; a failed item is drawn in red, plain text is not
    def AddFailed(self, name: str, detail: str = "") -> None:
        self.AddItem("failed", name.removeprefix(ReportCore.listPrefix), detail)


GlobalReport = Report()
