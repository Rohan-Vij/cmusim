"""Extend ref.json past the sim AOI's west edge (x = -340) so the whole museum outline has lidar.

The AOI rasters/points stop at x = -340 (AOI_MIN_X -300 minus the 40 m terrain pad); the museum outline runs
to x = -381.  This re-reads the raw USGS 3DEP tiles in data/raw/lidar (tile 17TNE589477 covers x -434..578) with
the pipeline's own resampling (rasters._resample on whole-metre nodes, same as the AOI grid) and class-1 > 1.5 m
HAG point filter (lidar_points), then rewrites ref.json's dsm / dem / points over x -406..-232.
The AOI-clipped original is kept as ref_aoi.json.  Run from pipeline/:

    uv run python ../blender/reference/carnegie_museum_of_art/src/extend_ref.py
"""
import json
import shutil
import sys
from pathlib import Path

import laspy
import numpy as np
import shapely
from pyproj import Transformer

sys.path.insert(0, str(Path.cwd()))
import rasters  # noqa: E402
from config import ELEV_OFFSET, LIDAR_DIR, LOCAL_CRS  # noqa: E402
from lidar_points import MIN_HAG, KEEP_CLASSES, _src_crs  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
REF = HERE / "ref.json"
BAK = HERE / "ref_aoi.json"
X0, X1, Y0, Y1 = -406.0, -232.0, -223.0, -72.0

if not BAK.exists():
    shutil.copy(REF, BAK)
ref = json.load(open(BAK))

# patch the module grid so _resample targets our window
rasters.X0, rasters.Y0, rasters._X1, rasters._Y1 = X0, Y0, X1, Y1
rasters.NX = int(round(X1 - X0)) + 1
rasters.NY = int(round(Y1 - Y0)) + 1
dem = rasters._fill_nans(rasters._resample(sorted(LIDAR_DIR.glob("USGS_OPR_*.tif"))))
dsm = rasters._resample(sorted(LIDAR_DIR.glob("DSM_*.tif")))
dsm = np.maximum(np.where(np.isnan(dsm), dem, dsm), dem)
NX, NY = rasters.NX, rasters.NY

# sanity: overlap with the AOI patch must match
od = ref["dsm"]
odz = np.array(od["z"]).reshape(od["ny"], od["nx"])
oi = int(round(od["x0"] - X0)); oj = int(round(od["y0"] - Y0))
sub = dsm[oj:oj + od["ny"], oi:oi + od["nx"]] - ELEV_OFFSET
print("overlap dsm max |diff|", float(np.nanmax(np.abs(sub - odz))))

geom = shapely.Polygon(ref["footprint"][0])
area = geom.buffer(25.0)
xs, ys, zs = [], [], []
for p in sorted(LIDAR_DIR.glob("*.laz")):
    with laspy.open(p) as f:
        tf = Transformer.from_crs(_src_crs(f), LOCAL_CRS, always_xy=True)
        bx, by = tf.transform([f.header.mins[0], f.header.maxs[0]], [f.header.mins[1], f.header.maxs[1]])
        if bx[1] < X0 or bx[0] > X1 or by[1] < Y0 or by[0] > Y1:
            continue
        for ch in f.chunk_iterator(5_000_000):
            keep = np.isin(np.asarray(ch.classification), KEEP_CLASSES)
            x, y = tf.transform(np.asarray(ch.x)[keep], np.asarray(ch.y)[keep])
            z = np.asarray(ch.z)[keep]
            m = (x >= X0) & (x <= X1) & (y >= Y0) & (y <= Y1)
            x, y, z = x[m], y[m], z[m]
            m = shapely.contains_xy(area, x, y)
            x, y, z = x[m], y[m], z[m]
            hag = z - rasters.sample(dem, x, y)
            m = hag > MIN_HAG
            xs.append(x[m]); ys.append(y[m]); zs.append(z[m])
xyz = np.stack([np.concatenate(xs), np.concatenate(ys), np.concatenate(zs) - ELEV_OFFSET], 1)


def patch(a):
    return {"x0": X0, "y0": Y0, "nx": NX, "ny": NY, "cell": 1.0,
            "z": [round(float(v), 2) for v in (a - ELEV_OFFSET).ravel()]}


ref["dsm"], ref["dem"] = patch(dsm), patch(dem)
ref["points"] = [round(float(v), 2) for v in xyz.ravel()]
ref["pointCount"] = int(len(xyz))
ref["notes"] += (" Extended past the AOI west edge (x=-340) to x=-406 from the raw tiles by src/extend_ref.py;"
                 " AOI-clipped original in ref_aoi.json.")
REF.write_text(json.dumps(ref, separators=(",", ":")))
print(f"points {len(xyz):,} (was {ref_old if (ref_old := json.load(open(BAK))['pointCount']) else 0:,}); grid {NX}x{NY}")
print("x range of points", xyz[:, 0].min(), xyz[:, 0].max())
