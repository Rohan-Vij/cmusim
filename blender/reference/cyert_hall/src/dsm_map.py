"""Print DSM (and DSM-DEM) around the footprint as a character map. uv run python (from pipeline/).
    uv run python ../blender/reference/cyert_hall/src/dsm_map.py [x0 x1 y0 y1] [abs|rel]
"""
import json, sys
from pathlib import Path
import numpy as np

r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
d, e = r["dsm"], r["dem"]
S = np.array(d["z"], float).reshape(d["ny"], d["nx"])
G = np.array(e["z"], float).reshape(e["ny"], e["nx"])
fp = r["footprint"][0]
x0, x1, y0, y1 = (float(a) for a in sys.argv[1:5]) if len(sys.argv) > 4 else (90, 168, -112, -55)
mode = sys.argv[5] if len(sys.argv) > 5 else "abs"


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        xa, ya = ring[i]; xb, yb = ring[(i + 1) % len(ring)]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya + 1e-12) + xa:
            ins = not ins
    return ins


print("     " + "".join("%-5d" % x for x in range(int(x0), int(x1), 5)))
for y in range(int(y1), int(y0) - 1, -1):
    j = int(round(y - d["y0"]))
    row = ""
    for x in range(int(x0), int(x1)):
        i = int(round(x - d["x0"]))
        z = S[j, i] - (G[j, i] if mode == "rel" else 0)
        ch = " " if (S[j, i] - G[j, i]) < 2.5 else "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[max(0, min(35, int(z / (1 if mode=='rel' else 1)) - (0 if mode=='rel' else 0)))]
        if mode == "abs":
            ch = " " if (S[j, i] - G[j, i]) < 2.5 else "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[max(0, min(35, int(z) - 5))]
        if pip(x + 0.0, y + 0.0, fp):
            ch = ch.lower() if ch.isalpha() else (ch if ch != " " else ".")
        row += ch
    print("%5d %s" % (y, row))
