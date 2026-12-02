"""Edge finder: for strips across a wall, the outermost lidar points above zmin (roof returns).
uv run python ../blender/reference/morewood_etower/src/edges.py"""
import json, math
from pathlib import Path
import numpy as np
TH = -24.0
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]

def edge(axis, side, c0, c1, a0, a1, zmin=28.0, zmax=99):
    A, Cc = (U, V) if axis == "u" else (V, U)
    m = (Cc >= c0) & (Cc <= c1) & (A >= a0) & (A <= a1) & (Z >= zmin) & (Z <= zmax)
    a = A[m]
    if not len(a): return None
    return (np.percentile(a, 99.5) if side == "max" else np.percentile(a, 0.5)).round(2), int(m.sum())

specs = [
 ("bar N wall (v max)", "v", "max", 140, 187, 80, 92),
 ("bar N wall W part", "v", "max", 140, 148, 80, 92),
 ("bar N wall E part", "v", "max", 165, 187, 80, 92),
 ("bar S wall W of leg (v min)", "v", "min", 140, 146, 70, 80),
 ("bar S wall E of leg (v min)", "v", "min", 162, 187, 70, 80),
 ("bar W wall (u min)", "u", "min", 75, 87, 135, 145),
 ("bar E wall (u max)", "u", "max", 75, 87, 180, 195),
 ("leg W wall (u min)", "u", "min", 63, 73, 140, 152),
 ("leg E wall (u max)", "u", "max", 63, 73, 155, 168),
 ("leg S wall W of bump (v min)", "v", "min", 147.5, 151, 55, 70),
 ("bump S wall (v min)", "v", "min", 153, 159, 55, 70),
 ("bump W edge (u min) v60-62", "u", "min", 60, 62, 146, 158),
 ("bump E edge (u max) v60-62", "u", "max", 60, 62, 155, 168),
 ("PH S wall (v min)", "v", "min", 151, 159, 72, 88, 34),
 ("PH N wall (v max)", "v", "max", 151, 159, 72, 92, 34),
 ("PH W wall (u min)", "u", "min", 79, 86, 140, 160, 34),
 ("PH E wall (u max)", "u", "max", 79, 86, 150, 170, 34),
]
for sp in specs:
    print("%-32s" % sp[0], edge(*sp[1:]))
