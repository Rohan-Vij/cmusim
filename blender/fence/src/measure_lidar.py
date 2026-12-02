"""Measure The Fence against the 2024 USGS lidar (all classes, all returns) around OSM way 39545443.

Run from pipeline/ (in a worktree, point CMUSIM_RAW at the main checkout's data/raw):

    CMUSIM_RAW=<main>/data/raw uv run python ../blender/fence/src/measure_lidar.py [--dump out.npz]

Prints a height-above-ground map of the low returns (0.3-2.5 m) around the OSM line, then a fit of the
dominant linear cluster: centre, bearing, length, and the height percentiles of the returns on it.
The OSM line itself: (166.69, -303.58) -> (182.72, -307.93), 16.6 m, bearing 105.2 deg.
"""
import math
import sys
from pathlib import Path

import laspy
import numpy as np
from pyproj import CRS, Transformer

sys.path.insert(0, str(Path.cwd()))
import rasters  # noqa: E402
from config import LIDAR_DIR, LOCAL_CRS  # noqa: E402

A = np.array([166.69, -303.58])
B = np.array([182.72, -307.93])
C = (A + B) / 2
R = 22.0


def extract():
    utm = CRS.from_epsg(6346)
    to_utm = Transformer.from_crs(LOCAL_CRS, utm, always_xy=True)
    ux, uy = to_utm.transform(*C)
    tf = Transformer.from_crs(utm, LOCAL_CRS, always_xy=True)
    parts = {k: [] for k in ("x", "y", "z", "cls", "rn", "nr", "inten")}
    for path in sorted(LIDAR_DIR.glob("*.laz")):
        with laspy.open(path) as f:
            h = f.header
            if not (h.mins[0] - R < ux < h.maxs[0] + R and h.mins[1] - R < uy < h.maxs[1] + R):
                continue
            for ch in f.chunk_iterator(5_000_000):
                X, Y = np.asarray(ch.x), np.asarray(ch.y)
                k = (np.abs(X - ux) < R + 5) & (np.abs(Y - uy) < R + 5)
                if not k.any():
                    continue
                x, y = tf.transform(X[k], Y[k])
                kk = (np.abs(x - C[0]) < R) & (np.abs(y - C[1]) < R)
                parts["x"].append(x[kk]); parts["y"].append(y[kk]); parts["z"].append(np.asarray(ch.z)[k][kk] - 272.0)
                parts["cls"].append(np.asarray(ch.classification)[k][kk])
                parts["rn"].append(np.asarray(ch.return_number)[k][kk]); parts["nr"].append(np.asarray(ch.number_of_returns)[k][kk])
                parts["inten"].append(np.asarray(ch.intensity)[k][kk])
    o = {k: np.concatenate(v) for k, v in parts.items()}
    o["dem"] = rasters.sample(rasters.load()["dem"], o["x"], o["y"]) - 272.0
    return o


def main():
    o = extract()
    if "--dump" in sys.argv:
        np.savez_compressed(sys.argv[sys.argv.index("--dump") + 1], **o)
    x, y, hag, cls = o["x"], o["y"], o["z"] - o["dem"], o["cls"]
    print(f"{len(x)} returns within {R} m; classes {dict(zip(*np.unique(cls, return_counts=True)))}")
    low = (hag > 0.3) & (hag < 2.5)
    print("height-above-ground map (0.5 m cells, digit = max hag * 4, '.' none):")
    x0, y0 = C[0] - 16, C[1] - 10
    for j in range(40, -1, -1):
        row = ""
        for i in range(64):
            m = low & (x >= x0 + i * 0.5) & (x < x0 + i * 0.5 + 0.5) & (y >= y0 + j * 0.5) & (y < y0 + j * 0.5 + 0.5)
            row += "." if not m.any() else str(min(9, int(hag[m].max() * 4)))
        print(f"{y0 + j * 0.5:8.1f} {row}")
    # returns within 1.5 m of the OSM line, between 0.3 and 2.5 m up
    d = B - A
    L = np.linalg.norm(d)
    t = ((x - A[0]) * d[0] + (y - A[1]) * d[1]) / L
    n = ((x - A[0]) * d[1] - (y - A[1]) * d[0]) / L
    on = low & (np.abs(n) < 1.5) & (t > -6) & (t < L + 6)
    if on.sum() < 5:
        print("too few returns on the OSM line")
        return
    px, py = x[on], y[on]
    cx, cy = px.mean(), py.mean()
    cov = np.cov(np.vstack([px - cx, py - cy]))
    w, v = np.linalg.eigh(cov)
    ax = v[:, 1]
    proj = (px - cx) * ax[0] + (py - cy) * ax[1]
    perp = (px - cx) * -ax[1] + (py - cy) * ax[0]
    bearing = math.degrees(math.atan2(ax[0], ax[1])) % 180
    lo, hi = np.percentile(proj, [1, 99])
    print(f"returns on line: {on.sum()}  centre ({cx:.2f}, {cy:.2f})  bearing {bearing:.1f} (or {bearing + 180:.1f})")
    print(f"extent along axis {lo:.2f} .. {hi:.2f} m (length {hi - lo:.2f})  perp spread p5..p95 "
          f"{np.percentile(perp, 5):.2f} .. {np.percentile(perp, 95):.2f}")
    print(f"hag percentiles p50 {np.percentile(hag[on], 50):.2f}  p90 {np.percentile(hag[on], 90):.2f}  "
          f"p99 {np.percentile(hag[on], 99):.2f}  max {hag[on].max():.2f}")
    print(f"ground (DEM) at centre {np.median(o['dem'][on]):.2f} m (local z)")
    # histogram along the axis (0.5 m bins): returns count and max height, to spot posts
    bins = np.arange(math.floor(lo), math.ceil(hi) + 0.5, 0.5)
    idx = np.digitize(proj, bins)
    print("along-axis profile (bin start, count, max hag):")
    for b in range(1, len(bins)):
        m = idx == b
        if m.any():
            print(f"  {bins[b - 1]:6.1f}  {m.sum():3d}  {hag[on][m].max():.2f}")


if __name__ == "__main__":
    main()
