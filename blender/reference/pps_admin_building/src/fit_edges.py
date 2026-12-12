# Edge fitting for PPS Admin: roof points within 3 m of the OSM outline, per-slice extents, line fits per side.
# Grid G: origin O=(-445,-35), rotated TH deg CCW: u along the north (Filmore St) edge, v north.
import json, math, sys
import numpy as np
import shapely
from shapely.geometry import Polygon
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/pps_admin_building/ref.json"))
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
outer = Polygon(ref["footprint"][0])
hole = Polygon(ref["footprintHoles"][0][0])
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 5.3
OX, OY = -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
x, y, z = P.T
u = (x - OX) * c + (y - OY) * s
v = -(x - OX) * s + (y - OY) * c
near = shapely.contains_xy(outer.buffer(3.0), x, y)
roof = near & (z > 17) & (z < 31)
def fit(name, mask, along, across, sel, lo, hi, step=2.0):
    a, cc = along[mask], across[mask]
    out = []
    for q in np.arange(lo, hi, step):
        m = (a >= q) & (a < q + step)
        if m.sum() < 5: continue
        out.append((q + step / 2, sel(cc[m]), m.sum()))
    out = np.array(out)
    k, b = np.polyfit(out[:, 0], out[:, 1], 1)
    res = out[:, 1] - (k * out[:, 0] + b)
    print(name, "slope %.4f (%.2f deg) b %.2f" % (k, np.degrees(np.arctan(k)), b))
    print("   " + " ".join("%.0f:%.2f(%+.2f)" % (r[0], r[1], rr) for r, rr in zip(out, res)))
print("u-range", u[roof].min(), u[roof].max(), "v-range", v[roof].min(), v[roof].max())
fit("EAST u(v)", roof & (u > 10), v, u, lambda q: np.percentile(q, 99.5), -46, 44)
fit("NORTH v(u)", roof & (v > 25), u, v, lambda q: np.percentile(q, 99.5), -26, 26)
fit("SOUTH v(u)", roof & (v < -30), u, v, lambda q: np.percentile(q, 0.5), 0, 34)
fit("WEST u(v)", roof & (u < 0), v, u, lambda q: np.percentile(q, 0.5), -46, 44)
