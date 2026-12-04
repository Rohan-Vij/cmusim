# Lidar analysis helpers for Residence on Fifth, in grid G (TH 5.5 deg). Import and call from one process:
#   python -c "from ana import *; zs(-90,-77,213,219,26,31); edge('u','min',213,219,26,31,-95,-80)"
import math
import numpy as np

P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/residence_on_fifth/src/_pts.npy")
TH = 5.5
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]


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


def grid(u0, u1, v0, v1, cell, base, step):
    codes = "0123456789abcdefghijklmnopqrstuvwxyz"
    nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    G = np.full((nv, nu), np.nan)
    I = ((U[m] - u0) / cell).astype(int)
    J = ((V[m] - v0) / cell).astype(int)
    for i, j, h in zip(I, J, Z[m]):
        if np.isnan(G[j, i]) or h > G[j, i]:
            G[j, i] = h
    for j in range(nv - 1, -1, -1):
        row = ""
        for x in G[j]:
            row += " " if np.isnan(x) else ("." if x < base else codes[min(35, int((x - base) / step))])
        print(f"{v0 + j * cell:7.1f} {row}")
    print("u from", u0, "cell", cell)
