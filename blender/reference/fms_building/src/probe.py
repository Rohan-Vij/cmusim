"""Lidar probes for the FMS Building massing (not a Blender script).

    cd pipeline && uv run python ../blender/reference/fms_building/src/probe.py img <out.png> [cell]
    cd pipeline && uv run python ../blender/reference/fms_building/src/probe.py grid x0 x1 y0 y1 [step]
"""
import json
import sys
from pathlib import Path

import numpy as np

REF = Path(__file__).resolve().parents[1] / "ref.json"
ref = json.load(open(REF))
P = np.array(ref["points"]).reshape(-1, 3)
FP = np.array(ref["footprint"][0])
dem = ref["dem"]
DEM = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
DSM = np.array(ref["dsm"]["z"]).reshape(dem["ny"], dem["nx"])


def dem_at(x, y):
    i = int(round((x - dem["x0"]) / dem["cell"]))
    j = int(round((y - dem["y0"]) / dem["cell"]))
    return DEM[j, i]


def maxgrid(cell, x0, x1, y0, y1):
    nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
    g = np.full((ny, nx), np.nan)
    m = (P[:, 0] >= x0) & (P[:, 0] < x0 + nx * cell) & (P[:, 1] >= y0) & (P[:, 1] < y0 + ny * cell)
    q = P[m]
    ix = ((q[:, 0] - x0) / cell).astype(int)
    iy = ((q[:, 1] - y0) / cell).astype(int)
    for a, b, z in zip(ix, iy, q[:, 2]):
        if np.isnan(g[b, a]) or z > g[b, a]:
            g[b, a] = z
    return g


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "img":
        from PIL import Image, ImageDraw
        cell = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
        x0, x1, y0, y1 = -125, -35, -235, -140
        g = maxgrid(cell, x0, x1, y0, y1)
        lo, hi = np.nanpercentile(g, 2), np.nanpercentile(g, 99.5)
        print("z range", lo, hi)
        t = np.clip((g - lo) / (hi - lo), 0, 1)
        import colorsys
        rgb = np.zeros(g.shape + (3,), np.uint8)
        for j in range(g.shape[0]):
            for i in range(g.shape[1]):
                if np.isnan(g[j, i]):
                    continue
                r, gg, b = colorsys.hsv_to_rgb(0.75 * (1 - t[j, i]), 0.9, 1.0)
                rgb[j, i] = (int(r * 255), int(gg * 255), int(b * 255))
        img = Image.fromarray(rgb[::-1]).resize((g.shape[1] * 2, g.shape[0] * 2), Image.NEAREST)
        d = ImageDraw.Draw(img)
        s = 2 / cell
        pts = [((x - x0) * s, (y1 - y) * s) for x, y in FP] + [((FP[0][0] - x0) * s, (y1 - FP[0][1]) * s)]
        d.line(pts, fill=(255, 255, 255), width=1)
        for gx in range(int(x0) // 5 * 5, int(x1), 5):
            d.line([((gx - x0) * s, 0), ((gx - x0) * s, 6)], fill=(255, 255, 255))
            if gx % 10 == 0:
                d.text(((gx - x0) * s + 1, 7), str(gx), fill=(255, 255, 255))
        for gy in range(int(y0) // 5 * 5, int(y1), 5):
            d.line([(0, (y1 - gy) * s), (6, (y1 - gy) * s)], fill=(255, 255, 255))
            if gy % 10 == 0:
                d.text((7, (y1 - gy) * s - 5), str(gy), fill=(255, 255, 255))
        img.save(sys.argv[2])
    elif cmd == "grid":
        x0, x1, y0, y1 = map(float, sys.argv[2:6])
        step = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
        g = maxgrid(step, x0, x1, y0, y1)
        print("      " + " ".join("%6.1f" % (x0 + step * (i + 0.5)) for i in range(g.shape[1])))
        for j in range(g.shape[0] - 1, -1, -1):
            print("%6.1f" % (y0 + step * (j + 0.5)) + " ".join("   .  " if np.isnan(v) else "%6.2f" % v for v in g[j]))
    elif cmd == "dem":
        x0, x1, y0, y1 = map(float, sys.argv[2:6])
        step = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
        for y in np.arange(y1, y0 - 1e-6, -step):
            print("%6.1f " % y + " ".join("%6.2f" % dem_at(x, y) for x in np.arange(x0, x1 + 1e-6, step)))


# ---- rotated frame (TH deg): u = x cos + y sin, v = -x sin + y cos ----
def to_uv(th, x, y):
    import math
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return x * c + y * s, -x * s + y * c


def uvgrid(th, step, u0, u1, v0, v1, stat="max"):
    u, v = to_uv(th, P[:, 0], P[:, 1])
    nu, nv = int(round((u1 - u0) / step)), int(round((v1 - v0) / step))
    m = (u >= u0) & (u < u0 + nu * step) & (v >= v0) & (v < v0 + nv * step)
    iu = ((u[m] - u0) / step).astype(int)
    iv = ((v[m] - v0) / step).astype(int)
    z = P[m, 2]
    g = np.full((nv, nu), np.nan)
    if stat == "max":
        order = np.argsort(z)
        g[iv[order], iu[order]] = z[order]
    else:
        from collections import defaultdict
        d = defaultdict(list)
        for a, b, zz in zip(iu, iv, z):
            d[(b, a)].append(zz)
        for (b, a), zs in d.items():
            g[b, a] = np.median(zs)
    return g


if __name__ == "__main__" and sys.argv[1] in ("uv", "uvmed"):
    th = float(sys.argv[2])
    u0, u1, v0, v1 = map(float, sys.argv[3:7])
    step = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
    g = uvgrid(th, step, u0, u1, v0, v1, "max" if sys.argv[1] == "uv" else "med")
    print("  v|u  " + "".join("%6.1f" % (u0 + step * (i + 0.5)) for i in range(g.shape[1])))
    for j in range(g.shape[0] - 1, -1, -1):
        print("%6.1f" % (v0 + step * (j + 0.5)) + "".join("    . " if np.isnan(q) else "%6.1f" % q for q in g[j]))
    fu, fv = to_uv(th, FP[:, 0], FP[:, 1])
    print("OSM uv:", " ".join("(%.1f,%.1f)" % (a, b) for a, b in zip(fu, fv)))
