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
LIDAR_DIR = RAW / "lidar"  # lidar tiles are shared by every AOI (they are tile-named)
OVERRIDES = ROOT / "data" / "overrides.json"
QA_REPORT = ROOT / "data" / "qa_report.md"
OUT = ROOT / "public" / "data"

# Origin of the local frame: centre of the Tepper Quad lawn.
ORIGIN_LAT = 40.4450
ORIGIN_LON = -79.9455

# Area of interest: a rectangle in local metres, given as a centre + half-extents. The origin (above) stays on the
# Tepper Quad whatever the AOI is: hero models, landscape specs and places are all in that frame.
# The main campus: Forbes Ave and the residence halls north of it, down to Hunt Library / CFA / Margaret Morrison,
# west to the Hamerschlag-Roberts hillside, east past Gesling Stadium to the Hill dorms; south into Schenley Park
# far enough to hold the whole buggy (Sweepstakes) course: Schenley Drive's lowest point is at y = -705, so the
# south edge sits 75 m below it (data/race/NOTES.md). Was y -560 before Phase D (aoi_-300_-560_+600_+280); west edge
# x -300 until 2026-12-04, widened to x -600 for the Mellon Institute and the SEI on Fifth Ave (aoi_-300_-780_+600_+280).
# East edge x +600 until 2026-12-06, widened to x +720 for the Beeler St houses (Forbes to Penton Rd) and Techview
# Terrace behind them (aoi_-600_-780_+600_+280); the 40 m terrain pad (x +760) stays inside lidar tile 17TNE590477.
# West edge x -600 until 2026-12-11, widened to x -760 for the Pitt landmarks (the Cathedral of Learning reaches
# x -706) (aoi_-600_-780_+720_+280); the 40 m pad (x -800) stays inside lidar tiles 17TNE588476/588477.
# Widened again the same day to x -880 for Posvar Hall, the William Pitt Union, the Pittsburgh Athletic
# Association and the Courtyard Marriott (aoi_-760_-780_+720_+280); the pad (x -920) is still in tile 588.
AOI_CENTER = (-80.0, -250.0)
AOI_HALF = (800.0, 530.0)
AOI_MIN_X, AOI_MAX_X = AOI_CENTER[0] - AOI_HALF[0], AOI_CENTER[0] + AOI_HALF[0]
AOI_MIN_Y, AOI_MAX_Y = AOI_CENTER[1] - AOI_HALF[1], AOI_CENTER[1] + AOI_HALF[1]
# Largest distance from the origin to an AOI edge. Legacy name: the first AOI was +-250 m around the origin.
HALF_SIZE_M = max(-AOI_MIN_X, AOI_MAX_X, -AOI_MIN_Y, AOI_MAX_Y)

# AOI-dependent caches (OSM extract, resampled rasters, lidar point subsets, raw trees) live in their own folder
# under RAW, so checkouts on different AOIs can share one data/raw without overwriting each other.
AOI_TAG = f"aoi_{AOI_MIN_X:+.0f}_{AOI_MIN_Y:+.0f}_{AOI_MAX_X:+.0f}_{AOI_MAX_Y:+.0f}"
RAW_AOI = RAW / AOI_TAG
OSM_RAW = RAW_AOI / "osm.json"
TREES_RAW = RAW_AOI / "trees.json"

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


def aoi_rect(pad_m: float = 0.0):
    """(min_x, min_y, max_x, max_y) of the AOI in local metres (+ padding)."""
    return AOI_MIN_X - pad_m, AOI_MIN_Y - pad_m, AOI_MAX_X + pad_m, AOI_MAX_Y + pad_m


def in_aoi(x, y, pad_m: float = 0.0):
    """Elementwise: inside the AOI rectangle (+ padding). Works on scalars and numpy arrays."""
    x0, y0, x1, y1 = aoi_rect(pad_m)
    return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)


def aoi_bbox_wgs(pad_m: float = 0.0):
    """(min_lon, min_lat, max_lon, max_lat) of the AOI (+ padding)."""
    x0, y0, x1, y1 = aoi_rect(pad_m)
    corners = [to_wgs(x, y) for x in (x0, x1) for y in (y0, y1)]
    lons = [c[0] for c in corners]
    lats = [c[1] for c in corners]
    return min(lons), min(lats), max(lons), max(lats)
