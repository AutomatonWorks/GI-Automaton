"""Fish tracks over frames: blobs matched by position and size, with hysteresis, a heading and a lead point."""

# Positions are frame pixels at AIM_SCALE. The camera shift of each frame moves every track before matching, so the
# velocities are the fish's own and not the camera's.

from dataclasses import dataclass, field

import numpy as np

MATCH_RADIUS = 12
# A track only continues with a blob of similar size (a fish does not halve or double between frames; a new bubble
# next to a popped one usually does)
MAX_AREA_RATIO = 2.5
CONFIRM_HITS = 5
# A fish swims: a track counts once it has moved this far over the water (camera motion taken out); rocks, lanterns
# and bubbling lava stand out too but stay put
MIN_SWIM_PX = 6
DROP_MISSES = 8
VELOCITY_SMOOTHING = 0.3
# The bait goes this far ahead of a fish along its heading (a cast on top of a fish scares it); a fish slower than
# MIN_SPEED_PX a frame keeps the last heading it swam with
LEAD_PX = 30
MIN_SPEED_PX = 0.3


@dataclass
class Track:
    ident: int
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    area: float = 0.0
    hits: int = 1
    misses: int = 0
    path: list = field(default_factory=list)
    startX: float = 0.0
    startY: float = 0.0
    swam: bool = False
    # Unit vector of the last heading it swam with; None until it has moved
    heading: tuple[float, float] | None = None

    @property
    def confirmed(self) -> bool:
        return (self.hits >= CONFIRM_HITS) and self.swam

    def LeadPoint(self) -> tuple[int, int] | None:
        if self.heading is None:
            return None
        return int(self.x + (self.heading[0] * LEAD_PX)), int(self.y + (self.heading[1] * LEAD_PX))


def UpdateTracks(tracks: list[Track], found, nextId: int, cameraShift: tuple[float, float]) -> int:
    unused = list(found)
    for track in tracks:
        _FollowCamera(track, cameraShift)
        blob = _BestMatch(track, unused)
        if blob is None:
            track.misses += 1
            track.x += track.vx
            track.y += track.vy
            continue
        unused.remove(blob)
        _Hit(track, blob)
    tracks[:] = [track for track in tracks if track.misses <= DROP_MISSES]
    for blob in unused:
        tracks.append(Track(nextId, blob[0], blob[1], area=float(blob[2]), path=[(int(blob[0]), int(blob[1]))],
                            startX=blob[0], startY=blob[1]))
        nextId += 1
    return nextId


def _FollowCamera(track: Track, cameraShift: tuple[float, float]) -> None:
    track.x += cameraShift[0]
    track.y += cameraShift[1]
    track.startX += cameraShift[0]
    track.startY += cameraShift[1]


def _BestMatch(track: Track, blobs: list):
    best = None
    for blob in blobs:
        distance = np.hypot(blob[0] - (track.x + track.vx), blob[1] - (track.y + track.vy))
        similar = (max(blob[2], track.area) / max(1.0, min(blob[2], track.area))) <= MAX_AREA_RATIO
        if similar and (distance <= MATCH_RADIUS) and ((best is None) or (distance < best[0])):
            best = (distance, blob)
    return None if (best is None) else best[1]


def _Hit(track: Track, blob) -> None:
    track.vx += VELOCITY_SMOOTHING * ((blob[0] - track.x) - track.vx)
    track.vy += VELOCITY_SMOOTHING * ((blob[1] - track.y) - track.vy)
    track.x, track.y = blob[0], blob[1]
    track.area += VELOCITY_SMOOTHING * (blob[2] - track.area)
    speed = float(np.hypot(track.vx, track.vy))
    if speed >= MIN_SPEED_PX:
        track.heading = (track.vx / speed, track.vy / speed)
    track.hits += 1
    track.misses = 0
    if np.hypot(track.x - track.startX, track.y - track.startY) >= MIN_SWIM_PX:
        track.swam = True
    track.path.append((int(track.x), int(track.y)))
