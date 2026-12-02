"""Alumni Hall edge fits (uv run python from pipeline/): point extents per band in grid G (TH 18.45)."""
import json, math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
P = np.load(R / "src/_pts.npy")
TH = math.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 18.45); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def ext(name, axis, a0, a1, b0, b1, z0, z1, q=(1, 99)):
    """extent along `axis` of points within band [a0,a1] on the other axis and window b0..b1 on this axis"""
    A, B = (U, V) if axis == "u" else (V, U)
    m = (B >= a0) & (B <= a1) & (A >= b0) & (A <= b1) & (Z > z0) & (Z < z1)
    if m.sum() < 3: print(name, "none"); return
    lo, hi = np.percentile(A[m], q)
    print(f"{name:28s} n={m.sum():4d} {axis} lo {A[m].min():8.2f} ({lo:8.2f})  hi {A[m].max():8.2f} ({hi:8.2f})")
# main block, roof points 4.8-6 (parapet + roof), sliced along v
for v0 in range(87, 127, 5):
    ext(f"main u @v{v0}-{v0+5}", "u", v0, v0 + 5, -60, -22, 4.8, 6.0)
for u0 in range(-54, -28, 5):
    ext(f"main v @u{u0}-{u0+5}", "v", u0, u0 + 5, 80, 129, 4.8, 6.0)
# annex tiers (roof 0.8-1.4)
ext("annexA u (v127.5-132.5)", "u", 127.5, 132.5, -58, -26, 0.8, 1.4)
ext("annexA-east v (u -32..-30.5)", "v", -32, -30.5, 126, 140, 0.8, 1.4)
ext("annexA-west v (u -53..-51.8)", "v", -53, -51.8, 126, 140, 0.8, 1.4)
ext("annexB u (v134-136)", "u", 134, 136, -58, -26, 0.8, 1.4)
ext("annexB-east v (u -36..-33.5)", "v", -36, -33.5, 126, 140, 0.8, 1.4)
ext("annexB-west v (u -50..-47.5)", "v", -50, -47.5, 126, 140, 0.8, 1.4)
ext("annexC u (v137-138.5)", "u", 137, 138.5, -58, -26, 0.8, 1.4)
ext("annexC north v (u -45..-38)", "v", -45, -38, 126, 142, 0.8, 1.4)
ext("low thing (z -1.6..-1)", "u", 136, 141, -45, -30, -1.7, -1.0)
ext("low thing v", "v", -38, -34, 130, 145, -1.7, -1.0)
ext("east ledge v132-134", "u", 132, 134, -32, -22, -2, 3)
