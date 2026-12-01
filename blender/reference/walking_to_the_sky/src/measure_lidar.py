"""Lidar measurement + check of Walking to the Sky (plain Python, run from pipeline/ with the raw data):

    CMUSIM_RAW=<main>/data/raw uv run python ../blender/reference/walking_to_the_sky/src/measure_lidar.py

Reads data/raw/points_above.npz (2024 USGS 3DEP, class 1 returns > 1.5 m above the DEM) around the OSM node
(1704446281, 40.4441403 N 79.9428881 W -> local 221.59, -95.46) and
  1. fits the tube axis to the returns that hug it (a free 3D line through the near-axis points),
  2. clusters the off-axis returns into the walking figures (head returns, by height above ground),
  3. compares the model (build.py constants, hero/figures.json) with both,
then writes blender/reference/walking_to_the_sky/hero/verify.json.
"""
import json
import math
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("CMUSIM_RAW") or HERE.parents[2] / "data" / "raw")
BASE = np.array([221.6, -95.5, 16.29])
TIP = np.array([225.52, -102.33, 45.65])


def main():
    d = np.load(RAW / "points_above.npz")
    x, y, z, hag = d["x"], d["y"], d["z"] - 272.0, d["hag"]
    m = (np.abs(x - 223) < 9) & (np.abs(y + 99) < 9)
    P = np.c_[x[m], y[m], z[m]]
    H = hag[m]
    ground = float(np.median(z[m] - hag[m]))
    axis = (TIP - BASE) / np.linalg.norm(TIP - BASE)
    rel = P - BASE
    s = rel @ axis
    perp = np.linalg.norm(rel - np.outer(s, axis), axis=1)
    near = (s > 2) & (s < 31) & (perp < 1.6)
    # free 3D line fit (PCA) through the returns that hug the modeled axis
    Q = P[near & (perp < 0.7)]
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c)
    v = vt[0] if vt[0][2] > 0 else -vt[0]
    elev = math.degrees(math.asin(v[2]))
    bearing = math.degrees(math.atan2(v[0], v[1])) % 360
    t0 = (BASE[2] - c[2]) / v[2]
    base_fit = c + v * t0
    top = P[near][np.argmax(H[near])]
    # figure clusters: off-axis returns (heads and shoulders above the tube), split on height gaps > 1.2 m
    hz = np.sort(H[near & (perp > 0.15)])
    groups, cur = [], [hz[0]] if len(hz) else []
    for h in hz[1:]:
        if h - cur[-1] > 1.2:
            groups.append(cur)
            cur = []
        cur.append(h)
    if cur:
        groups.append(cur)
    clusters = [{"n": len(g), "hagTop": round(float(max(g)), 2), "hagMean": round(float(np.mean(g)), 2)} for g in groups]
    figs = json.loads((HERE / "hero" / "figures.json").read_text())
    walkers = [f for f in figs["figures"] if "figure" in f]
    model_tops = [f["headTopAboveGround"] for f in walkers]
    # residual of each modeled head top to the nearest cluster top (the tip cluster excluded)
    tops = [cl["hagTop"] for cl in clusters if cl["hagTop"] < 28.5]
    head_res = [round(min(abs(t - mt) for t in tops), 2) for mt in model_tops] if tops else []
    out = {
        "source": "USGS 3DEP PA_17County_D24 (2024) class-1 returns, data/raw/points_above.npz",
        "groundZ": round(ground, 2),
        "lidarAxis": {"elevationDeg": round(elev, 2), "bearingDeg": round(bearing, 1),
                      "baseAtGround": [round(float(v_), 2) for v_ in base_fit[:2]], "points": int(len(Q))},
        "lidarTopReturn": {"xyz": [round(float(v_), 2) for v_ in top], "hag": round(float(top[2] - ground), 2)},
        "model": {"base": BASE.round(2).tolist(), "tip": TIP.round(2).tolist(),
                  "length": round(float(np.linalg.norm(TIP - BASE)), 2), "elevationDeg": figs["elevationDeg"],
                  "bearingDeg": figs["bearingDeg"], "walkerHeadTops": model_tops},
        "axisResidual": {"baseOffsetM": round(float(np.linalg.norm(base_fit[:2] - BASE[:2])), 2),
                         "elevationDiffDeg": round(abs(elev - figs["elevationDeg"]), 2),
                         "bearingDiffDeg": round(abs((bearing - figs["bearingDeg"] + 180) % 360 - 180), 1),
                         "tipDistM": round(float(np.linalg.norm(top - TIP)), 2)},
        "figureClusters": clusters,
        "walkerHeadResidualM": head_res,
        "published": {"length": "100 ft (30.5 m)", "angle": "75 deg", "figures": "10: 7 on the pole, 3 on the ground"},
    }
    out["ok"] = bool(out["axisResidual"]["elevationDiffDeg"] < 2 and out["axisResidual"]["tipDistM"] < 0.6
                     and out["axisResidual"]["baseOffsetM"] < 0.8 and (not head_res or max(head_res) < 0.6))
    dst = HERE / "hero" / "verify.json"
    dst.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


main()
