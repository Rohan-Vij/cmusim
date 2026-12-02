"""Lidar return density on a wall plane vs height (glass returns few points): finds the window rows.
    python wall_density.py <side N|S|E|W> <plane_v_or_u> <a0> <a1> [halfwidth] [zstep]"""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
r = json.load(open(ROOT / "blender/reference/wean_hall/ref.json"))
P = np.array(r['points']).reshape(-1, 3); TH = math.radians(-16); C, S = math.cos(TH), math.sin(TH)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
side, pl, a0, a1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
hw = float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
zs = float(sys.argv[6]) if len(sys.argv) > 6 else 0.25
if side in "NS":
    m = (np.abs(V - pl) < hw) & (U > a0) & (U < a1); A = U
else:
    m = (np.abs(U - pl) < hw) & (V > a0) & (V < a1); A = V
z = Z[m]; a = A[m]
print("points", m.sum())
for z0 in np.arange(np.floor(z.min()), z.max(), zs):
    k = ((z >= z0) & (z < z0 + zs)).sum()
    print(f"{z0:6.2f} {k:4d} " + "#" * int(k / 4))
