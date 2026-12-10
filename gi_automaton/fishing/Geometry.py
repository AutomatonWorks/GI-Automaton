import math
from dataclasses import dataclass

from automaton_commons.worker.Region import Region

# Every client size upstream (Nigh/Genshin-fishing) ships templates for. Only the ones Genshin-Automaton
# supports are enabled; the rest keep their data and are refused.
UPSTREAM_RESOLUTIONS = (
    (1280, 720), (1440, 900), (1600, 900), (1920, 1080), (1920, 1200),
    (2560, 1080), (2560, 1440), (2560, 1600), (3440, 1440), (3840, 2160),
)
ENABLED_RESOLUTIONS = frozenset({(1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440)})

# Upstream lays everything out in fractions of the client diagonal.
# HUD icon slot, anchored to the bottom-right corner
ICON_AREA_WIDTH = 0.222
ICON_AREA_HEIGHT = 0.084
ICON_WIDTH = 0.0353
ICON_HEIGHT = 0.0442
# Reel bar, centred: upstream measures 0.27-0.59 and 0.22-0.64 from the left edge, which only lands on the
# centred bar by luck at 21:9; the same widths around the centre match upstream at 16:9.
BAR_HALF_WIDTH = 0.16
BAR_TOP = 0.03
BAR_BOTTOM = 0.10
STRIP_HALF_WIDTH = 0.21
# Marker search around the bar row and around a marker's last x
BAND_ABOVE = 0.005
BAND_BELOW = 0.014
FOLLOW_LEFT = 0.025
FOLLOW_RIGHT = 0.035


@dataclass(frozen=True, slots=True)
class Rect:
    # Client coordinates, right and bottom exclusive.
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def Clip(self, width: int, height: int) -> Rect:
        return Rect(max(0, self.left), max(0, self.top), min(width, self.right), min(height, self.bottom))

    def Inside(self, outer: Rect) -> Rect:
        return Rect(
            max(outer.left, self.left), max(outer.top, self.top),
            min(outer.right, self.right), min(outer.bottom, self.bottom),
        )


@dataclass(frozen=True, slots=True)
class CaptureArea:
    # A client rect as a worker CaptureGeometry.
    client: Region
    rect: Rect

    def CaptureRegion(self) -> Region:
        return Region(self.client.left + self.rect.left, self.client.top + self.rect.top, self.rect.width, self.rect.height)


def ResolutionName(client: Region) -> str:
    return f"{client.width}x{client.height}"


def IsUpstream(client: Region) -> bool:
    return (client.width, client.height) in UPSTREAM_RESOLUTIONS


def IsEnabled(client: Region) -> bool:
    return (client.width, client.height) in ENABLED_RESOLUTIONS


@dataclass(frozen=True, slots=True)
class FishingGeometry:
    client: Region
    diagonal: int

    def Px(self, fraction: float) -> int:
        return math.ceil(fraction * self.diagonal)

    def Area(self, rect: Rect) -> CaptureArea:
        return CaptureArea(self.client, rect.Clip(self.client.width, self.client.height))

    def IconRect(self) -> Rect:
        width, height = self.client.width, self.client.height
        return Rect(width - self.Px(ICON_AREA_WIDTH), height - self.Px(ICON_AREA_HEIGHT), width, height)

    def IconRectNear(self, x: int, y: int) -> Rect:
        # Around the last hit's top-left, as upstream narrows its search once it saw the icon.
        halfW, halfH = self.Px(ICON_WIDTH * 0.5), self.Px(ICON_HEIGHT * 0.5)
        rect = Rect(x - halfW, y - halfH, x + self.Px(ICON_WIDTH * 1.5), y + self.Px(ICON_HEIGHT * 1.5))
        return rect.Clip(self.client.width, self.client.height)

    def BarRect(self) -> Rect:
        centre = self.client.width // 2
        half = self.Px(BAR_HALF_WIDTH)
        return Rect(centre - half, self.Px(BAR_TOP), centre + half, self.Px(BAR_BOTTOM))

    def BandRect(self, barY: int) -> Rect:
        # Every marker search of a tick fits in this one grab: the wide strip around the bar row.
        # A needle must fit whole inside a search rect, as with AHK's ImageSearch.
        centre = self.client.width // 2
        half = self.Px(STRIP_HALF_WIDTH)
        top = barY - self.Px(BAND_ABOVE)
        bottom = barY + self.Px(BAND_BELOW)
        return Rect(centre - half, top, centre + half, bottom).Clip(self.client.width, self.client.height)

    def FollowRect(self, x: int, band: Rect) -> Rect:
        rect = Rect(x - self.Px(FOLLOW_LEFT), band.top, x + self.Px(FOLLOW_RIGHT), band.bottom)
        return rect.Inside(band)


def ComputeGeometry(client: Region) -> FishingGeometry:
    return FishingGeometry(client, math.ceil(math.hypot(client.width, client.height)))
