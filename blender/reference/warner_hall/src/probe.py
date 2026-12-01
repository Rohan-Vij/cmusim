"""Ad-hoc lidar statistics in the building grid (u along TH=-15 deg, v along 75 deg). uv run python probe.py"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -15.0
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
for ring in r["footprint"]:
    print("osm uv", [(round(x*c+y*s,2), round(-x*s+y*c,2)) for x, y in ring])
roof = Z > 30
print("roof pts", roof.sum(), "u", np.percentile(U[roof], [0, .5, 99.5, 100]).round(2), "v", np.percentile(V[roof], [0, .5, 99.5, 100]).round(2))
# histogram of z for roof
h, e = np.histogram(Z[roof], bins=np.arange(30, 46, 0.25))
for hh, ee in zip(h, e):
    if hh > 20: print("z %.2f %d" % (ee, hh))
