# grid G (u, v) -> lat/lon for Street View lookups. Run from pipeline/: uv run python ../blender/reference/courtyard_marriott_oakland/src/ll.py u v [u v ...]
import math, sys
from config import _to_wgs
from pyproj import Transformer
TH = math.radians(43.43); c, s = math.cos(TH), math.sin(TH)
a = [float(x) for x in sys.argv[1:]]
for i in range(0, len(a), 2):
    u, v = a[i], a[i + 1]
    x, y = -776 + u * c - v * s, 132 + u * s + v * c
    lon, lat = _to_wgs.transform(x, y)
    print(f"u {u} v {v} -> world ({x:.1f},{y:.1f}) -> {lat:.6f},{lon:.6f}")
