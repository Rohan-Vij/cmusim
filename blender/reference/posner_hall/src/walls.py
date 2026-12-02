"""Wall-return histograms across each edge (TH=-15.8 grid). uv run python walls.py"""
import numpy as np, math
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = -15.8; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0]*c + P[:, 1]*s; V = -P[:, 0]*s + P[:, 1]*c; Z = P[:, 2]
def hist(name, along, a0, a1, across, b0, b1, z0, z1, bin=0.25):
    m = (along >= a0) & (along <= a1) & (across >= b0) & (across <= b1) & (Z >= z0) & (Z <= z1)
    h, e = np.histogram(across[m], bins=np.arange(b0, b1 + bin, bin))
    print(f"--- {name} n={m.sum()}")
    print("   " + " ".join(f"{ee:.2f}:{hh}" for hh, ee in zip(h, e) if hh))
for (v0, v1) in [(-300, -288), (-330, -315), (-345, -335), (-358, -348)]:
    hist(f"W v{v0}..{v1} z20-33", V, v0, v1, U, 367, 376, 20, 33.2)
    hist(f"W v{v0}..{v1} z34.5-37.3", V, v0, v1, U, 367, 376, 34.5, 37.3)
    hist(f"E v{v0}..{v1} z18-33", V, v0, v1, U, 395, 405, 18, 33.2)
    hist(f"E v{v0}..{v1} z34.5-37.3", V, v0, v1, U, 395, 405, 34.5, 37.3)
for (u0, u1) in [(373, 382), (383, 391), (392, 399)]:
    hist(f"N u{u0}..{u1} z18-33", U, u0, u1, V, -290, -278, 18, 33.2)
    hist(f"N u{u0}..{u1} z34.5-37.3", U, u0, u1, V, -290, -278, 34.5, 37.3)
    hist(f"S u{u0}..{u1} z25-37.3", U, u0, u1, V, -364, -352, 25, 37.3)
