import re
from collections import Counter

import numpy as np

from automaton_commons.libs.Ocr import OCR
from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import (
    AspectRatio,
    GetGameClientOrigin,
    Position,
    Resolution,
    ScreenScale,
)
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from gi_automaton.screen.Offset import Offset


class ResinCheck:
    # The readout digits are tried at their own size first, the usual sweep is the fallback. Scale 2.5 is the one
    # that keeps a slash the others read as a 1 (69/200 -> 691200).
    RESIN_TRANSFORMS = ({"scale": 1}, {"scale": 1.5}, {"scale": 2.5}) + SCAN_TRANSFORMS
    # A word of its own: with the icon read into it the first digit can be lost ("KT14/200" for 114)
    RESIN_PATTERN = r"(?<!\S)(\d{1,4})\s*/\s*\d{3}(?!\d)"

    CONDENSED_PATTERN = r"(?<!\d)(\d)\W{0,2}\s+"
    # the slash behind the resin, which is known by then, may read as a 1
    CONDENSED_END_PATTERN = r"\s*[/1]\s*\d{3}(?!\d)"
    # letters a lone 1 or 0 reads as
    LOOKALIKES = str.maketrans("lIoO", "1100")
    CONDENSED_CAP = 5
    CONDENSED_TRANSFORMS = tuple({"scale": scale, **look} for scale in (1, 2, 3, 4) for look in ({}, {"invertcolors": True}))
    # One read alone can take a digit for another, so the reads vote.
    MIN_VOTES = 3
    # Both readouts have the same background; the page around them is brighter by 39
    BACKGROUND_TOLERANCE = 15

    # Color is unused (OCR, not PixelSearch). Wide enough for four digits: the readout grows to the left.
    RESIN_AREA = PixelDef("", Position.C, AspectRatio.U, "ResinCheck.RESIN_AREA", {
        Resolution.FHD: [1659, 201, 1801, 240, Offset.NONE],
        Resolution.QHD: [2225, 268, 2415, 320, Offset.NONE],
    })
    # The rows of the digits, clear of the bright page above and below the readouts
    DIGIT_ROWS = PixelDef("", Position.C, AspectRatio.U, "ResinCheck.DIGIT_ROWS", {
        Resolution.FHD: [1659, 208, 1801, 232, Offset.NONE],
        Resolution.QHD: [2225, 277, 2415, 309, Offset.NONE],
    })

    @classmethod
    def ReadResin(cls):
        """The current Original Resin as an int, None when unread."""
        Logger.Log("+=+=+ ReadResin +=+=+", LogLevel.VERBOSE)
        return cls._ReadCurrent()[0]

    @classmethod
    def ReadResinBar(cls):
        """(Original Resin, Condensed Resin) from the Handbook's Domains tab, each None when unread."""
        Logger.Log("+=+=+ ReadResinBar +=+=+", LogLevel.VERBOSE)
        resin, span = cls._ReadCurrent()
        return resin, (None if (span is None) else cls._ReadCondensed(resin, span))

    # The OCR skips a digit that stands alone, and the icon between them breaks up the line. So the condensed resin is
    # joined to the resin without the icon and read as one line. resinSpan: the client x where the resin starts and ends.
    @classmethod
    def _ReadCondensed(cls, resin, resinSpan):
        area = cls.DIGIT_ROWS.Get()
        if not area:
            return None
        left = resinSpan[0] - Offset.CONDENSED_LEFT.Get()
        right = resinSpan[0] - Offset.CONDENSED_RIGHT.Get()
        resinLeft = resinSpan[0] - Offset.RESIN_PAD_LEFT.Get()
        resinRight = resinSpan[1] + Offset.RESIN_PAD_RIGHT.Get()
        top = area.GetTopLeftCoords()[1]
        bar = ScreenSnapshot.AreaPixels(left, top, resinRight - left, area.GetBottomRightCoords()[1] - top)
        digit, fraction = bar[:, :(right - left)], bar[:, (resinLeft - left):]
        # the blank page would read as a 0
        if abs(cls._Background(digit) - cls._Background(fraction)) > cls.BACKGROUND_TOLERANCE:
            Logger.Log(">>> No Condensed Resin on this screen", LogLevel.DEBUG)
            return None
        joined = np.hstack([digit, fraction])
        votes = Counter()
        for line in (read for pixels in cls._ClearLines(joined) for read in cls._LineReads(pixels)):
            count = re.search(cls.CONDENSED_PATTERN + str(resin) + cls.CONDENSED_END_PATTERN, line.translate(cls.LOOKALIKES))
            if count and (int(count.group(1)) <= cls.CONDENSED_CAP):
                votes[int(count.group(1))] += 1
        Logger.Log(f">>> Condensed Resin votes at x={left}: {dict(votes)}", LogLevel.VERBOSE)
        condensed = cls._Winner(votes)
        Logger.Log(f">>> Condensed Resin parsed: {condensed}", LogLevel.ERROR if (condensed is None) else LogLevel.DEBUG)
        return condensed

    @staticmethod
    def _Background(pixels) -> float:
        return float(np.median(pixels[:, :, :3].min(axis=2)))

    # Two versions to vote on: white digits on plain black with a margin, and the same tighter and twice in a row.
    @classmethod
    def _ClearLines(cls, pixels) -> list:
        height = pixels.shape[0]
        clear = np.pad(cls._Clear(pixels), ((height // 4,) * 2, (height // 2,) * 2))
        lines = [clear]
        lit = np.flatnonzero((clear > 90).any(axis=0))
        if len(lit) > 0:
            tight = np.pad(clear[:, lit[0]:lit[-1] + 1], ((0, 0), (height // 2,) * 2))
            lines.append(np.tile(np.clip((tight - 60) * 1.4, 0, 255), (1, 2)))
        return [cls._ToPixels(line) for line in lines]

    # The brightness of light text, stretched to 0 for its background and 255 for the text
    @staticmethod
    def _Clear(pixels):
        light = pixels[:, :, :3].min(axis=2).astype(float)
        dark, bright = np.median(light), np.percentile(light, 99)
        return np.clip((light - dark) / max(1, bright - dark), 0, 1) * 255

    @staticmethod
    def _ToPixels(brightness):
        return np.dstack([brightness, brightness, brightness, np.full_like(brightness, 255)]).astype(np.uint8)

    @classmethod
    def _LineReads(cls, pixels) -> list[str]:
        reads = []
        for transform in cls.CONDENSED_TRANSFORMS:
            options = {**transform, "scale": transform["scale"] / ScreenScale()}
            reads.append(OCR.Recognize(OCR.PrepareImage(pixels, 0, 0, pixels.shape[1], pixels.shape[0], options)).text)
        return reads

    # The count most reads agree on, None without a clear winner.
    @classmethod
    def _Winner(cls, votes):
        best = votes.most_common(2)
        if (not best) or (best[0][1] < cls.MIN_VOTES):
            return None
        if (len(best) > 1) and (best[0][1] < (2 * best[1][1])):
            return None
        return best[0][0]

    # The current resin and where its fraction starts and ends (client x), None for what is unread
    @classmethod
    def _ReadCurrent(cls) -> tuple:
        area = cls.RESIN_AREA.Get()
        if not area:
            Logger.Log(">>> Resin: game window unavailable.", LogLevel.ERROR)
            return None, None

        x, y = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        Logger.Log(f">>> Resin OCR band: [{x},{y}] {right - x}x{bottom - y}", LogLevel.VERBOSE)
        # LibOCR.Highlight(x, y, right - x, bottom - y, 250, "Red", 1)

        # No leftmost-number fallback like ZZZ has: a lost slash merges both numbers ("53200").
        result = LibOCR.Scan(x, y, right - x, bottom - y, cls.RESIN_PATTERN, cls.RESIN_TRANSFORMS)
        if result:
            Logger.Log(f">>> Resin OCR raw: '{result.text}'", LogLevel.VERBOSE)
            m = re.search(cls.RESIN_PATTERN, result.text)
            if m:
                resin = int(m.group(1))
                Logger.Log(f">>> Resin parsed: {resin}", LogLevel.DEBUG)
                return resin, cls._Span(result, m)
        Logger.Log(">>> OCR Read Resin error!!!", LogLevel.ERROR)
        return None, None

    # None when the match starts inside a word
    @staticmethod
    def _Span(result, match):
        originX = GetGameClientOrigin()[0]
        left = right = None
        start = 0
        for word in result.words:
            start = result.text.index(word.text, start)
            if start == match.start():
                left = word.boundingRect.x - originX
            if start < match.end():
                right = word.boundingRect.x + word.boundingRect.w - originX
            start += len(word.text)
        return None if (left is None) else (left, right)
