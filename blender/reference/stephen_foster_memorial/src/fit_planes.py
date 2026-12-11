"""Robust fits of the Stephen Foster Memorial roof surfaces on the 2024 USGS 3DEP points (plan frame TH 14 deg).
Run from pipeline/:  uv run python ../blender/reference/stephen_foster_memorial/src/fit_planes.py"""
import json, math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
TH = math.radians(14); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]


def sel(u0, u1, v0, v1, z0=-1e9, z1=1e9):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    return U[m], V[m], Z[m]


def rob(fun, x0, *a):
    res = least_squares(fun, x0, loss="soft_l1", f_scale=0.1, args=a)
    rr = fun(res.x, *a)
    return res.x, np.median(np.abs(rr)), np.percentile(np.abs(rr), 95), len(rr)


# auditorium cross gable: z = max(h - ku|u-uc|, h - kv|v-vc|)
u, v, z = sel(-635.0, -617.5, 11.0, 29.0, 20.0)
def aud(p, u, v, z):
    h, uc, vc, kw, ke, ks, kn = p
    du = np.where(u < uc, kw * (uc - u), ke * (u - uc))
    dv = np.where(v < vc, ks * (vc - v), kn * (v - vc))
    return np.maximum(h - du, h - dv) - z
x, med, p95, n = rob(aud, [24.0, -626.3, 19.5, 0.2, 0.2, 0.2, 0.2], u, v, z)
print("AUD cross gable h uc vc kw ke ks kn", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f} n {n}")

# north block: gable along v, ridge uc, eaves; north hip below v > vh
u, v, z = sel(-635.0, -618.3, 31.0, 37.0, 17.0)
def gab(p, u, v, z):
    h, uc, kw, ke = p
    return h - np.where(u < uc, kw * (uc - u), ke * (u - uc)) - z
x, med, p95, n = rob(gab, [20.6, -627, 0.25, 0.25], u, v, z)
print("NORTH gable h uc kw ke", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f} n {n}")
u, v, z = sel(-630.0, -624.0, 36.0, 41.0, 17.0)
def hipn(p, u, v, z):
    a, b = p
    return np.minimum(a + b * v, 20.6) - z
x, med, p95, n = rob(hipn, [40, -0.5], u, v, z)
print("NORTH hip z = a + b v", np.round(x, 3), f"v at 20.55: {(20.55 - x[0]) / x[1]:.2f}", f"med {med:.3f} p95 {p95:.3f} n {n}")

# lobby: low gable along v
u, v, z = sel(-632.5, -617.5, 1.5, 8.0, 8.0, 10.0)
x, med, p95, n = rob(gab, [9.1, -625, 0.05, 0.05], u, v, z)
print("LOBBY gable h uc kw ke", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f} n {n}")

# shrine: cone on a circle
u, v, z = sel(-654.0, -640.0, 11.0, 25.5, 12.5, 16.5)
def cone(p, u, v, z):
    uc, vc, h, k = p
    return h - k * np.hypot(u - uc, v - vc) - z
x, med, p95, n = rob(cone, [-647.3, 18, 15.6, 0.3], u, v, z)
print("SHRINE cone uc vc h k", np.round(x, 3), f"med {med:.3f} p95 {p95:.3f} n {n}")
uc, vc = x[0], x[1]
rr = np.hypot(u - uc, v - vc); ang = np.degrees(np.arctan2(v - vc, u - uc))
for a0 in range(-180, 180, 30):
    m = (ang >= a0) & (ang < a0 + 30)
    if m.sum(): print(f"   sector {a0:4d}: r max {rr[m].max():.2f}  p98 {np.percentile(rr[m], 98):.2f}  n {m.sum()}")

# connector, east annex, north porch levels
for name, box in {"WEST_LINK": (-641.5, -636.8, 13, 25.5, 5.5, 9), "EAST_ANNEX": (-614.5, -611, 13, 18.3, 7, 10),
                  "NORTH_PORCH": (-631, -624, 41.8, 44, 6, 9.5), "LOBBY_E": (-618, -615.2, 1.5, 3.3, 6.5, 8.5),
                  "LOBBY_GABLE": (-630, -623.5, -0.5, 1.2, 8.5, 11), "LOBBY_SW": (-633.5, -630.5, -0.5, 1.5, 6.5, 8.5),
                  "LOBBY_SE": (-622.5, -618, -0.5, 1.2, 6, 8.5), "EAST_WALL": (-617, -603, 30.5, 33.5, 4.5, 7)}.items():
    u, v, z = sel(*box)
    if len(z): print(f"{name:12s} n {len(z):5d}  p10 {np.percentile(z,10):.2f} med {np.median(z):.2f} p90 {np.percentile(z,90):.2f} max {z.max():.2f}  u {u.min():.1f}..{u.max():.1f} v {v.min():.1f}..{v.max():.1f}")
