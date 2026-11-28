"""Which pixels over the water may be fish, for any water and fish colour (clear, night, lava)."""

# A fish pixel stands out from the water around it (Lab distance to a heavily smoothed copy of the frame, over a
# threshold set by the water's own texture) and differs from a camera-aligned history of the water, so shores, rocks
# and lanterns, which stand out too but stay put, drop out. The rod, the aiming arc and the line are masked.
# Frames are the game client at AIM_SCALE.

import cv2
import numpy as np

AIM_SCALE = 0.25

# Only the water inside this outline is searched: a box over the water with square notches for the minimap (top
# left), the HUD icons (top right) and the character (bottom centre). Points in 2000x837 pixels, scaled to any frame
# size.
WATER_OUTLINE_SIZE = (2000, 837)
WATER_OUTLINE = [
    (20, 200), (380, 200), (380, 70), (1450, 70), (1450, 100), (1980, 100),
    (1980, 700), (900, 700), (900, 600), (580, 600), (580, 700), (20, 700),
]

# The water around a pixel: a median over BACKGROUND_PX frame pixels, computed at 1/BACKGROUND_SHRINK size
BACKGROUND_PX = 41
BACKGROUND_SHRINK = 4
# Lab distance from that water that makes a pixel stand out, measured per frame on the water itself:
# TEXTURE_FACTOR times the water's own texture (the distance that TEXTURE_PERCENTILE of it stays under; ripples on
# lava, nearly nothing on calm water), never below MIN_COLOR_DISTANCE
MIN_COLOR_DISTANCE = 18
TEXTURE_PERCENTILE = 90
TEXTURE_FACTOR = 2.5
# What the water looked like lately, kept aligned with the camera; a fish pixel must also differ from it by the same
# threshold. HISTORY_RATE is how much of each frame goes into it (about 1/rate frames to fade in a still object)
HISTORY_RATE = 0.015
# What has stood out in that history and is bigger or longer than any fish (shores, rocks) is scenery; waves break and
# foam around it, so pixels within STATIC_MARGIN_PX of it are dropped too. A fish that hovered into the history is
# fish-sized and stays out of it.
STATIC_MARGIN_PX = 9
# A scene cut (a menu opened or closed, a teleport) changes most of the picture at once: when the median pixel differs
# from the history by more than this, the history starts over from the current frame
SCENE_CUT_DISTANCE = 25
# Rod, aiming arc and line: low saturation and bright (OpenCV HSV); a corridor of CORRIDOR_PX around them is dropped
# too, since their edges and the rod's gold rings stand out from the water as well
NEAR_WHITE_MAX_SATURATION = 90
NEAR_WHITE_MIN_VALUE = 150
CORRIDOR_PX = 7
# The rod in shade is too dim for near-white, but it is the only long straight steep line over the water: pale
# segments at least ROD_MIN_LENGTH_PX long and steeper than ROD_MIN_ANGLE_DEG are dropped with a ROD_CORRIDOR_PX band
ROD_MAX_SATURATION = 150
ROD_MIN_VALUE = 90
ROD_MIN_LENGTH_PX = 50
ROD_MIN_ANGLE_DEG = 35
ROD_CORRIDOR_PX = 13
# Fish-sized at AIM_SCALE; the character is far larger, shore reflections are long strips
MIN_BLOB_AREA = 25
MAX_BLOB_AREA = 700
MAX_BLOB_ASPECT = 4.0

SUM_CHANNELS = np.ones((1, 3), np.float32)


def WaterMask(height: int, width: int) -> np.ndarray:
    mask = np.zeros((height, width), np.uint8)
    sx = width / WATER_OUTLINE_SIZE[0]
    sy = height / WATER_OUTLINE_SIZE[1]
    outline = np.array([[round(x * sx), round(y * sy)] for x, y in WATER_OUTLINE], np.int32)
    cv2.fillPoly(mask, [outline], 255)
    return mask


