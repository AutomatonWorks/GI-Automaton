from gi_automaton.fishing.Detector import Markers

# Hold while the predicted cursor is left of this share of the predicted zone (upstream's k).
TARGET_SHARE = 0.4
# Upstream's k when a bound was missed this tick and only its stale prediction is left.
ONE_SIDED_SHARE = 0.2
# Upstream's tick: 70 ms from start to start, or 10 ms after a detection slower than 60 ms.
TICK_S = 0.070
SLOW_DETECTION_S = 0.060
SLOW_TICK_WAIT_S = 0.010


class _Track:
    # One needle's x and its one-tick linear prediction; the prediction survives a missed tick.

    def __init__(self) -> None:
        self.lastX: int | None = None
        self.predicted: float | None = None

    def Update(self, x: int | None) -> None:
        if x is None:
            return
        self.predicted = float(x) if (self.lastX is None) else float((2 * x) - self.lastX)
        self.lastX = x


class ReelController:
    # Bang-bang control as upstream: holding the button moves the cursor right, releasing lets it fall left.
    # Per-fish state, reset at every bite (upstream kept the last fish's predictions).

    def __init__(self) -> None:
        self.Reset()

    def Reset(self) -> None:
        self._left = _Track()
        self._right = _Track()
        self._cur = _Track()

    def Decide(self, markers: Markers) -> bool | None:
        # True = hold, False = release, None = every needle is gone (the minigame may be over).
        if markers.NoneFound():
            return None
        self._left.Update(markers.left)
        self._right.Update(markers.right)
        self._cur.Update(markers.cur)
        left, right, cur = self._left.predicted, self._right.predicted, self._cur.predicted
        if (left is None) or (right is None) or (cur is None):
            return False
        bothBounds = (markers.left is not None) and (markers.right is not None)
        share = TARGET_SHARE if bothBounds else ONE_SIDED_SHARE
        return cur < ((share * right) + ((1 - share) * left))


def NextTickWait(detectionS: float) -> float:
    if detectionS > SLOW_DETECTION_S:
        return SLOW_TICK_WAIT_S
    return TICK_S - detectionS
