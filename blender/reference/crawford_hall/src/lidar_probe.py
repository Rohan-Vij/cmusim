"""Crawford Hall lidar probe (copied from alumni_hall; adds env OX/OY rotation origin) (uv run python from pipeline/). Raw REF points in world x/y (or grid G via TH env).
  raster x0 x1 y0 y1 res out.png zmin zmax   -> colour max-z image (north up) with OSM outline + 5 m grid
  dsm    x0 x1 y0 y1 out.png zmin zmax       -> same from the 1 m DSM (and DEM ground shown in blue where no structure)
  box x0 x1 y0 y1 [zmin [zmax]]              -> z percentiles + extents
  hist x0 x1 y0 y1 [bin]                      -> z histogram
  edges x|y c0 c1 step zlo zhi a0 a1          -> scanlines at fixed coord: first/last along other axis with zlo<z<zhi
  grid x0 x1 y0 y1 step                       -> table of max / p90 z per cell
Rotation: env TH (deg CCW from east) turns x/y into u/v grid coords (u = x cos + y sin, v = -x sin + y cos).
"""
import json, math, os, sys
from pathlib import Path
import numpy as np
TH = float(os.environ.get("TH", 0.0))
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
_npy = Path(__file__).with_name("_pts.npy")   # cache of the ref.json points
P = np.load(_npy) if _npy.exists() else np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
OX, OY = float(os.environ.get("OX", 0.0)), float(os.environ.get("OY", 0.0))   # rotation origin (world)
X = (P[:, 0] - OX) * c + (P[:, 1] - OY) * s
Y = -(P[:, 0] - OX) * s + (P[:, 1] - OY) * c
Z = P[:, 2]
def rot(x, y):
    return (x - OX) * c + (y - OY) * s, -(x - OX) * s + (y - OY) * c
a = sys.argv[1:]

def colour(t):
    # turbo-ish ramp
    t = np.clip(t, 0, 1)
    r_ = np.clip(1.5 - abs(4 * t - 3), 0, 1); g = np.clip(1.5 - abs(4 * t - 2), 0, 1); b = np.clip(1.5 - abs(4 * t - 1), 0, 1)
    return np.stack([r_, g, b], -1)

