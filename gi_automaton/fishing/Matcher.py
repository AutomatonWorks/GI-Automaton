from dataclasses import dataclass
from pathlib import Path

import numpy as np

# Needle pixels of this colour are ignored, as AHK's ImageSearch "*TransFuchsia".
TRANSPARENT_RGB = (255, 0, 255)
# Below this many candidates, each survivor is checked whole.
VERIFY_LIMIT = 32
ANCHOR_SEED = 7


@dataclass(frozen=True, slots=True, eq=False)
class Template:
    name: str
    pixels: np.ndarray  # int16 BGR, rows x columns x 3, the layout mss frames use
    mask: np.ndarray  # bool, True where the needle pixel counts
    anchors: tuple[tuple[int, int], ...]  # (row, column) of the counted pixels, spread over the needle

    @property
    def height(self) -> int:
        return self.pixels.shape[0]

    @property
    def width(self) -> int:
        return self.pixels.shape[1]


def TemplateFromRgba(name: str, rgba: np.ndarray) -> Template:
    rgb = rgba[:, :, :3]
    opaque = rgba[:, :, 3] > 0
    mask = opaque & ~np.all(rgb == TRANSPARENT_RGB, axis=2)
    rows, cols = np.nonzero(mask)
    if rows.size == 0:
        raise ValueError(f"template {name} has no opaque pixel")
    order = np.random.default_rng(ANCHOR_SEED).permutation(rows.size)
    anchors = tuple((int(rows[i]), int(cols[i])) for i in order)
    bgr = rgb[:, :, ::-1].astype(np.int16)
    return Template(name, bgr, mask, anchors)


def LoadTemplate(path: Path) -> Template:
    # QtGui reads PNG without a QApplication; PIL is not in the venv.
    from PySide6.QtGui import QImage

    image = QImage(str(path))
    if image.isNull():
        raise ValueError(f"cannot read {path}")
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    width, height = image.width(), image.height()
    raw = np.frombuffer(image.constBits(), dtype=np.uint8, count=image.sizeInBytes())
    rgba = raw.reshape(height, image.bytesPerLine())[:, : width * 4].reshape(height, width, 4).copy()
    return TemplateFromRgba(path.stem, rgba)


def AsHaystack(bgra: np.ndarray) -> np.ndarray:
    # A view, no copy: the BGR channels of an mss frame.
    return bgra[:, :, :3]


def Find(haystack: np.ndarray, template: Template, tolerance: int) -> tuple[int, int] | None:
    # First top-left (x, y) where every counted needle pixel is within tolerance on each channel,
    # scanning rows top-down like AHK's ImageSearch. The needle must fit whole inside the haystack.
    # One full pass for the first needle pixel; the survivors are then filtered pixel by pixel.
    rows = haystack.shape[0] - template.height + 1
    cols = haystack.shape[1] - template.width + 1
    if (rows <= 0) or (cols <= 0):
        return None
    firstDy, firstDx = template.anchors[0]
    window = haystack[firstDy:firstDy + rows, firstDx:firstDx + cols]
    ys, xs = np.nonzero(_Within(window, template.pixels[firstDy, firstDx], tolerance))
    for dy, dx in template.anchors[1:]:
        if ys.size <= VERIFY_LIMIT:
            break
        low, high = _Bounds(template.pixels[dy, dx], tolerance)
        values = haystack[ys + dy, xs + dx]
        keep = np.all((values >= low) & (values <= high), axis=1)
        ys, xs = ys[keep], xs[keep]
    for y, x in zip(ys, xs):
        if _MatchesAt(haystack, template, int(y), int(x), tolerance):
            return int(x), int(y)
    return None


def _Bounds(color: np.ndarray, tolerance: int) -> tuple[np.ndarray, np.ndarray]:
    low = np.clip(color - tolerance, 0, 255).astype(np.uint8)
    high = np.clip(color + tolerance, 0, 255).astype(np.uint8)
    return low, high


def _Within(window: np.ndarray, color: np.ndarray, tolerance: int) -> np.ndarray:
    low, high = _Bounds(color, tolerance)
    mask = (window[:, :, 0] >= low[0]) & (window[:, :, 0] <= high[0])
    for channel in (1, 2):
        mask &= window[:, :, channel] >= low[channel]
        mask &= window[:, :, channel] <= high[channel]
    return mask


def _MatchesAt(haystack: np.ndarray, template: Template, y: int, x: int, tolerance: int) -> bool:
    patch = haystack[y:y + template.height, x:x + template.width].astype(np.int16)
    close = np.all(np.abs(patch - template.pixels) <= tolerance, axis=2)
    return bool(np.all(close | ~template.mask))
