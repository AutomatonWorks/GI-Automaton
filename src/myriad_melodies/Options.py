from dataclasses import dataclass

LANE_COUNT = 6


@dataclass(frozen=True, slots=True)
class Options:
    gameHwnd: int
    # One scan code per lane, left to right; extended keys (arrows, numpad Enter...) as 0x1xx
    keys: tuple[int, ...]
    # Positive presses later
    hitOffsetMs: int
    tapMs: int
    holdTimeoutMs: int
    calibratePng: str | None
    # Saves the last seconds the bot saw whenever the gate closes
    frameDumpDir: str | None
    # Notes left unpressed on purpose per song, and up to this many more at random
    misses: int
    missesExtra: int
