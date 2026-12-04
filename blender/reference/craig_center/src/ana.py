# Lidar analysis helpers for Craig Center, in grid G (TH 5.05 deg, the S Craig St grid). Import and call:
#   cd blender/reference/craig_center/src && python -c "from ana import *; zs(...); edge(...); grid(...)"
# u = x cos + y sin (east, away from Craig St), v = -x sin + y cos (north, toward Winthrop St).
# _pts.npy is the ref.json point cloud (regenerate: np.array(ref["points"]).reshape(-1, 3)).
import math
import os
import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
_npy = os.path.join(_here, "_pts.npy")
if not os.path.exists(_npy):
    import json
    _r = json.load(open(os.path.join(_here, "..", "ref.json")))
    np.save(_npy, np.array(_r["points"]).reshape(-1, 3))
P = np.load(_npy)
TH = 5.05
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]


def toG(x, y):
    return x * c + y * s, -x * s + y * c


def toW(u, v):
    return u * c - v * s, u * s + v * c


def zs(u0, u1, v0, v1, zlo=-99, zhi=999, label=""):
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Z >= zlo) & (Z < zhi)
    r = np.round(np.percentile(Z[m], [5, 25, 50, 75, 95, 100]), 2) if m.sum() else ""
    print(label, "n", m.sum(), "p5/25/50/75/95/max", r)


def edge(ax, side, a0, a1, zlo, zhi, lo, hi, step=1.0, show=False, label=""):
    A, B = (U, V) if ax == "u" else (V, U)
    m = (B >= a0) & (B < a1) & (Z >= zlo) & (Z < zhi) & (A >= lo) & (A < hi)
    vals = []
    for b in np.arange(a0, a1, step):
        mm = m & (B >= b) & (B < b + step)
        if mm.sum():
            vals.append((b, A[mm].min() if side == "min" else A[mm].max()))
    vals = np.array(vals)
    if len(vals):
        print(label, "n", len(vals), "p10/50/90", np.round(np.percentile(vals[:, 1], [10, 50, 90]), 2))
        if show:
            print("   " + " ".join(f"{b:.1f}:{a:.2f}" for b, a in vals))
    else:
        print(label, "none")
    return vals


def grid(u0, u1, v0, v1, cell, base, step, agg="max"):
    codes = "0123456789abcdefghijklmnopqrstuvwxyz"
    nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    G = np.full((nv, nu), np.nan)
    I = ((U[m] - u0) / cell).astype(int)
    J = ((V[m] - v0) / cell).astype(int)
    for i, j, h in zip(I, J, Z[m]):
        if np.isnan(G[j, i]) or (h > G[j, i] if agg == "max" else h < G[j, i]):
            G[j, i] = h
    hdr = "".join(str(int(abs(u0 + i * cell)) % 10) for i in range(nu))
    print("        " + hdr)
    for j in range(nv - 1, -1, -1):
        row = ""
        for x in G[j]:
            row += " " if np.isnan(x) else ("." if x < base else codes[min(35, int((x - base) / step))])
        print(f"{v0 + j * cell:7.1f} {row}")
    print("u from", u0, "cell", cell, "base", base, "step", step)
