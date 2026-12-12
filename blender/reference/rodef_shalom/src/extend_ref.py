"""Rebuild ref.json's lidar points + DSM/DEM patches for the WHOLE footprint (+25 m pad) straight from the USGS
tiles in data/raw/lidar. The sim's AOI ends at y = +280 (+40 m raster pad = 320), but Rodef Shalom runs to y 371,
so the stock ref.json (hero.mjs ref) has no lidar for its north half. Same grid nodes (whole metres, 1 m) and the
same filters (class 1, > 1.5 m above the DEM) as pipeline/rasters.py and pipeline/lidar_points.py.
Tile 17TNE589478 (LAZ, OPR DEM, contractor DSM) is not in data/raw/lidar: it is fetched into
blender/reference/rodef_shalom/lidar/ (git-ignored by its own .gitignore) from the TNM URLs listed in NOTES.md.
Writes only blender/reference/rodef_shalom/ref.json (the stock one is kept as ref_aoi.json).
  cd pipeline && uv run python ../blender/reference/rodef_shalom/src/extend_ref.py"""
import json, shutil, sys
from pathlib import Path
import numpy as np
import laspy, rasterio, shapely
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from pyproj import Transformer
sys.path.insert(0, str(Path.cwd()))
from config import LIDAR_DIR, LOCAL_CRS, ELEV_OFFSET
import rasters
from lidar_points import _src_crs, KEEP_CLASSES, MIN_HAG

HERE = Path(__file__).resolve().parents[1]
EXTRA = HERE / "lidar"   # tile 17TNE589478 (north of the sim AOI), fetched from TNM into this git-ignored folder
DIRS = [LIDAR_DIR, EXTRA]
REF = HERE / "ref.json"
BAK = HERE / "ref_aoi.json"
if not BAK.exists():
    shutil.copy(REF, BAK)
ref = json.loads(BAK.read_text())
geom = shapely.Polygon(ref["footprint"][0])
area = geom.buffer(25.0)
minx, miny, maxx, maxy = area.bounds
C = rasters.CELL
i0 = int(np.floor((minx - rasters.X0) / C)); i1 = int(np.ceil((maxx - rasters.X0) / C))
j0 = int(np.floor((miny - rasters.Y0) / C)); j1 = int(np.ceil((maxy - rasters.Y0) / C))
X0, Y0 = rasters.X0 + i0 * C, rasters.Y0 + j0 * C
NX, NY = i1 - i0 + 1, j1 - j0 + 1


def resample(paths):
    srcs = [rasterio.open(p) for p in paths]
    mosaic, transform = merge(srcs)
    src_crs = srcs[0].crs or rasterio.crs.CRS.from_epsg(6346)
    nod = srcs[0].nodata
    for s in srcs:
        s.close()
    band = mosaic[0].astype("float64")
    if nod is not None:
        band[band == nod] = np.nan
    band[band < -1000] = np.nan
    dst = np.full((NY, NX), np.nan)
    reproject(band, dst, src_transform=transform, src_crs=src_crs, src_nodata=np.nan,
              dst_transform=from_origin(X0 - C / 2, Y0 + (NY - 1) * C + C / 2, C, C), dst_crs=LOCAL_CRS,
              dst_nodata=np.nan, resampling=Resampling.bilinear)
    return np.flipud(dst)


dem = resample(sorted(p for d in DIRS for p in d.glob("USGS_OPR_*.tif")))
dsm = resample(sorted(p for d in DIRS for p in d.glob("DSM_*.tif")))
print("dem nan", int(np.isnan(dem).sum()), "rows", np.unique(np.nonzero(np.isnan(dem))[0])[:20]); dem = rasters._fill_nans(dem)
dsm = np.maximum(np.where(np.isnan(dsm), dem, dsm), dem)


def dem_at(x, y):
    fx = (x - X0) / C; fy = (y - Y0) / C
    ix = np.clip(np.floor(fx).astype(int), 0, NX - 2); iy = np.clip(np.floor(fy).astype(int), 0, NY - 2)
    tx = fx - ix; ty = fy - iy
    return (dem[iy, ix] * (1 - tx) * (1 - ty) + dem[iy, ix + 1] * tx * (1 - ty)
            + dem[iy + 1, ix] * (1 - tx) * ty + dem[iy + 1, ix + 1] * tx * ty)


pts = []
for path in sorted(p for d in DIRS for p in d.glob("*.laz")):
    with laspy.open(path) as f:
        tf = Transformer.from_crs(_src_crs(f), LOCAL_CRS, always_xy=True)
        h = f.header
        cx, cy = tf.transform([h.mins[0], h.maxs[0], h.mins[0], h.maxs[0]], [h.mins[1], h.mins[1], h.maxs[1], h.maxs[1]])
        if max(cx) < minx or min(cx) > maxx or max(cy) < miny or min(cy) > maxy:
            continue
        print("reading", path.name, flush=True)
        for chunk in f.chunk_iterator(5_000_000):
            cls = np.asarray(chunk.classification)
            keep = np.isin(cls, KEEP_CLASSES)
            if not keep.any():
                continue
            x, y = tf.transform(np.asarray(chunk.x)[keep], np.asarray(chunk.y)[keep])
            z = np.asarray(chunk.z)[keep]
            box = (x >= minx) & (x <= maxx) & (y >= miny) & (y <= maxy)
            if not box.any():
                continue
            x, y, z = x[box], y[box], z[box]
            ins = shapely.contains_xy(area, x, y)
            x, y, z = x[ins], y[ins], z[ins]
            hag = z - dem_at(x, y)
            a = hag > MIN_HAG
            pts.append(np.stack([x[a], y[a], z[a] - ELEV_OFFSET], 1))
P = np.concatenate(pts)


def patch(arr):
    return {"x0": X0, "y0": Y0, "nx": NX, "ny": NY, "cell": C,
            "z": [round(float(v) - ELEV_OFFSET, 2) for v in arr.ravel()]}


xs = X0 + np.arange(NX) * C; ys = Y0 + np.arange(NY) * C
gx, gy = np.meshgrid(xs, ys)
inside = shapely.contains_xy(geom, gx, gy)
g = dem[inside] - ELEV_OFFSET
ref["points"] = [round(float(v), 2) for v in P.ravel()]
ref["pointCount"] = int(len(P))
ref["dsm"], ref["dem"] = patch(dsm), patch(dem)
ref["ground"] = {"min": round(float(g.min()), 2), "median": round(float(np.median(g)), 2), "max": round(float(g.max()), 2)}
ref["notes"] += (" EXTENDED by src/extend_ref.py: points and DSM/DEM re-read from the USGS tiles over the whole "
                 "footprint + 25 m (the sim AOI stops at y 320; stock file kept as ref_aoi.json).")
REF.write_text(json.dumps(ref))
np.save(HERE / "src/_pts.npy", P)
print(f"points {len(P)}, grid {NX}x{NY} at ({X0},{Y0}), y range {P[:,1].min():.1f}..{P[:,1].max():.1f}, ground {ref['ground']}")
