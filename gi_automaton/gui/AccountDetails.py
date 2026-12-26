"""AccountDetails: what the account selector shows under each Genshin account: its dailies nations."""

from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.login.AccountSettings import AccountSettings
from gi_automaton.types.DailyNation import DailyNation


def AccountDetails(slot: int) -> dict:
    return {"lines": [
        [Locale.Get("gui.account_settings.kath_nation.label"), _NationName("Kath", slot)],
        [Locale.Get("gui.account_settings.bench_nation.label"), _NationName("CraftingBench", slot)],
    ], "image": "", "caption": []}


def _NationName(place: str, slot: int) -> str:
    names = {str(nation): name for nation, name in DailyNation.Choices(place)}
    default = str(int(DailyNation.DEFAULTS[place]))
    return names.get(str(AccountSettings.Read(DailyNation.KEYS[place], default, slot)).strip(), names[default])
