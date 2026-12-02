"""Extract every 2024 USGS lidar return (all classes, all returns) within R m of the sculpture's base into a
local-frame npz (git-ignored scratch / reference). Run from pipeline/:

    uv run python ../blender/reference/walking_to_the_sky/src/extract_lidar.py [out.npz]
"""
import sys
from pathlib import Path

import laspy
import numpy as np
from pyproj import CRS, Transformer

sys.path.insert(0, str(Path.cwd()))
import rasters  # noqa: E402
from config import LIDAR_DIR, LOCAL_CRS  # noqa: E402

CX, CY, R = 222.0, -97.0, 30.0
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "lidar_site.npz"
wgs = Transformer.from_crs(LOCAL_CRS, CRS.from_epsg(6346), always_xy=True)
ux, uy = wgs.transform(CX, CY)
parts = {k: [] for k in ("x", "y", "z", "cls", "rn", "nr", "inten", "gps")}
for path in sorted(LIDAR_DIR.glob("*.laz")):
    with laspy.open(path) as f:
        h = f.header
        if not (h.mins[0] - R < ux < h.maxs[0] + R and h.mins[1] - R < uy < h.maxs[1] + R):
            continue
        tf = Transformer.from_crs(CRS.from_epsg(6346), LOCAL_CRS, always_xy=True)
        for ch in f.chunk_iterator(5_000_000):
            X, Y = np.asarray(ch.x), np.asarray(ch.y)
            k = (np.abs(X - ux) < R + 5) & (np.abs(Y - uy) < R + 5)
            if not k.any():
                continue
            x, y = tf.transform(X[k], Y[k])
            kk = (np.abs(x - CX) < R) & (np.abs(y - CY) < R)
            parts["x"].append(x[kk]); parts["y"].append(y[kk]); parts["z"].append(np.asarray(ch.z)[k][kk] - 272.0)
            parts["cls"].append(np.asarray(ch.classification)[k][kk])
            parts["rn"].append(np.asarray(ch.return_number)[k][kk]); parts["nr"].append(np.asarray(ch.number_of_returns)[k][kk])
            parts["inten"].append(np.asarray(ch.intensity)[k][kk]); parts["gps"].append(np.asarray(ch.gps_time)[k][kk])
        print(path.name, h.point_count)
o = {k: np.concatenate(v) for k, v in parts.items()}
dem = rasters.load()["dem"]
o["dem"] = rasters.sample(dem, o["x"], o["y"]) - 272.0
np.savez_compressed(out, **o)
print(len(o["x"]), "points ->", out)
