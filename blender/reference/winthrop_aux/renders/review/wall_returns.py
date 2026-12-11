# Review: raw lidar returns near each wall (grid G, TH 4.5). Read-only; python only.
import json, math
import numpy as np
d = json.load(open('blender/reference/winthrop_aux/ref.json'))
p = np.array(d['points'], float).reshape(-1, 3)
c, s = math.cos(math.radians(4.5)), math.sin(math.radians(4.5))
u = p[:, 0] * c + p[:, 1] * s; v = -p[:, 0] * s + p[:, 1] * c; z = p[:, 2]
WW, WN, WE = -165.40, 90.00, -153.65
def vd(uu): return 80.90 + 0.59 * (uu - WE)
# wall-face returns: z 1.6..6.8, within 1 m of each wall line, outside or on it
print("W wall face (u within -166.4..-164.9, v 75..89.5, z 1.6..6.8):")
m = (u > -166.4) & (u < -164.9) & (v > 75) & (v < 89.5) & (z > 1.6) & (z < 6.8)
if m.sum(): print("  n", m.sum(), "u pcts", np.percentile(u[m], [5, 25, 50, 75, 95]).round(2), "z", np.percentile(z[m], [5, 50, 95]).round(2))
print("N wall face (v 89.5..91.0, u -165..-154, z 1.6..6.8):")
m = (v > 89.5) & (v < 91.0) & (u > -165) & (u < -154) & (z > 1.6) & (z < 6.8)
if m.sum(): print("  n", m.sum(), "v pcts", np.percentile(v[m], [5, 25, 50, 75, 95]).round(2), "z", np.percentile(z[m], [5, 50, 95]).round(2))
print("E wall face (u -154.2..-152.6, v 81..89.5, z 1.6..6.8):")
m = (u > -154.2) & (u < -152.6) & (v > 81) & (v < 89.5) & (z > 1.6) & (z < 6.8)
if m.sum(): print("  n", m.sum(), "u pcts", np.percentile(u[m], [5, 25, 50, 75, 95]).round(2), "z", np.percentile(z[m], [5, 50, 95]).round(2))
# roof-level occupancy (z 6.6..7.8) in 0.5 m cells: compare to plan
print("roof-level returns outside the plan (z 6.6..7.8, within 3 m):")
roof = (z > 6.6) & (z < 7.8)
inside = (u >= WW) & (u <= WE) & (v <= WN) & (v >= vd(u))
near = (u > WW - 3) & (u < WE + 3) & (v < WN + 3) & (v > vd(u) - 3)
out = roof & near & ~inside
def dist(uu, vv):
    dw = WW - uu; de = uu - WE; dn = vv - WN
    dd = (vd(uu) - vv) / math.sqrt(1 + 0.59 ** 2)
    return max(dw, de, dn, dd)
ds = np.array([dist(a, b) for a, b in zip(u[out], v[out])])
print("  n", out.sum(), "beyond 0.3", (ds > 0.3).sum(), "beyond 0.6", (ds > 0.6).sum())
for a, b, zz, dd in sorted(zip(u[out], v[out], z[out], ds), key=lambda t: -t[3])[:15]:
    print(f"   u {a:7.2f} v {b:6.2f} z {zz:5.2f} d {dd:4.2f}")
# inside-plan returns not at roof level (above 7.8): antenna, trees
hi = inside & (z > 7.8)
print("inside, z > 7.8:", hi.sum())
for a, b, zz in sorted(zip(u[hi], v[hi], z[hi]), key=lambda t: -t[2])[:20]:
    print(f"   u {a:7.2f} v {b:6.2f} z {zz:5.2f}")
# roof surface heights by region
ins = inside & (z > 6.4) & (z < 7.8)
for name, mm in [("S half (v<83)", ins & (v < 83) & (u > WW + 0.6) & (u < WE - 0.6)), ("N half (v>85)", ins & (v > 85) & (v < WN - 0.6) & (u > WW + 0.6) & (u < WE - 0.6))]:
    if mm.sum(): print(name, mm.sum(), np.percentile(z[mm], [5, 50, 95]).round(2))
# diagonal edge: per 1 m u strip, min v of roof-level returns
print("diagonal edge (min v of z 6.6..7.8 returns, inside u range):")
for u0 in np.arange(-165.5, -153.5, 1.0):
    mm = roof & (u >= u0) & (u < u0 + 1) & (v > 70) & (v < 85)
    if mm.sum(): print(f"  u {u0+0.5:7.2f} vmin {v[mm].min():6.2f}  model {vd(u0+0.5):6.2f}  n {mm.sum()}")
