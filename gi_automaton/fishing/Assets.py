from pathlib import Path

from automaton_commons.worker.Region import Region
from gi_automaton.fishing.Geometry import ResolutionName
from gi_automaton.fishing.Matcher import LoadTemplate, Template

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
TEMPLATE_NAMES = ("ready", "casting", "reel", "bar", "left", "right", "cur")


class MissingTemplates(Exception):
    pass


def LoadTemplates(client: Region) -> dict[str, Template]:
    folder = ASSETS_DIR / ResolutionName(client)
    missing = [name for name in TEMPLATE_NAMES if not (folder / f"{name}.png").is_file()]
    if missing:
        raise MissingTemplates(f"{folder} lacks {', '.join(missing)}")
    return {name: LoadTemplate(folder / f"{name}.png") for name in TEMPLATE_NAMES}
