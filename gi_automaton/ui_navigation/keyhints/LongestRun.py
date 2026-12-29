import numpy as np


def LongestRun(mask: np.ndarray) -> tuple[int, int]:
    best = (0, 0)
    start = None
    for index, on in enumerate(list(mask) + [False]):
        if on and (start is None):
            start = index
        elif (not on) and (start is not None):
            if (index - start) > (best[1] - best[0]):
                best = (start, index)
            start = None
    return best
