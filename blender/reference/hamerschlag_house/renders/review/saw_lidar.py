"""Review probe: lidar wall returns against the sawtooth long faces (depth behind the roof edge vs position in the tooth).
    pipeline/.venv/Scripts/python.exe -I blender/reference/hamerschlag_house/renders/review/saw_lidar.py
Edges and pitch as in src/massing.py / src/facades.py (10 teeth per face, tips counted from the N end)."""
import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/hamerschlag_house/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
TH = math.radians(29.4); C, S = math.cos(TH), math.sin(TH)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C; z = P[:, 2]
# (name, N end (u,v), S end (u,v), outward sign in u)
FACES = [("W wing W face", (265.22, -613.38), (265.07, -649.00), -1),
         ("W wing court face", (280.05, -612.98), (279.77, -650.20), +1),
         ("E wing court face", (290.94, -613.84), (290.71, -650.80), -1),
         ("E wing E face", (305.78, -613.60), (305.46, -644.00), +1)]
inlink = (u > 279.5) & (u < 291.2) & (v < -624) & (v > -639.5) & (z < 34.4)
for name, (un, vn), (us, vs), sg in FACES:
    L = math.hypot(un - us, vn - vs); p = L / 10
    t = (vn - v) / (vn - vs)                       # 0 at N end, 1 at S end
    eu = un + t * (us - un)
    d = (eu - u) * sg                              # depth behind the edge (+ = inside)
    m = (t > 0.02) & (t < 0.98) & (d > -0.3) & (d < 2.2) & (z > 29.8) & (z < 37.9) & ~inlink
    s = t[m] * L; ph = s % p; dd = d[m]
    print(f"{name}: {m.sum()} pts, pitch {p:.2f}")
    for b in np.arange(0, p - 1e-6, p / 6):
        k = (ph >= b) & (ph < b + p / 6)
        if k.sum() >= 3:
            print(f"   s mod p {b:4.2f}-{b + p / 6:4.2f}: n {k.sum():3d}  depth p10 {np.percentile(dd[k], 10):5.2f}  p50 {np.percentile(dd[k], 50):5.2f}  p90 {np.percentile(dd[k], 90):5.2f}")

# ---- fit a sawtooth to each face: depth = off + D * ramp, ramp = frac((s - s0) / p) ("recedes going S", tip at the
# N end of each panel, step faces N: the facade pass's assumption) or 1 - frac(...) ("recedes going N", step faces S).
# Pitch from facades.py: n = round(L / 3.56). Robust (median abs) residual over a grid of s0, D, off.
print("\nSAWTOOTH FIT (pitch from facades.py; s0 = tip offset from the N end, mod pitch)")
for name, (un, vn), (us, vs), sg in FACES:
    L = math.hypot(un - us, vn - vs); n = max(1, round(L / 3.56)); p = L / n
    t = (vn - v) / (vn - vs); eu = un + t * (us - un); d = (eu - u) * sg
    m = (t > 0.02) & (t < 0.98) & (d > -0.3) & (d < 2.2) & (z > 29.8) & (z < 37.9) & ~inlink
    s = t[m] * L; dd = d[m]
    best = {}
    for orient in ("recede-S (steps face N)", "recede-N (steps face S)"):
        bb = (9e9, None)
        for s0 in np.arange(0, p, 0.1):
            f = ((s - s0) / p) % 1.0
            ramp = f if orient.startswith("recede-S") else 1 - f
            for D in np.arange(0.4, 2.01, 0.05):
                res = dd - D * ramp
                off = np.median(res)
                e = np.median(np.abs(res - off))
                if e < bb[0]: bb = (e, (round(s0, 2), round(D, 2), round(off, 2)))
        best[orient] = bb
    print(f"{name}: n {m.sum()}, {n} teeth, pitch {p:.2f}")
    for k, (e, prm) in best.items():
        print(f"   {k}: MAD {e:.3f}  s0 {prm[0]}  depth D {prm[1]}  tip offset {prm[2]} (behind the roof edge)")

# ---- end walls: depth of wall returns behind the roof edge (facades.py puts the brick 0.10 m PROUD of it)
print("\nEND WALLS (depth behind the roof edge, + = inside; brick skin in the model at -0.10)")
ENDS = [("W wing N face", (278.62, -608.92), (265.22, -613.38)), ("E wing N face", (305.78, -613.60), (292.53, -609.02)),
        ("W wing S edge", (267.20, -654.30), (279.77, -650.20)), ("E wing S edge", (290.71, -650.80), (299.60, -653.30))]
for name, a, b in ENDS:                 # CCW ring order a -> b, outward = right of a->b
    ax, ay = a; bx, by = b; L = math.hypot(bx - ax, by - ay); tx, ty = (bx - ax) / L, (by - ay) / L
    nx, ny = ty, -tx
    al = (u - ax) * tx + (v - ay) * ty; dep = -((u - ax) * nx + (v - ay) * ny)
    m = (al > 0.8) & (al < L - 0.8) & (dep > -1.0) & (dep < 2.0) & (z > 29.8) & (z < 37.9)
    if m.sum() >= 3:
        print(f"   {name}: n {m.sum()}  depth p10 {np.percentile(dep[m], 10):5.2f}  p50 {np.percentile(dep[m], 50):5.2f}  p90 {np.percentile(dep[m], 90):5.2f}")
    else:
        print(f"   {name}: n {m.sum()}")
