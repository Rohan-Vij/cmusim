"""Intersect a Street View bearing ray from a pano with a plan wall (helper for entrance placement)."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "pipeline"))
from config import to_local  # noqa
TH = math.radians(43.6)
C, S = math.cos(TH), math.sin(TH)
UV = lambda x, y: (x * C + y * S, -x * S + y * C)


def ray(lat, lon, bearing, wall_v=None, wall_u=None):
    x, y = to_local(lon, lat)
    b = math.radians(bearing)
    dx, dy = math.sin(b), math.cos(b)
    u0, v0 = UV(x, y)
    du, dv = UV(dx, dy)
    if wall_v is not None:
        k = (wall_v - v0) / dv
    else:
        k = (wall_u - u0) / du
    return (u0 + du * k, v0 + dv * k), k, (x, y), (u0, v0)


if __name__ == "__main__":
    print(ray(40.4471363, -79.9521848, 233, wall_v=571.6))
    print(ray(40.4471363, -79.9521848, 228, wall_v=571.6))
    print("court pano", ray(40.4467943, -79.9532471, 46, wall_u=-312.3))
