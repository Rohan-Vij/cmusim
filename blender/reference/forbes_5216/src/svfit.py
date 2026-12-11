# Fit a Street View screenshot camera (heading, pitch, focal px, height, xy shift) to known model points, then
# intersect pixel rays with wall planes. Reference only (nothing from the imagery is saved).
#   python src/svfit.py <spec.json> <view>
# spec[view] = {"latlon": [lat, lon], "fit": [[px, py, u, v, h], ...], "probe": [[label, px, py, "u=.." | "v=.."], ...]}
import json, math, sys
import numpy as np
from scipy.optimize import least_squares
from pyproj import Transformer
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5216/"
OX, OY, TH, H0 = 670.333, -313.623, math.radians(30.82), 19.76
W_, H_ = 1536, 639
c, s = math.cos(TH), math.sin(TH)
spec = json.load(open(sys.argv[1]))[sys.argv[2]]
t = Transformer.from_crs("EPSG:4326", "+proj=tmerc +lat_0=40.4450 +lon_0=-79.9455 +k=1 +ellps=GRS80 +units=m", always_xy=True)
x0, y0 = t.transform(spec["latlon"][1], spec["latlon"][0])
ref = json.load(open(ROOT + "ref.json")); dem = ref["dem"]
def dem_at(x, y):
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]
if spec.get("camz") == "auto": spec["camz"] = dem_at(x0, y0) + 2.5
print("camz prior", spec.get("camz"))
def wG(u, v, h): return np.array([OX + u * c - v * s, OY + u * s + v * c, H0 + h])
def toG(p): dx, dy = p[0] - OX, p[1] - OY; return dx * c + dy * s, -dx * s + dy * c, p[2] - H0
def basis(hd, pt):
    hr, pr = math.radians(hd), math.radians(pt)
    fwd = np.array([math.sin(hr) * math.cos(pr), math.cos(hr) * math.cos(pr), math.sin(pr)])
    right = np.array([math.cos(hr), -math.sin(hr), 0.0]); up = np.cross(right, fwd)
    return fwd, right, up
def proj(prm, P):
    hd, pt, f, cz, dx, dy = prm
    fwd, right, up = basis(hd, pt); cam = np.array([x0 + dx, y0 + dy, cz])
    p = P - cam; zc = p @ fwd
    return np.array([W_ / 2 + f * (p @ right) / zc, H_ / 2 - f * (p @ up) / zc])
F = spec["fit"]
def res(prm):
    r = []
    for px, py, u, v, h in F:
        q = proj(prm, wG(u, v, h))
        if px is not None: r.append(q[0] - px)
        if py is not None: r.append(q[1] - py)
    r += [prm[4] / spec.get("pos_sd", 0.5) * 10, prm[5] / spec.get("pos_sd", 0.5) * 10]   # prior: pano position (sd pos_sd m ~ 10 px)
    if 'camz' in spec: r.append((prm[3] - spec["camz"]) / 0.3 * 10)   # camera ~2.5 m over the DEM road (px-equivalent weight)
    return r
p0 = spec.get("p0", [225, 5, 1500, 21.0, 0, 0])
sol = least_squares(res, p0)
prm = sol.x
print("fit heading %.2f pitch %.2f f %.0f camZ %.2f shift %.2f %.2f  rms px %.1f" % (*prm, np.sqrt(np.mean(np.array(res(prm)[:-2]) ** 2))))
for px, py, u, v, h in F: print("   fit", [px, py], "->", [round(q) for q in proj(prm, wG(u, v, h))])
hd, pt, f, cz, dx, dy = prm
fwd, right, up = basis(hd, pt); cam = np.array([x0 + dx, y0 + dy, cz])
print("camera G", [round(q, 2) for q in toG(cam)])
for lab, px, py, pl in spec.get("probe", []):
    d = fwd + ((px - W_ / 2) / f) * right - ((py - H_ / 2) / f) * up
    k, val = pl.split("="); val = float(val)
    a, b = toG(cam), toG(cam + d)
    i = 0 if k == "u" else 1
    tt = (val - a[i]) / (b[i] - a[i])
    q = toG(cam + tt * d)
    print(f"  {lab:22s} u {q[0]:6.2f} v {q[1]:6.2f} h {q[2]:5.2f}")
