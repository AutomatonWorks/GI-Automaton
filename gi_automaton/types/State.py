from automaton_commons.types.StateCore import StateCore
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel


# The resin is filled in by MacroSuites.ReadResin, the pick by the stage picker (StageSelectHooks).
class State(StateCore):
    def __init__(self):
        super().__init__()
        self.ocrEnergy = None
        self.condensedResin = None
        self.condensedRuns = 0

    # =========
    # Setters
    # =========

    def SetResin(self, resin) -> None:
        """resin: Original Resin to spend"""
        self.SetEnergy(resin)

    def SetOcrResin(self, resin) -> None:
        """resin: int read from the Handbook, or None when the OCR failed"""
        self.SetOcrEnergy(resin)

    def SetCondensedResin(self, count) -> None:
        """count: Condensed Resin read from the Handbook, or None when unread"""
        self.condensedResin = count
        Logger.Log(f">> STATE - Condensed Resin set to: {self.condensedResin}", LogLevel.DEBUG)

    def SetCondensedRuns(self, count) -> None:
        """count: runs to pay with Condensed Resin"""
        self.condensedRuns = count
        Logger.Log(f">> STATE - Condensed runs set to: {self.condensedRuns}", LogLevel.DEBUG)

    # =========
    # Getters
    # =========

    def GetResin(self):
        return self.GetEnergy()

    def GetOcrResin(self):
        return self.GetOcrEnergy()

    def GetCondensedResin(self):
        return self.condensedResin

    def GetCondensedRuns(self):
        return self.condensedRuns
