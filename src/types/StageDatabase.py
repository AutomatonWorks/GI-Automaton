from automaton_commons.types.StageDatabaseCore import StageDatabaseCore


# No stage-select flow yet - scaffolding only, so adding real stages later
# is data entry rather than plumbing. Not imported/called anywhere yet.
class StageDatabase(StageDatabaseCore):
    def _LoadAllStages(self) -> None:
        pass
