"""Smith Hall lidar probe (uv run python from pipeline/). Raw REF points in grid G (u along TH, v = +90).
  edges u|v c0 c1 step zthr a0 a1   -> for scanlines at c (v or u) print first/last a where z > zthr
  box u0 u1 v0 v1 [zmin]             -> z percentiles + extents
  raster u0 u1 v0 v1 res out.png zmin zmax -> grayscale max-z image (north/+v up)
  hist u0 u1 v0 v1 [bin]             -> z histogram
"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = float(__import__("os").environ.get("TH", 2.0))
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
a = sys.argv[1:]
if a[0] == "edges":
    ax = a[1]; c0, c1, st, zt, a0, a1 = map(float, a[2:8])
    A, B = (U, V) if ax == "v" else (V, U)   # scan along A at fixed B=c
    cc = c0
    while cc <= c1:
        m = (np.abs(B - cc) < st / 2) & (A >= a0) & (A <= a1) & (Z > zt)
        if m.sum():
            print("%s=%.1f  first %.2f last %.2f  n=%d zmed %.2f" % ("v" if ax == "v" else "u", cc, A[m].min(), A[m].max(), m.sum(), np.median(Z[m])))
        else:
            print("%s=%.1f  none" % ("v" if ax == "v" else "u", cc))
        cc += st
elif a[0] == "box":
    u0, u1, v0, v1 = map(float, a[1:5]); zmin = float(a[5]) if len(a) > 5 else -99
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
    print("n", m.sum())
    if m.sum():
        print("z pct 5/25/50/75/95/max", np.percentile(Z[m], [5, 25, 50, 75, 95, 100]).round(2))
        print("u", U[m].min().round(2), U[m].max().round(2), " v", V[m].min().round(2), V[m].max().round(2))
elif a[0] == "hist":
    u0, u1, v0, v1 = map(float, a[1:5]); b = float(a[5]) if len(a) > 5 else 0.25
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1)
    h, e = np.histogram(Z[m], bins=np.arange(Z[m].min() // b * b, Z[m].max() + b, b))
    for hh, ee in zip(h, e):
        if hh: print("%.2f %d" % (ee, hh))
elif a[0] == "raster":
    from PIL import Image, ImageDraw
    u0, u1, v0, v1, res = map(float, a[1:6]); out = a[6]; zmin, zmax = float(a[7]), float(a[8])
    nu, nv = int((u1 - u0) / res) + 1, int((v1 - v0) / res) + 1
    img = np.full((nv, nu), np.nan)
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    iu = ((U[m] - u0) / res).astype(int); iv = ((V[m] - v0) / res).astype(int)
    for x, y, z in zip(iu, iv, Z[m]):
        if not (img[y, x] >= z): img[y, x] = z
    t = np.clip((img - zmin) / (zmax - zmin), 0, 1)
    rgb = np.stack([t, t, t], -1); rgb[np.isnan(img)] = (0.3, 0, 0)
    # level bands every 1 m tinted
    S = 4
    im = Image.fromarray((rgb[::-1] * 255).astype(np.uint8)).resize((nu * S, nv * S), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for gu in range(int(u0 // 5 * 5 + 5), int(u1), 5):
        x = (gu - u0) / res * S; d.line([(x, 0), (x, nv * S)], fill=(0, 90, 255) if gu % 10 else (0, 200, 255))
        if gu % 10 == 0: d.text((x + 2, 2), str(gu), fill=(255, 255, 0))
    for gv in range(int(v0 // 5 * 5 + 5), int(v1), 5):
        y = nv * S - (gv - v0) / res * S; d.line([(0, y), (nu * S, y)], fill=(0, 90, 255) if gv % 10 else (0, 200, 255))
        if gv % 10 == 0: d.text((2, y + 2), str(gv), fill=(255, 255, 0))
    im.save(out); print("saved", out, im.size)