class FishPixels:
    # Keeps the water history between frames; pixels() is called once per frame with that frame's camera shift.

    def __init__(self, mask: np.ndarray) -> None:
        self._mask = mask
        self._history: np.ndarray | None = None

    def Pixels(self, frame: np.ndarray, cameraShift: tuple[float, float]) -> np.ndarray:
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        height, width = lab.shape[:2]
        small = cv2.resize(lab, (width // BACKGROUND_SHRINK, height // BACKGROUND_SHRINK), interpolation=cv2.INTER_AREA)
        kernelPx = (BACKGROUND_PX // BACKGROUND_SHRINK) | 1
        water = cv2.resize(cv2.medianBlur(small, kernelPx), (width, height), interpolation=cv2.INTER_LINEAR)
        lab = lab.astype(np.float32)
        water = water.astype(np.float32)
        distance = ColorDistance(lab, water)
        corridor = _RodAndLine(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
        threshold = StandOutThreshold(distance[(self._mask > 0) & (~corridor)])
        new = self._NewAgainstHistory(lab, water, threshold, cameraShift)
        kept = np.where((distance > threshold) & new & (~corridor) & (self._mask > 0), 255, 0).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        kept = cv2.morphologyEx(kept, cv2.MORPH_OPEN, kernel)
        return cv2.morphologyEx(kept, cv2.MORPH_CLOSE, kernel, iterations=2)

    # Pixels that may be fish as far as the history goes: changed from it, and away from what stands out in it
    def _NewAgainstHistory(self, lab: np.ndarray, water: np.ndarray, threshold: float,
                             cameraShift: tuple[float, float]) -> np.ndarray:
        if self._history is None:
            self._history = lab.copy()
            return np.ones(lab.shape[:2], bool)
        height, width = lab.shape[:2]
        followCamera = np.float32([[1, 0, cameraShift[0]], [0, 1, cameraShift[1]]])
        history = cv2.warpAffine(self._history, followCamera, (width, height), borderMode=cv2.BORDER_REPLICATE)
        difference = ColorDistance(lab, history)
        if float(np.median(difference[self._mask > 0])) > SCENE_CUT_DISTANCE:
            self._history = lab.copy()
            return np.ones(lab.shape[:2], bool)
        changed = difference > threshold
        scenery = SceneryOf(ColorDistance(history, water) > threshold)
        margin = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, ((2 * STATIC_MARGIN_PX) + 1, (2 * STATIC_MARGIN_PX) + 1))
        nearScenery = cv2.dilate(scenery, margin) > 0
        self._history = cv2.addWeighted(history, 1.0 - HISTORY_RATE, lab, HISTORY_RATE, 0.0)
        return changed & (~nearScenery)


# Euclidean distance between two float32 Lab images, per pixel (OpenCV's vectorised calls; numpy's norm was most of
# the frame time)
def ColorDistance(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    difference = cv2.subtract(first, second)
    squared = cv2.transform(cv2.multiply(difference, difference), SUM_CHANNELS)
    return cv2.sqrt(squared)


def StandOutThreshold(waterDistances: np.ndarray) -> float:
    if waterDistances.size == 0:
        return float(MIN_COLOR_DISTANCE)
    texture = float(np.percentile(waterDistances, TEXTURE_PERCENTILE))
    return max(float(MIN_COLOR_DISTANCE), TEXTURE_FACTOR * texture)


def SceneryOf(standsOut: np.ndarray) -> np.ndarray:
    _, labels, stats, _ = cv2.connectedComponentsWithStats(standsOut.astype(np.uint8))
    width = stats[:, cv2.CC_STAT_WIDTH]
    height = stats[:, cv2.CC_STAT_HEIGHT]
    aspect = np.maximum(width, height) / np.maximum(1, np.minimum(width, height))
    big = (stats[:, cv2.CC_STAT_AREA] > MAX_BLOB_AREA) | (aspect > MAX_BLOB_ASPECT)
    big[0] = False
    return big[labels].astype(np.uint8)


def _RodAndLine(hsv: np.ndarray) -> np.ndarray:
    nearWhite = ((hsv[:, :, 1] < NEAR_WHITE_MAX_SATURATION) & (hsv[:, :, 2] > NEAR_WHITE_MIN_VALUE)).astype(np.uint8)
    corridor = cv2.dilate(nearWhite, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (CORRIDOR_PX, CORRIDOR_PX))) > 0
    return corridor | _RodBand(hsv)


def _RodBand(hsv: np.ndarray) -> np.ndarray:
    pale = ((hsv[:, :, 1] < ROD_MAX_SATURATION) & (hsv[:, :, 2] > ROD_MIN_VALUE)).astype(np.uint8) * 255
    edges = cv2.Canny(pale, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 30, minLineLength=ROD_MIN_LENGTH_PX, maxLineGap=6)
    band = np.zeros(hsv.shape[:2], np.uint8)
    if lines is None:
        return band > 0
    for x1, y1, x2, y2 in lines.reshape(-1, 4):
        angle = np.degrees(np.arctan2(abs(y2 - y1), abs(x2 - x1)))
        if angle >= ROD_MIN_ANGLE_DEG:
            cv2.line(band, (int(x1), int(y1)), (int(x2), int(y2)), 255, ROD_CORRIDOR_PX)
    return band > 0


def Blobs(kept: np.ndarray) -> list[tuple[float, float, int]]:
    count, _, stats, centroids = cv2.connectedComponentsWithStats(kept)
    found = []
    for index in range(1, count):
        area = int(stats[index, cv2.CC_STAT_AREA])
        width = int(stats[index, cv2.CC_STAT_WIDTH])
        height = int(stats[index, cv2.CC_STAT_HEIGHT])
        aspect = max(width, height) / max(1, min(width, height))
        if (MIN_BLOB_AREA <= area <= MAX_BLOB_AREA) and (aspect <= MAX_BLOB_ASPECT):
            found.append((float(centroids[index][0]), float(centroids[index][1]), area))
    return found
