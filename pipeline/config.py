"""Shared configuration: area of interest, local coordinate frame, paths.

Every consumer (pipeline, web app, Blender) uses the same local frame:
a transverse-Mercator projection centred on the Tepper Quad, in metres.
  x = east, y = north (pipeline / Blender);  three.js uses (x, up, -north).
Elevations are NAVD88 metres minus ELEV_OFFSET, so the quad sits near 0.
"""
import os
from pathlib import Path

from pyproj import CRS, Transformer

ROOT = Path(__file__).resolve().parent.parent
# Raw downloads are git-ignored; a worktree points CMUSIM_RAW at the main checkout's data/raw instead of copying it.
RAW = Path(os.environ.get("CMUSIM_RAW") or ROOT / "data" / "raw")
LIDAR_DIR = RAW / "lidar"
OSM_RAW = RAW / "osm.json"
OVERRIDES = ROOT / "data" / "overrides.json"
QA_REPORT = ROOT / "data" / "qa_report.md"
OUT = ROOT / "public" / "data"

# Origin of the local frame: centre of the Tepper Quad lawn.
ORIGIN_LAT = 40.4450
ORIGIN_LON = -79.9455

# Area of interest: ~500 m x 500 m around the origin (local metres).
HALF_SIZE_M = 250.0

# Ground elevation (NAVD88 m) subtracted from all heights. Set to the DEM
# value near the origin, rounded, so numbers stay readable.
ELEV_OFFSET = 272.0  # DEM at the origin is 272.41 m

# Lidar source (USGS 3DEP). Newest project covering campus; flown Apr-May 2024.
LIDAR_PROJECT = "PA_17County_D24"

USER_AGENT = "cmusim-pipeline/0.1 (personal research project)"

LOCAL_CRS = CRS.from_proj4(
    f"+proj=tmerc +lat_0={ORIGIN_LAT} +lon_0={ORIGIN_LON} +k=1 "
    "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"
)
WGS84 = CRS.from_epsg(4326)

_to_local = Transformer.from_crs(WGS84, LOCAL_CRS, always_xy=True)
_to_wgs = Transformer.from_crs(LOCAL_CRS, WGS84, always_xy=True)


def to_local(lon, lat):
    return _to_local.transform(lon, lat)


def to_wgs(x, y):
    return _to_wgs.transform(x, y)


def aoi_bbox_wgs(pad_m: float = 0.0):
    """(min_lon, min_lat, max_lon, max_lat) of the AOI (+ padding)."""
    h = HALF_SIZE_M + pad_m
    corners = [to_wgs(sx * h, sy * h) for sx in (-1, 1) for sy in (-1, 1)]
    lons = [c[0] for c in corners]
    lats = [c[1] for c in corners]
    return min(lons), min(lats), max(lons), max(lats)
