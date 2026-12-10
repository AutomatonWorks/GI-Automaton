from dataclasses import dataclass

from automaton_commons.worker.Region import Region

# The minigame UI is laid out on a 1920x1080 canvas, scaled uniformly to fit
# the client area and centred in it (pillarbox on ultrawide, letterbox on 16:10).
REF_WIDTH = 1920
REF_HEIGHT = 1080
REF_LANES_X = (418.5, 634.5, 851.5, 1067.5, 1284.5, 1500.5)
REF_HIT_Y = 920
REF_TOP_Y = 60
# Notes are tracked between these lines: below the countdown digits (~ref 315) and above the
# judgement text (~ref 665) and the gold burst a hit draws around the receptor (~ref 785).
REF_BAND_TOP_Y = 400
REF_BAND_BOTTOM_Y = 640

REF_PATCH_HALF_WIDTH = 2
REF_ZONE_MARGIN = 10
# Colour runs closer than this are one run; two taps in a lane can be ~24 apart.
REF_RUN_MERGE_GAP = 6
# Clear band above a hold's topmost purple that makes it the hold's end. The longest gap inside a
# hold seen in the band is ~71 (tail disc to see-through body, 2-1.png lane 1); a longer gap is two holds.
REF_HOLD_END_GAP = 110


@dataclass(frozen=True, slots=True)
class Geometry:
    client: Region
    scale: float
    lanesX: tuple[float, ...]
    hitY: float
    topY: float
    bandTopY: float
    bandBottomY: float
    patchHalfWidth: int
    zoneMargin: int
    runMergeGap: int
    holdEndGap: float

    def LanePx(self, lane: int) -> int:
        return round(self.lanesX[lane])

    def CaptureRegion(self) -> Region:
        top = round(self.bandTopY)
        bottom = round(self.bandBottomY) + 1
        left = round(min(self.lanesX)) - self.zoneMargin
        right = round(max(self.lanesX)) + self.zoneMargin
        return Region(left, top, right - left, bottom - top)


def _ScaledSize(reference: int, scale: float) -> int:
    return max(1, round(reference * scale))


def ComputeGeometry(client: Region) -> Geometry:
    scale = min(client.width / REF_WIDTH, client.height / REF_HEIGHT)
    originX = client.left + (client.width / 2)
    originY = client.top + (client.height / 2)

    def ToX(refX: float) -> float:
        return originX + ((refX - (REF_WIDTH / 2)) * scale)

    def ToY(refY: float) -> float:
        return originY + ((refY - (REF_HEIGHT / 2)) * scale)

    return Geometry(
        client=client,
        scale=scale,
        lanesX=tuple(ToX(x) for x in REF_LANES_X),
        hitY=ToY(REF_HIT_Y),
        topY=ToY(REF_TOP_Y),
        bandTopY=ToY(REF_BAND_TOP_Y),
        bandBottomY=ToY(REF_BAND_BOTTOM_Y),
        patchHalfWidth=_ScaledSize(REF_PATCH_HALF_WIDTH, scale),
        zoneMargin=_ScaledSize(REF_ZONE_MARGIN, scale),
        runMergeGap=_ScaledSize(REF_RUN_MERGE_GAP, scale),
        holdEndGap=REF_HOLD_END_GAP * scale,
    )
