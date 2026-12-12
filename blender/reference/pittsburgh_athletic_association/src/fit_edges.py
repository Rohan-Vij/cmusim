"""PAA edge fits (uv run python from pipeline/). Frame G at theta TH (deg): u along Fifth Ave (NE), v toward NW."""
import math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
P = np.load(R / "src/_pts.npy")
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 43.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]

def ext(name, axis, a0, a1, b0, b1, z0, z1, q=(1, 99)):
    A, B = (U, V) if axis == "u" else (V, U)
    m = (B >= a0) & (B <= a1) & (A >= b0) & (A <= b1) & (Z > z0) & (Z < z1)
    if m.sum() < 3: print(f"{name:34s} none"); return None
    lo, hi = np.percentile(A[m], q)
    print(f"{name:34s} n={m.sum():5d} {axis} min {A[m].min():8.2f} p{q[0]} {lo:8.2f} | p{q[1]} {hi:8.2f} max {A[m].max():8.2f}")
    return lo, hi

def angle_fit(name, mask, along):
    """PCA line angle of a point set (degrees, world)"""
    X = P[mask, :2] - P[mask, :2].mean(0)
    w, v = np.linalg.eigh(X.T @ X)
    d = v[:, 1]; a = math.degrees(math.atan2(d[1], d[0])) % 180
    print(f"{name}: n={mask.sum()} angle {a:.2f}")

# eave points (top of cornice band ~29.5-31): SE side and NW side and the two ends
for v0 in (512, 513, 514, 515):
    pass
for u0 in range(-588, -532, 6):
    ext(f"SE eave v @u{u0}..{u0+6}", "v", u0, u0 + 6, 508, 520, 28.5, 31.5)
for u0 in range(-588, -532, 6):
    ext(f"NW back v @u{u0}..{u0+6} (z>28.5)", "v", u0, u0 + 6, 538, 552, 28.5, 45)
for v0 in range(516, 545, 4):
    ext(f"SW end u @v{v0}..{v0+4}", "u", v0, v0 + 4, -596, -580, 28.5, 31.5)
for v0 in range(516, 545, 4):
    ext(f"NE end u @v{v0}..{v0+4}", "u", v0, v0 + 4, -540, -524, 28.5, 31.5)