def draw(img, x0, x1, y0, y1, res, out, zmin, zmax, S=4):
    from PIL import Image, ImageDraw
    nv, nu = img.shape
    rgb = colour((img - zmin) / (zmax - zmin)); rgb[np.isnan(img)] = (0.12, 0.12, 0.12)
    im = Image.fromarray((rgb[::-1] * 255).astype(np.uint8)).resize((nu * S, nv * S), Image.NEAREST)
    d = ImageDraw.Draw(im)
    def px(x, y):
        return ((x - x0) / res * S, nv * S - (y - y0) / res * S)
    for g in range(int(x0 // 5 * 5 + 5), int(x1), 5):
        d.line([px(g, y0), px(g, y1)], fill=(60, 60, 60) if g % 10 else (110, 110, 110))
        if g % 10 == 0: d.text((px(g, y0)[0] + 2, 2), str(g), fill=(255, 255, 255))
    for g in range(int(y0 // 5 * 5 + 5), int(y1), 5):
        d.line([px(x0, g), px(x1, g)], fill=(60, 60, 60) if g % 10 else (110, 110, 110))
        if g % 10 == 0: d.text((2, px(x0, g)[1] + 2), str(g), fill=(255, 255, 255))
    for ring in r["footprint"]:
        pts = [px(*rot(*p)) for p in ring]; d.line(pts + [pts[0]], fill=(255, 255, 255), width=2)
    for n in r["neighbors"]:
        if False:
            pts = [px(*rot(*p)) for p in n["outer"]]; d.line(pts + [pts[0]], fill=(255, 0, 255), width=1)
        elif os.environ.get("NB"):
            pts = [px(*rot(*p)) for p in n["outer"]]; d.line(pts + [pts[0]], fill=(0, 255, 0), width=1)
            cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
            d.text((cx, cy), (n["name"] or n["id"])[:14], fill=(0, 0, 0))
    extra = os.environ.get("OVERLAY")
    if extra:
        for ring in json.load(open(extra)):
            pts = [px(*rot(*p)) for p in ring]; d.line(pts + [pts[0]], fill=(0, 0, 0), width=2)
    im.save(out); print("saved", out, im.size)

if a[0] == "raster":
    x0, x1, y0, y1, res = map(float, a[1:6]); out = a[6]; zmin, zmax = float(a[7]), float(a[8])
    nu, nv = int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1
    img = np.full((nv, nu), np.nan)
    m = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1) & (Z >= zmin - 0.01) & (Z <= zmax + 0.01) if os.environ.get("CLIP") else (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    iu = ((X[m] - x0) / res).astype(int); iv = ((Y[m] - y0) / res).astype(int)
    order = np.argsort(Z[m])
    img[iv[order], iu[order]] = Z[m][order]
    draw(img, x0, x1, y0, y1, res, out, zmin, zmax)
elif a[0] == "dsm":
    x0, x1, y0, y1 = map(float, a[1:5]); out = a[5]; zmin, zmax = float(a[6]), float(a[7])
    D, E = r["dsm"], r["dem"]
    nx, ny = D["nx"], D["ny"]; dz = np.array(D["z"]).reshape(ny, nx); ez = np.array(E["z"]).reshape(ny, nx)
    i0 = int((x0 - D["x0"]) / D["cell"]); i1 = int((x1 - D["x0"]) / D["cell"]); j0 = int((y0 - D["y0"]) / D["cell"]); j1 = int((y1 - D["y0"]) / D["cell"])
    img = dz[j0:j1, i0:i1].copy()
    if os.environ.get("GROUND"): img = ez[j0:j1, i0:i1].copy()
    elif os.environ.get("HAG"): img = (dz - ez)[j0:j1, i0:i1].copy()
    draw(img, D["x0"] + i0 * D["cell"], D["x0"] + i1 * D["cell"], D["y0"] + j0 * D["cell"], D["y0"] + j1 * D["cell"], D["cell"], out, zmin, zmax, S=6)
elif a[0] == "box":
    x0, x1, y0, y1 = map(float, a[1:5]); zmin = float(a[5]) if len(a) > 5 else -99; zmax = float(a[6]) if len(a) > 6 else 999
    m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (Z >= zmin) & (Z <= zmax)
    print("n", m.sum())
    if m.sum():
        print("z pct 5/25/50/75/95/max", np.percentile(Z[m], [5, 25, 50, 75, 95, 100]).round(2))
        print("x", X[m].min().round(2), X[m].max().round(2), " y", Y[m].min().round(2), Y[m].max().round(2))
elif a[0] == "hist":
    x0, x1, y0, y1 = map(float, a[1:5]); b = float(a[5]) if len(a) > 5 else 0.25
    m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    h, e = np.histogram(Z[m], bins=np.arange(Z[m].min() // b * b, Z[m].max() + b, b))
    for hh, ee in zip(h, e):
        if hh: print("%.2f %d" % (ee, hh))
elif a[0] == "edges":
    ax = a[1]; c0, c1, st, zlo, zhi, a0, a1 = map(float, a[2:9])
    A, B = (Y, X) if ax == "x" else (X, Y)
    cc = c0
    while cc <= c1 + 1e-9:
        m = (np.abs(B - cc) < st / 2) & (A >= a0) & (A <= a1) & (Z > zlo) & (Z < zhi)
        if m.sum():
            print("%s=%.1f  first %.2f last %.2f  n=%d zmed %.2f zmax %.2f" % (ax, cc, A[m].min(), A[m].max(), m.sum(), np.median(Z[m]), Z[m].max()))
        else:
            print("%s=%.1f  none" % (ax, cc))
        cc += st
elif a[0] == "grid":
    x0, x1, y0, y1, st = map(float, a[1:6])
    ys = np.arange(y1, y0 - 1e-9, -st)
    print("      " + " ".join("%6.0f" % x for x in np.arange(x0, x1, st)))
    for yy in ys:
        row = []
        for xx in np.arange(x0, x1, st):
            m = (X >= xx) & (X < xx + st) & (Y >= yy - st) & (Y < yy)
            row.append("%6.1f" % np.percentile(Z[m], 90) if m.sum() > 3 else "     .")
        print("%6.0f" % yy + " ".join(row))
if a[0] == "section":
    # section axis(u|v) c halfwidth a0 a1 zmin zmax out.png : scatter of points (along-axis, z) + DEM profile
    from PIL import Image, ImageDraw
    ax = a[1]; cc, hw, a0, a1, zmin, zmax = map(float, a[2:8]); out = a[8]
    A, B = (Y, X) if ax == "u" else (X, Y)    # section at fixed u -> along v
    m = (np.abs(B - cc) < hw) & (A >= a0) & (A <= a1) & (Z >= zmin) & (Z <= zmax)
    S = 8
    W_, H_ = int((a1 - a0) * S), int((zmax - zmin) * S)
    im = Image.new("RGB", (W_, H_), (20, 20, 20)); d = ImageDraw.Draw(im)
    for g in range(int(zmin // 5 * 5), int(zmax) + 1, 5):
        y = H_ - (g - zmin) * S; d.line([(0, y), (W_, y)], fill=(70, 70, 70)); d.text((2, y - 10), str(g), fill=(200, 200, 200))
    for g in range(int(a0 // 5 * 5), int(a1) + 1, 5):
        x = (g - a0) * S; d.line([(x, 0), (x, H_)], fill=(50, 50, 90) if g % 10 else (90, 90, 160))
        if g % 10 == 0: d.text((x + 2, H_ - 12), str(g), fill=(200, 200, 255))
    for aa, zz in zip(A[m], Z[m]):
        d.point(((aa - a0) * S, H_ - (zz - zmin) * S), fill=(255, 220, 60))
    E = r["dem"]; ez = np.array(E["z"]).reshape(E["ny"], E["nx"])
    prev = None
    for t in np.arange(a0, a1, 0.5):
        u_, v_ = (cc, t) if ax == "u" else (t, cc)
        x = OX + u_ * c - v_ * s; y = OY + u_ * s + v_ * c
        i = int(round((x - E["x0"]) / E["cell"])); j = int(round((y - E["y0"]) / E["cell"]))
        if 0 <= i < E["nx"] and 0 <= j < E["ny"]:
            p = ((t - a0) * S, H_ - (ez[j, i] - zmin) * S)
            if prev: d.line([prev, p], fill=(80, 200, 255), width=2)
            prev = p
    im.save(out); print("saved", out, im.size, "n", m.sum())
if a[0] == "prof":
    # prof u0 u1 v0 v1 [step] : median / p90 z per strip along u (fixed-u columns) and along v (rows)
    u0, u1, v0, v1 = map(float, a[1:5]); st = float(a[5]) if len(a) > 5 else 1.0
    m0 = (X >= u0) & (X <= u1) & (Y >= v0) & (Y <= v1)
    print("columns (u):")
    for uu in np.arange(u0, u1, st):
        m = m0 & (X >= uu) & (X < uu + st)
        if m.sum() > 2: print("  u %7.1f n %4d med %6.2f p10 %6.2f p90 %6.2f" % (uu + st / 2, m.sum(), np.median(Z[m]), np.percentile(Z[m], 10), np.percentile(Z[m], 90)))
    print("rows (v):")
    for vv in np.arange(v0, v1, st):
        m = m0 & (Y >= vv) & (Y < vv + st)
        if m.sum() > 2: print("  v %7.1f n %4d med %6.2f p10 %6.2f p90 %6.2f" % (vv + st / 2, m.sum(), np.median(Z[m]), np.percentile(Z[m], 10), np.percentile(Z[m], 90)))
