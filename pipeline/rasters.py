"""DEM / DSM rasters resampled onto the local frame grid.

Grid convention (shared with the web app):
  cell size CELL (m); cell centres at x = X0 + i*CELL, y = Y0 + j*CELL,
  i in [0, NX), j in [0, NY); arrays are indexed [j, i] (row = north index, south->north).
Values are NAVD88 metres (not offset).
"""
from functools import lru_cache

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

from config import LIDAR_DIR, LOCAL_CRS, RAW_AOI, aoi_rect

CELL = 1.0
PAD = 40.0  # terrain extends past the AOI so the world edge isn't a cliff at the AOI boundary
# Grid nodes sit on whole metres of the local frame (the AOI edges are whole metres), so every AOI samples the
# DEM at the same points and lidar-derived products (trees, roof fits) don't move when the AOI grows.
X0, Y0, _X1, _Y1 = (float(v) for v in aoi_rect(PAD))
NX = int(round((_X1 - X0) / CELL)) + 1
NY = int(round((_Y1 - Y0) / CELL)) + 1
CACHE = RAW_AOI / "rasters_local.npz"


def inside_grid(x, y, margin=0.0):
    """Elementwise: (x, y) lies on the raster grid (shrunk by `margin` m)."""
    return (x >= X0 + margin) & (x <= _X1 - margin) & (y >= Y0 + margin) & (y <= _Y1 - margin)


def _resample(paths, nodata_fallback=None):
    srcs = [rasterio.open(p) for p in paths]
    mosaic, transform = merge(srcs)
    # Some USGS OPR tiles ship without a CRS tag; project metadata: NAD83(2011) / UTM 17N.
    src_crs = srcs[0].crs or rasterio.crs.CRS.from_epsg(6346)
    nodata = srcs[0].nodata
    for s in srcs:
        s.close()
    band = mosaic[0].astype("float64")
    if nodata is not None:
        band[band == nodata] = np.nan
    band[band < -1000] = np.nan
    # rasterio's north-up destination: row 0 is the northern edge.
    dst = np.full((NY, NX), np.nan, dtype="float64")
    dst_transform = from_origin(X0 - CELL / 2, Y0 + (NY - 1) * CELL + CELL / 2, CELL, CELL)
    reproject(
        band, dst,
        src_transform=transform, src_crs=src_crs, src_nodata=np.nan,
        dst_transform=dst_transform, dst_crs=LOCAL_CRS, dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )
    return np.flipud(dst)  # -> row 0 = south, matching [j, i] with j northwards


def _fill_nans(a):
    mask = np.isnan(a)
    if not mask.any():
        return a
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(mask, return_distances=False, return_indices=True)
    return a[tuple(idx)]


def build_cache():
    dem_paths = sorted(LIDAR_DIR.glob("USGS_OPR_*.tif"))
    dsm_paths = sorted(LIDAR_DIR.glob("DSM_*.tif"))
    if not dem_paths:
        raise SystemExit("No OPR DEM tiles in data/raw/lidar - run fetch_lidar.py")
    dem = _resample(dem_paths)
    missing = float(np.isnan(dem).mean())
    dem = _fill_nans(dem)
    out = {"dem": dem.astype("float32"), "dem_missing": missing}
    if dsm_paths:
        dsm = _resample(dsm_paths)
        dsm = np.where(np.isnan(dsm), dem, dsm)
        out["dsm"] = np.maximum(dsm, dem).astype("float32")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, **out)
    return out


@lru_cache(maxsize=1)
def load():
    if not CACHE.exists():
        build_cache()
    z = np.load(CACHE)
    return {k: z[k] for k in z.files}


def grid_xy():
    xs = X0 + np.arange(NX) * CELL
    ys = Y0 + np.arange(NY) * CELL
    return xs, ys


def sample(arr, x, y):
    """Bilinear sample of a [j, i] grid at local coords (arrays ok)."""
    fx = (np.asarray(x, dtype="float64") - X0) / CELL
    fy = (np.asarray(y, dtype="float64") - Y0) / CELL
    i0 = np.clip(np.floor(fx).astype(int), 0, NX - 2)
    j0 = np.clip(np.floor(fy).astype(int), 0, NY - 2)
    tx = np.clip(fx - i0, 0, 1)
    ty = np.clip(fy - j0, 0, 1)
    a = arr[j0, i0] * (1 - tx) + arr[j0, i0 + 1] * tx
    b = arr[j0 + 1, i0] * (1 - tx) + arr[j0 + 1, i0 + 1] * tx
    return a * (1 - ty) + b * ty
