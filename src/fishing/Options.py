from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Options:
    gameHwnd: int
    # Cast on its own and stop after BITE_TIMEOUT_S without a bite; without it the player casts
    autoCast: bool = False
    # How long a cast holds the button
    castHoldMs: int = 1000
    # Mouse counts a cast pulls the aim down (negative = up)
    castDown: int = 0
    # Steer each cast onto a fish (needs autoCast)
    aim: bool = False
