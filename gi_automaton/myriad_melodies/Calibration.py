import mss
import mss.tools
import numpy as np

from gi_automaton.myriad_melodies.detection.Geometry import Geometry

LANE_RGB = (0, 255, 0)
HIT_RGB = (255, 0, 0)
BAND_RGB = (0, 255, 255)
TOP_RGB = (255, 0, 255)
REF_LINE_WIDTH = 2


def _DrawRow(image: np.ndarray, y: int, width: int, rgb: tuple[int, int, int]) -> None:
    y1 = max(0, y - (width // 2))
    image[y1:(y1 + width), :] = rgb


def DrawGuides(image: np.ndarray, geometry: Geometry) -> None:
    client = geometry.client
    width = max(1, round(REF_LINE_WIDTH * geometry.scale))
    top = round(geometry.topY) - client.top
    hit = round(geometry.hitY) - client.top
    for lane in range(len(geometry.lanesX)):
        x1 = max(0, geometry.LanePx(lane) - client.left - (width // 2))
        image[max(0, top):max(0, hit), x1:(x1 + width)] = LANE_RGB
    _DrawRow(image, top, width, TOP_RGB)
    _DrawRow(image, round(geometry.bandTopY) - client.top, width, BAND_RGB)
    _DrawRow(image, round(geometry.bandBottomY) - client.top, width, BAND_RGB)
    _DrawRow(image, hit, width, HIT_RGB)


def SaveCalibrationPng(path: str, geometry: Geometry) -> None:
    client = geometry.client
    with mss.MSS() as sct:
        shot = sct.grab(client.AsMss())
    image = np.ascontiguousarray(np.asarray(shot)[:, :, 2::-1])
    DrawGuides(image, geometry)
    mss.tools.to_png(image.tobytes(), (shot.width, shot.height), output=path)
