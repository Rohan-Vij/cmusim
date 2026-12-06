"""Robust roof-plane fits and edge profiles on the lidar points, plan frame TH 18.5 (the Carnegie Institute grid,
same as carnegie_museum_of_art / carnegie_natural_history). Run from pipeline/. Analysis only (numbers -> massing.py)."""
import json, math
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
TH = math.radians(18.5); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]

def sel(u0, u1, v0, v1, zmin=-1e9, zmax=1e9):
    return (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Z > zmin) & (Z < zmax)

def fit(name, m, var):
    x = U[m] if var == "u" else V[m]; z = Z[m]
    A = np.c_[np.ones_like(x), x]
    for _ in range(5):
        c, *_ = np.linalg.lstsq(A, z, rcond=None); res = z - A @ c
        k = np.abs(res) < max(3 * np.median(np.abs(res)), 0.05); A, z, x = A[k], z[k], x[k]
    res = z - A @ c
    print(f"{name:26s} n={len(z):6d} z = {c[0]:9.3f} {c[1]:+.4f}*{var}  med|r|={np.median(np.abs(res)):.3f}")
    return c

def meet(a, b):
    x = (b[0] - a[0]) / (a[1] - b[1]); return x, a[0] + a[1] * x

def flat(name, m):
    if m.sum() == 0: print(name, "no points"); return
    z = Z[m]; print(f"{name:26s} n={len(z):6d} med={np.median(z):.2f} p10={np.percentile(z,10):.2f} p90={np.percentile(z,90):.2f} max={z.max():.2f}")

def hist(lab, axis, a0, a1, m):
    x = U[m] if axis == "u" else V[m]
    h, e = np.histogram(x, bins=np.arange(a0, a1 + 0.01, 0.25))
    print(f"{lab:22s}", " ".join(f"{a:.2f}:{b}" for a, b in zip(e[:-1], h)))

aw = fit("aud W slope", sel(-517.5, -506, -60, -28), "u")
ae = fit("aud E slope", sel(-496, -484, -60, -28), "u")
print("  aud ridge u,z", meet(aw, ae))
mw = fit("monitor W slope", sel(-503.8, -501.0, -60, -28), "u")
me = fit("monitor E slope", sel(-500.0, -497.2, -60, -28), "u")
print("  mon ridge u,z", meet(mw, me))
fn = fit("foyer N slope", sel(-510, -492, -15, -8, 24.6), "v")
fs = fit("foyer S slope", sel(-510, -492, -24, -17, 24.6), "v")
print("  foyer ridge v,z", meet(fn, fs))
fw = fit("foyer W hip", sel(-520.5, -513, -21, -11, 24.6), "u")
fe = fit("foyer E step?", sel(-491, -487, -21, -11, 24.6), "u")
nn = fit("NH range N slope", sel(-486, -481, -15, -8, 24.6), "v")
ns = fit("NH range S slope", sel(-486, -481, -24, -17, 24.6), "v")
print("  NH ridge v,z", meet(nn, ns))
pn = fit("pav hip N", sel(-508, -492, -2.5, 0.8, 24.6), "v")
ps = fit("pav hip S", sel(-508, -492, -6.2, -3.6, 24.6), "v")
print("  pav ridge v,z", meet(pn, ps))
pw = fit("pav hip W", sel(-512.8, -509.5, -5, 0, 24.6), "u")
pe = fit("pav hip E", sel(-491, -488, -5, 0, 24.6), "u")
flat("pav front flat", sel(-507, -495, 2, 9, 19, 21.5))
flat("statue W", sel(-511.5, -507, 2.5, 8, 21.5))
flat("statue E", sel(-495, -490, 2.5, 8, 21.5))
flat("foyer W ledge", sel(-523.8, -521.8, -24, -7, 18))
flat("foyer N ledge W", sel(-522, -515.5, -5.5, -4.5, 18))
flat("range N ledge E", sel(-486, -480, -5.5, -4.5, 18))
flat("valley v-7", sel(-512, -490, -7.4, -6.6, 22))
flat("foyer S attic", sel(-518, -506, -25.5, -24.5, 22))
flat("aud W eave", sel(-519.5, -518.8, -60, -28))
flat("aud E eave", sel(-483.6, -483.0, -60, -28))
flat("E strip -482.5..-479.5", sel(-482.5, -479.5, -60, -28))
hist("aud W edge", "u", -521, -517, sel(-521, -517, -60, -28, 10))
hist("aud E edge", "u", -486, -478, sel(-486, -478, -60, -28, 10))
hist("pav front", "v", 8, 11, sel(-506, -496, 8, 11, 15))
hist("pav2 N (W corner)", "v", 0, 4, sel(-515.4, -513, 0, 4, 15))
hist("foyer N (W)", "v", -7, -3, sel(-523, -516, -7, -3, 15))
hist("range N (E)", "v", -7, -3, sel(-486, -481, -7, -3, 15))
hist("foyer S (W)", "v", -29, -24, sel(-523.5, -520, -29, -24, 15))
hist("pav W", "u", -514, -511, sel(-514, -511, 3, 8, 15))
hist("pav E", "u", -490, -487, sel(-490, -487, 3, 8, 15))
hist("pav2 W", "u", -517, -513, sel(-517, -513, -3, 1, 15))
hist("pav2 E", "u", -489, -485, sel(-489, -485, -3, 1, 15))
hist("foyer W", "u", -526, -522, sel(-526, -522, -22, -8, 15))
