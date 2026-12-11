"""Robust fits of the Music Building roof surfaces on the 2024 USGS 3DEP points (plan frame TH 43.8 deg,
u along the Fifth Ave front towards Bellefield Ave (NE), v towards the back (NW)).
Run from the repo root: uv run --project pipeline python blender/reference/pitt_music_building/src/fit_planes.py"""
import numpy as np
from pathlib import Path
from scipy.optimize import least_squares

U, V, Z = np.load(Path(__file__).with_name("_pts.npy")).T


def sel(u0, u1, v0, v1, z0=-1e9, z1=1e9):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    return U[m], V[m], Z[m]


def rob(fun, x0, *a):
    res = least_squares(fun, x0, loss="soft_l1", f_scale=0.1, args=a)
    rr = fun(res.x, *a)
    return res.x, np.median(np.abs(rr)), np.percentile(np.abs(rr), 95), len(rr)


def gab_u(p, u, v, z):          # ridge along v at u = uc
    h, uc, kw, ke = p
    return h - np.where(u < uc, kw * (uc - u), ke * (u - uc)) - z


def gab_v(p, u, v, z):          # ridge along u at v = vc
    h, vc, ks, kn = p
    return h - np.where(v < vc, ks * (vc - v), kn * (v - vc)) - z


def show(name, fun, x0, box):
    x, med, p95, n = rob(fun, x0, *sel(*box))
    print(f"{name:22s}", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f} n {n}")
    return x


main = show("MAIN gable (u)", gab_u, [27, -282.6, 1.2, 1.2], (-289.0, -276.0, 528.6, 532.5, 18.8, 27.1))
show("MAIN west only", gab_u, [27, -282.6, 1.2, 1.2], (-289.0, -282.0, 529.0, 533.0, 18.8, 27.1))
show("MAIN east only", gab_u, [27, -282.6, 1.2, 1.2], (-283.0, -280.5, 518.5, 533.0, 18.8, 27.1))
# hips along the main ridge line
def hip(p, u, v, z):
    a, b = p
    return a + b * v - z
for nm, box in {"HIP SE (v<524.5)": (-283.5, -281.8, 521.5, 524.6, 20, 27.1),
                "HIP NW (v>532)": (-284.5, -280.5, 532.0, 534.3, 20, 27.1)}.items():
    x, med, p95, n = rob(hip, [0, 0], *sel(*box))
    print(f"{nm:22s} a b {np.round(x, 3)}  med {med:.3f} p95 {p95:.3f} n {n}  v@27 {(27 - x[0]) / x[1]:.2f} v@18.8 {(18.8 - x[0]) / x[1]:.2f}")
show("SE front gable (u)", gab_u, [24.2, -280.6, 1.2, 1.2], (-283.4, -276.0, 518.3, 521.8, 19, 25))
show("NE cross gable (v)", gab_v, [25, 527.3, 1, 1], (-279.8, -276.3, 521.0, 533.0, 19, 25.3))
show("SW cross gable (v)", gab_v, [24.1, 526, 1, 1], (-289.0, -284.6, 523.0, 529.0, 19, 24.5))
for name, box in {"NW deck": (-289.0, -283.0, 534.2, 537.2, 22, 24), "NE-north part": (-280, -276.2, 532.5, 537.3, 19, 23),
                  "NW eave strip": (-289, -277, 537.4, 538.1, 18, 21),
                  "wing W": (-288.0, -283.0, 538.2, 545.6, 13.5, 16), "wing bump": (-282.8, -281.0, 538.2, 542.2, 16, 17.2),
                  "wing E": (-281.0, -275.8, 538.2, 541.6, 14.8, 16.2), "wing low": (-283, -279.5, 542.5, 545.6, 11.5, 13.8),
                  "stair": (-300.5, -294.5, 545.8, 549, 16.8, 18.5), "front wall": (-289, -280, 513.5, 515.6, 11, 12.5),
                  "add roof": (-304, -290, 515.5, 544.5, 16.8, 17.9)}.items():
    u, v, z = sel(*box)
    if len(z):
        print(f"{name:14s} n {len(z):5d}  p10 {np.percentile(z,10):.2f} med {np.median(z):.2f} p90 {np.percentile(z,90):.2f} max {z.max():.2f}  u {u.min():.2f}..{u.max():.2f} v {v.min():.2f}..{v.max():.2f}")
u, v, z = sel(-288.0, -283.0, 538.2, 545.6, 13.5, 16)
x, med, p95, n = rob(hip, [20, -0.2], u, v, z)
print("wing W shed z=a+b v", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f}", "z@538.2", round(x[0] + x[1] * 538.2, 2), "z@545.6", round(x[0] + x[1] * 545.6, 2))
# chimneys: tall isolated clusters
for name, box in {"ch SW slope": (-288, -284.5, 527.5, 529.5, 26.5, 28), "ch SE-W": (-289.2, -287.5, 519.5, 522.5, 24.0, 26),
                  "ch NE-S": (-277.5, -275.5, 522.5, 525.0, 24.4, 26), "ch NE-N": (-277.5, -275.5, 529.8, 532.2, 24.2, 26),
                  "ch NW-W": (-286.5, -284.0, 537.2, 539.2, 25, 27.5), "ch NW-mid": (-282.5, -280.5, 536.5, 538.2, 24.5, 26),
                  "ch NW-E": (-280.5, -278.5, 540, 541.6, 22.5, 24), "ch front": (-284, -282.0, 525.5, 527, 26.5, 27.5)}.items():
    u, v, z = sel(*box)
    if len(z):
        print(f"{name:12s} n {len(z):3d} top {np.percentile(z, 90):.2f}  u {u.min():.2f}..{u.max():.2f} v {v.min():.2f}..{v.max():.2f}")
