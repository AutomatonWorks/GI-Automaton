from automaton_commons.types.StageTypeDatabaseCore import StageTypeDatabaseCore


# No stage-select flow yet - scaffolding only, so adding real stages later
# is data entry rather than plumbing. Not imported/called anywhere yet.
class StageType:
    pass


class StageTypeDatabase(StageTypeDatabaseCore):
    def _LoadAllStageTypes(self) -> None:
        pass
