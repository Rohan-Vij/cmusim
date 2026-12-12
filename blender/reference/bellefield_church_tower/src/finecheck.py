"""Point-level check of the massing top against the raw lidar (analysis helper; finer than verify's 1 m DSM)."""
import re
from pathlib import Path
import numpy as np
src = Path(__file__).with_name("massing.py").read_text()
U0, U1, V0, V1 = map(float, re.search(r"^U0, U1, V0, V1 = ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)", src, re.M).groups())
PW = float(re.search(r"^PARAPET_W = ([\d.]+)", src, re.M).group(1))
cu, cv, r = map(float, re.search(r"cu=([-\d.]+), cv=([-\d.]+), r=([\d.]+)", src).groups())
P = np.load(Path(__file__).with_name("_pts.npy"))
th = np.radians(20)
u = (P[:, 0] + 539.4) * np.cos(th) + (P[:, 1] - 203.0) * np.sin(th)
v = -(P[:, 0] + 539.4) * np.sin(th) + (P[:, 1] - 203.0) * np.cos(th)
z = P[:, 2]
reg = (u > -4.5) & (u < 4.0) & (v > -5.0) & (v < 3.4) & (z > 40.0) & ~((u > 3.4) & (v > 2.6))
u, v, z = u[reg], v[reg], z[reg]
ins = (u >= U0) & (u <= U1) & (v >= V0) & (v <= V1)
tur = np.hypot(u - cu, v - cv) <= r
rim = ins & ~((u > U0 + PW) & (u < U1 - PW) & (v > V0 + PW) & (v < V1 - PW))
top = np.where(tur, 46.13, np.where(rim, 43.63, np.where(ins, 42.83, np.nan)))
out = np.isnan(top)
print(f"points > 40 m near tower: {len(z)}; outside model {out.sum()}")
for a, b, c in zip(u[out], v[out], z[out]):
    print(f"   outside u {a:5.2f} v {b:5.2f} z {c:.2f}")
res = z[~out] - top[~out]
for name, m in (("turret", tur[~out]), ("rim", (rim & ~tur)[~out]), ("deck", (ins & ~rim & ~tur)[~out])):
    rr = res[m]
    print(f"{name:6s} n {len(rr):4d}  residual (lidar - model) median {np.median(rr):+.2f}  p5 {np.percentile(rr,5):+.2f}  p95 {np.percentile(rr,95):+.2f}")
