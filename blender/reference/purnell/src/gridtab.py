"""Print DSM / DEM in the Purnell building grid G (u along TH deg CCW from east, v = +90 deg).
    uv run python ../blender/reference/purnell/src/gridtab.py [step] [u0 u1 v0 v1] [dsm|dem|ht]
"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.6
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
d, g = r["dsm"], r["dem"]
nx, ny, x0, y0, c = d["nx"], d["ny"], d["x0"], d["y0"], d["cell"]
Z = np.array(d["z"]).reshape(ny, nx); G = np.array(g["z"]).reshape(ny, nx)
C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def W(u, v): return (u * C - v * S, u * S + v * C)
def Gf(x, y): return (x * C + y * S, -x * S + y * C)
st = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
fp = r["footprint"][0]
gu = [Gf(*p) for p in fp]
if len(sys.argv) > 5:
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
else:
    u0, u1 = min(p[0] for p in gu) - 4, max(p[0] for p in gu) + 4
    v0, v1 = min(p[1] for p in gu) - 4, max(p[1] for p in gu) + 4
mode = sys.argv[6] if len(sys.argv) > 6 else "dsm"
if len(sys.argv) <= 5: print("footprint G:", [(round(a, 1), round(b, 1)) for a, b in gu])
A = {"dsm": Z, "dem": G, "ht": Z - G}[mode]
us = np.arange(u0, u1 + 1e-6, st)
print("v|u   " + " ".join("%5.0f" % u for u in us))
for v in np.arange(v1, v0 - 1e-6, -st):
    row = []
    for u in us:
        x, y = W(u, v)
        i, j = int(round((x - x0) / c)), int(round((y - y0) / c))
        row.append("%5.1f" % A[j, i] if 0 <= i < nx and 0 <= j < ny else "    .")
    print("%5.1f " % v + " ".join(row))
