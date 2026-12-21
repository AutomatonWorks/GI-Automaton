from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.Constants import Nation


class DailyNation:
    DISABLED = 0
    KEYS = {"CraftingBench": "CraftingBenchNation", "Kath": "KathNation", "Forge": "ForgeNation"}
    DEFAULTS = {"CraftingBench": 0, "Kath": Nation.MONDSTADT, "Forge": 0}

    @staticmethod
    def Configured(place):
        from gi_automaton.movement.Legs import Legs

        raw = AccountSettings.Read(DailyNation.KEYS[place], DailyNation.DEFAULTS[place])
        try:
            anchorId = int(str(raw).strip())
        except ValueError:
            return DailyNation.DEFAULTS[place]
        if anchorId == DailyNation.DISABLED:
            return anchorId
        return anchorId if Legs.Has(anchorId, Legs.START, place) else DailyNation.DEFAULTS[place]

    @staticmethod
    def Candidates(place):
        from gi_automaton.movement.dailies.KathMovement import KathMovement
        from gi_automaton.movement.Legs import Legs

        preferred = DailyNation.Configured(place)
        if preferred == DailyNation.DISABLED:
            return []
        candidates = [preferred]
        if place == "Kath":
            for candidate in KathMovement.KATH_PRIORITY:
                if (candidate != preferred) and Legs.Has(candidate, Legs.START, place):
                    candidates.append(candidate)
        return candidates

    @staticmethod
    def Choices(place):
        from gi_automaton.movement.Legs import Legs

        choices = [[DailyNation.DISABLED, Locale.Get("dailies.disabled")]]
        for anchorId in Legs.Anchors(place):
            choices.append([anchorId, Locale.Get(f"nation.{anchorId}")])
        return choices
