"""Facade returns: points in a band just outside/inside a wall line (grid G, TH=-15.5).
usage (uv run python from pipeline/): facade_returns.py south,north,west,east [out_off in_off]
-> per 0.5 m z bin: count, u/v extents and distance d from the wall line (+ = outside)."""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.5
_npy = Path(__file__).with_name("_pts.npy")   # cache of ref.json points (rebuilt when missing)
if _npy.exists():
    P = np.load(_npy)
else:
    P = np.array(json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))["points"]).reshape(-1, 3)
    np.save(_npy, P)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
oo = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
io = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0


def south_v(u):
    return np.where(u < -33.0, -256.2 - (u + 68) * (261.6 - 256.2) / 35.0, -262.0 - (u + 32) * (268.3 - 262.0) / 13.0)


for side in sys.argv[1].split(","):
    if side == "south":
        d = south_v(U) - V; m = (U > -69) & (U < -19) & (d > -io) & (d < oo)
    elif side == "north":
        d = V + 227.85; m = (U > -69) & (U < -16) & (d > -io) & (d < oo)
    elif side == "west":
        d = -68.05 - U; m = (V > -257) & (V < -227) & (d > -io) & (d < oo)
    else:
        d = U + 16.3; m = (V > -253) & (V < -232) & (d > -io) & (d < oo)
    print("==", side, m.sum())
    for ee in np.arange(-15, 36, 0.5):
        mm = m & (Z >= ee) & (Z < ee + 0.5)
        if mm.sum():
            print("%6.1f %5d  u %.1f..%.1f v %.1f..%.1f  d %.2f..%.2f" % (ee, mm.sum(), U[mm].min(), U[mm].max(), V[mm].min(), V[mm].max(), d[mm].min(), d[mm].max()))
