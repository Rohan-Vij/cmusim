"""Central Catholic: list DSM 'structure' cells (dsm-dem > 2.5) that the massing does not cover (approximate the
model footprint from verify.json is not possible, so this re-derives coverage from the massing plan rectangles in G).
Usage (uv run python): prints clusters of lidar-only cells with HAG and point roughness (trees are rough)."""
import json, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = math.radians(5.1); c, s = math.cos(TH), math.sin(TH)
ds, de = r["dsm"], r["dem"]
nx, ny = ds["nx"], ds["ny"]
DS = np.array(ds["z"]).reshape(ny, nx); DE = np.array(de["z"]).reshape(ny, nx)
# plan of the massing (u0, u1, v0, v1) + circles
R = [(-43.95, 28.2, 198.35, 218.7), (-15.6, -0.35, 196.4, 220.4), (-11.4, -4.5, 220.4, 221.75), (-46.1, -43.9, 207, 211.9),
     (28.0, 30.4, 207.3, 212.3), (10.1, 27.85, 155.2, 193.8), (15.6, 21.5, 193.5, 198.45), (10.9, 15.6, 193.5, 196.6),
     (21.5, 25.4, 193.5, 196.6), (27.55, 32.3, 183.6, 189.2), (27.55, 32.6, 189.2, 192.8), (27.55, 31.5, 157.8, 165.3)]
CIR = [(-13.4, 219.85, 2.5), (-2.5, 219.85, 2.5), (-13.4, 197.05, 2.5), (-2.5, 197.05, 2.5), (32.3, 186.4, 2.75)]
def covered(u, v):
    return any(a <= u <= b and cc <= v <= d for a, b, cc, d in R) or any(math.hypot(u - a, v - b) <= rr for a, b, rr in CIR)
fp = [tuple(p) for p in r["footprint"][0]]
def near_fp(x, y, d):
    for k in range(len(fp)):
        (ax, ay), (bx, by) = fp[k], fp[(k + 1) % len(fp)]
        dx, dy = bx - ax, by - ay
        t_ = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(ax + dx * t_ - x, ay + dy * t_ - y) < d: return True
    return False
PU = P[:, 0] * c + P[:, 1] * s; PV = -P[:, 0] * s + P[:, 1] * c
rows = []
for j in range(ny):
    for i in range(nx):
        x, y = ds["x0"] + i, ds["y0"] + j
        if DS[j, i] - DE[j, i] <= 2.5: continue
        u, v = x * c + y * s, -x * s + y * c
        if not near_fp(x, y, 6.0): continue
        near = any(covered(u + du, v + dv) for du in (-1.5, 0, 1.5) for dv in (-1.5, 0, 1.5))
        if near: continue
        m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        rough = float(np.std(P[m, 2])) if m.sum() > 2 else -1
        rows.append((round(u, 1), round(v, 1), round(DS[j, i] - DE[j, i], 1), round(rough, 2), int(m.sum())))
print(len(rows), "lidar-only cells beyond the dilated massing (approx)")
for row in sorted(rows, key=lambda t: (t[1], t[0])): print("  u %6.1f v %6.1f hag %5.1f rough %5.2f n %d" % row)
