"""Alumni Hall: DEM ground along each side + wall-face lidar points (uv run python from pipeline/)."""
import json, math
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
r = json.load(open(R / "ref.json"))
P = np.load(R / "src/_pts.npy") if (R / "src/_pts.npy").exists() else np.array(r["points"]).reshape(-1, 3)
if not (R / "src/_pts.npy").exists(): np.save(R / "src/_pts.npy", P)
TH = math.radians(18.45); c, s = math.cos(TH), math.sin(TH)
E = r["dem"]; ez = np.array(E["z"]).reshape(E["ny"], E["nx"])
def g(u, v):
    x, y = u * c - v * s, u * s + v * c
    i = int((x - E["x0"]) / E["cell"]); j = int((y - E["y0"]) / E["cell"])
    return ez[j, i]
print("west side u=-56 (W):", [round(g(-56, v), 2) for v in range(86, 128, 4)])
print("east side u=-25 (E):", [round(g(-25, v), 2) for v in range(86, 128, 4)])
print("south v=84 (S):", [round(g(u, 84), 2) for u in range(-56, -26, 3)])
print("north v=140 (N):", [round(g(u, 140), 2) for u in range(-56, -26, 3)])
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
for name, m, coord in [("south wall", (U > -54) & (U < -29) & (V < 87) & (V > 83) & (Z < 4.5) & (Z > -2), V),
                       ("west wall", (V > 88) & (V < 125) & (U < -53) & (U > -58) & (Z < 4.5) & (Z > -1), U),
                       ("east wall", (V > 88) & (V < 125) & (U > -30) & (U < -25) & (Z < 4.5) & (Z > -1), U)]:
    print(name, m.sum(), np.percentile(coord[m], [5, 25, 50, 75, 95]).round(2) if m.sum() else "")
