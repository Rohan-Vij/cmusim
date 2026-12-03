"""Welch House measurements on raw lidar in grid G (TH 29.0; u along the bar, ENE; v across, larger = NNW).
python src/measure.py   (prints the numbers quoted in massing.py / NOTES.md)"""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = 29.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]


def hist(a, lo, hi, st=0.1):
    h, e = np.histogram(a, np.arange(lo, hi + st / 2, st))
    return " ".join("%.1f:%d" % (e[i], h[i]) for i in range(len(h)) if h[i] >= 3)


print("== orientation (per-2 m wall-face medians vs u; slope 0 = frame aligned)")
for nm, lo, hi in (("N wall", -617.3, -616.4), ("S wall", -627.1, -626.3)):
    us, vs = [], []
    for u in np.arange(221.5, 256.5, 2):
        k = (U > u) & (U < u + 2) & (V > lo) & (V < hi) & (Z > 28.8) & (Z < 35.8)
        if k.sum() >= 4: us.append(u + 1); vs.append(np.median(V[k]))
    a, b = np.polyfit(us, vs, 1)
    print("  %s slope %+.5f (%.2f deg)" % (nm, a, math.degrees(math.atan(a))))

print("== wall faces (0.1 m histograms of returns under the eaves, z 28.8-35.8)")
k = (U > 222) & (U < 255) & (V > -619) & (V < -615) & (Z > 28.8) & (Z < 35.8)
print("  N:", hist(V[k], -619, -615))
k = (U > 222) & (U < 255) & (V > -628) & (V < -624.5) & (Z > 28.8) & (Z < 35.8) & ~((U > 236) & (U < 241.8))
print("  S (chimney excluded):", hist(V[k], -628, -624.5))
k = (V > -625.5) & (V < -618) & (U > 218) & (U < 224) & (Z > 28.8) & (Z < 36.5)
print("  W:", hist(U[k], 218, 224))
k = (V > -625.5) & (V < -618) & (U > 254) & (U < 260) & (Z > 28.8) & (Z < 36.5)
print("  E:", hist(U[k], 254, 260))

print("== eave / rake extremes (3rd-extreme per 1 m strip, roof returns z > 36.3)")
def strips(axis, lo, hi, a0, a1, side, excl=None):
    A, B = (U, V) if axis == "u" else (V, U)
    out = []
    for t in np.arange(lo, hi, 1.0):
        k = (A > t) & (A < t + 1) & (B > a0) & (B < a1) & (Z > 36.3) & (Z < 40.5)
        if excl is not None: k &= ~excl
        if k.sum() < 3: continue
        b = np.sort(B[k]); out.append(b[2] if side == "lo" else b[-3])
    return np.array(out)
tree_s = ((U > 225.8) & (U < 245.8)) | (U > 251.8)                      # S eave strips under tree crowns
for nm, arr in (("N eave", strips("u", 221, 257, -621, -614, "hi")),
                ("S eave", strips("u", 221, 257, -633, -622, "lo", excl=tree_s)),
                ("W rake", strips("v", -627, -616, 215, 230, "lo")),
                ("E rake", strips("v", -627, -616, 250, 262, "hi"))):
    print("  %s median %.2f  (min %.2f max %.2f, n %d)" % (nm, np.median(arr), arr.min(), arr.max(), len(arr)))

print("== roof planes")
chim = (U > 236.0) & (U < 241.9) & (V < -624.6)
vents = (V < -622.4) & (V > -624.4) & ((np.abs(U - 230.6) < 0.9) | (np.abs(U - 236.4) < 0.9) | (np.abs(U - 242.8) < 1.1))
clean = (U > 221.4) & (U < 256.5) & ~chim & ~vents
sol = {}
for name, va, vb in (("N", -621.1, -616.1), ("S", -627.3, -622.3)):
    k = clean & (V > va) & (V < vb) & (Z > 36.4)
    A = np.c_[V[k], np.ones(k.sum())]
    x, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
    for _ in range(3):
        r = Z[k] - A @ x; kk = np.abs(r) < 0.3
        x, *_ = np.linalg.lstsq(A[kk], Z[k][kk], rcond=None)
    r = Z[k] - A @ x; kk = np.abs(r) < 0.3
    print("  %s slope %+.4f (%.1f deg) rms(inliers) %.3f n %d (%d outliers)" % (name, x[0], math.degrees(math.atan(abs(x[0]))), r[kk].std(), k.sum(), (~kk).sum()))
    sol[name] = x
N, S = sol["N"], sol["S"]
vR = (S[1] - N[1]) / (N[0] - S[0]); zR = N[0] * vR + N[1]
print("  ridge v %.3f z %.3f" % (vR, zR))
k = clean & (abs(V - vR) < 0.35)
print("  raw ridge p50/p95/p99", np.percentile(Z[k], [50, 95, 99]).round(2), " per 4 m p95:",
      " ".join("%.2f" % np.percentile(Z[k & (U > u) & (U < u + 4)], 95) for u in np.arange(221.5, 255, 4)))
sol["vR"], sol["zR"] = vR, zR
np.save(Path(__file__).with_name("_planes.npy"), np.r_[N, S, vR, zR])
