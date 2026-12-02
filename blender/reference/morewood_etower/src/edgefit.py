"""Per-bin outer edge (max/min of roof points) along each wall; linear fit for wall angle."""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -24.0
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def bins(axis, side, a0, a1, c0, c1, st=2.0, zmin=28):
    A, Cc = (U, V) if axis == "v" else (V, U)   # A = along-wall coordinate, Cc = across
    xs, ys = [], []
    a = a0
    while a < a1:
        m = (A >= a) & (A < a + st) & (Cc >= c0) & (Cc <= c1) & (Z >= zmin)
        if m.sum() > 3:
            xs.append(a + st / 2); ys.append(Cc[m].max() if side == "max" else Cc[m].min())
        a += st
    xs, ys = np.array(xs), np.array(ys)
    k, b = np.polyfit(xs, ys, 1)
    print(axis, side, "fit slope %.4f (%.2f deg) mid %.2f" % (k, math.degrees(math.atan(k)), np.median(ys)), " ".join("%.0f:%.2f" % (x, y) for x, y in zip(xs, ys)))
bins("v", "max", 140, 188, 80, 92)
bins("v", "min", 140, 146, 70, 80)
bins("v", "min", 162, 188, 70, 80)
bins("u", "min", 75, 87, 135, 145, 1.0)
bins("u", "max", 75, 87, 180, 195, 1.0)
bins("u", "min", 63, 74, 140, 152, 1.0)
bins("u", "max", 63, 74, 155, 168, 1.0)
