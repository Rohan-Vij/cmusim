"""Lidar return density along a wall (u) in window-zone heights vs spandrel-zone heights: finds piers / bays.
    python wall_upattern.py <N|S> <plane_v> <u0> <u1> [ustep]"""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
r = json.load(open(ROOT / "blender/reference/wean_hall/ref.json"))
P = np.array(r['points']).reshape(-1, 3); TH = math.radians(-16); C, S = math.cos(TH), math.sin(TH)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
side, pl, u0, u1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
st = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
FL = [-4.2 + 4.5 * i for i in range(8)]
m = np.abs(V - pl) < 0.8
zr = (Z - (-4.2)) % 4.5
win = m & (zr > 0.8) & (zr < 2.3) & (Z > 14.5)
spn = m & (zr > 2.9) & (zr < 4.1) & (Z > 14.5)
print("u     win  spandrel")
for a in np.arange(u0, u1, st):
    k1 = (win & (U >= a) & (U < a + st)).sum(); k2 = (spn & (U >= a) & (U < a + st)).sum()
    print(f"{a:6.1f} {k1:3d} {'#' * k1:30s} {k2:3d}")
