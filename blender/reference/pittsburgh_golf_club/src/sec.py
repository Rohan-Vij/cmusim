"""Lidar sections in a rotated frame.
cd pipeline && uv run python ../blender/reference/pittsburgh_golf_club/src/sec.py <th> <axis u|v> <a0> <a1> <b0> <b1> [step]
Profile along <axis> from a0..a1 (bins of step), using points whose other coordinate is within b0..b1.
Prints count, p50, p90 and max z per bin (and the DEM ground under the bin centre)."""
import json, sys, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
th = math.radians(float(sys.argv[1])); ax = sys.argv[2]
a0, a1, b0, b1 = map(float, sys.argv[3:7]); st = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
C, S = math.cos(th), math.sin(th)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
A, B = (U, V) if ax == "u" else (V, U)
dem = r["dem"]; DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
def g(a, b):
    u, v = (a, b) if ax == "u" else (b, a)
    x, y = u * C - v * S, u * S + v * C
    i, j = int(round((x - dem["x0"]) / dem["cell"])), int(round((y - dem["y0"]) / dem["cell"]))
    return DZ[j, i] if 0 <= i < dem["nx"] and 0 <= j < dem["ny"] else float("nan")
m = (B >= b0) & (B < b1)
for a in np.arange(a0, a1, st):
    s = m & (A >= a) & (A < a + st); z = P[s, 2]
    gr = g(a + st / 2, (b0 + b1) / 2)
    if len(z): print(f"{a:8.2f} n{len(z):4d} p50 {np.median(z):6.2f} p90 {np.percentile(z, 90):6.2f} max {z.max():6.2f}  g {gr:6.2f}")
    else: print(f"{a:8.2f} --  g {gr:6.2f}")
