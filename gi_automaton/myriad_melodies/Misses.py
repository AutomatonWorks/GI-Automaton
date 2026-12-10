import random

# Notes played between two deliberate misses, so they spread over the song.
MIN_NOTES_BETWEEN = 10
MAX_NOTES_BETWEEN = 40


class MissPlan:
    # Picks the notes the bot leaves unpressed on purpose: `count` plus 0 to `extra` per song, at random and spread out.

    def __init__(self, count: int, extra: int, rng: random.Random | None = None) -> None:
        self._count = count
        self._extra = extra
        self._rng = rng or random.Random()
        self._left = 0
        self._untilNext = 0
        self.Reset()

    def Reset(self) -> None:
        self._left = self._count + self._rng.randint(0, self._extra)
        self._untilNext = self._Gap()

    def Take(self) -> bool:
        # True when this note is the one to miss.
        if self._left == 0:
            return False
        if self._untilNext > 0:
            self._untilNext -= 1
            return False
        self._left -= 1
        self._untilNext = self._Gap()
        return True

    def _Gap(self) -> int:
        return self._rng.randint(MIN_NOTES_BETWEEN, MAX_NOTES_BETWEEN)
