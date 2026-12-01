"""Download USGS 3DEP lidar tiles (LAZ point cloud, 0.5 m OPR DEM, 1 m DSM) for the AOI.

Uses the TNM Access API to find the tiles of LIDAR_PROJECT around the AOI, then keeps only the 1 km UTM tiles
(named like 17TNE589477: easting km 589, northing km 4477) that the terrain grid (AOI + TILE_PAD) really touches;
TNM's bbox search also returns neighbours whose footprints only brush the lon/lat box. Downloads are resumable
(skips files whose size already matches) and retry on 429/5xx.
"""
import re
import sys
import time

import requests

import numpy as np
from pyproj import CRS, Transformer

from config import LIDAR_DIR, LIDAR_PROJECT, LOCAL_CRS, USER_AGENT, aoi_bbox_wgs, aoi_rect

TNM = "https://tnmaccess.nationalmap.gov/api/v1/products"
DATASETS = {
    "dem": "Original Product Resolution (OPR) Digital Elevation Model (DEM)",
    "laz": "Lidar Point Cloud (LPC)",
}
DSM_URL = (
    "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/metadata/"
    "{project}/{unit}/spatial_metadata/contractor_provided/maximum_surface_height_raster/{tile}.tif"
)

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def get(url, **kw):
    for attempt in range(6):
        try:
            r = session.get(url, timeout=120, **kw)
        except requests.RequestException as e:
            print(f"  network error {e!r}, retrying", flush=True)
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            wait = int(r.headers.get("Retry-After", 10 * (attempt + 1)))
            print(f"  HTTP {r.status_code}, waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r
    raise RuntimeError(f"giving up on {url}")


def query(dataset):
    bbox = ",".join(f"{v:.6f}" for v in aoi_bbox_wgs(pad_m=20))
    r = get(TNM, params={"datasets": dataset, "bbox": bbox, "outputFormat": "JSON", "max": 200})
    items = [i for i in r.json().get("items", []) if LIDAR_PROJECT in i.get("downloadURL", "")]
    return items


TILE_PAD = 10.0  # m around the AOI that must have real lidar; the rest of the terrain pad is filled from its edge


def needed_tiles(pad_m=TILE_PAD):
    """1 km UTM 17N tile codes ("589477") covering the AOI + pad_m, sampled every 10 m."""
    x0, y0, x1, y1 = aoi_rect(pad_m)
    gx, gy = np.meshgrid(np.arange(x0, x1 + 10, 10.0), np.arange(y0, y1 + 10, 10.0))
    e, n = Transformer.from_crs(LOCAL_CRS, CRS.from_epsg(6346), always_xy=True).transform(gx.ravel(), gy.ravel())
    return {f"{int(a // 1000) % 1000:03d}{int(b // 1000) % 1000:03d}" for a, b in zip(e, n)}


def download(url, dest, expected=None):
    if dest.exists() and (expected is None or dest.stat().st_size == expected):
        print(f"  have {dest.name}")
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  downloading {dest.name} ({(expected or 0) / 1e6:.1f} MB)", flush=True)
    with get(url, stream=True) as r, open(tmp, "wb") as f:
        done = 0
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
            done += len(chunk)
            if expected and done % (20 << 20) < (1 << 20):
                print(f"    {done / expected:5.1%}", flush=True)
    tmp.replace(dest)


def main(kinds=("dem", "laz")):
    """kinds: which TNM products to fetch (the contractor DSM always follows the tiles found)."""
    LIDAR_DIR.mkdir(parents=True, exist_ok=True)
    tiles = set()
    want = needed_tiles()
    print(f"terrain grid needs tile(s) {sorted(want)}")
    have = {p.name for p in LIDAR_DIR.iterdir()}
    prefix = {"dem": "USGS_OPR_", "laz": "USGS_LPC_"}
    ext = {"dem": ".tif", "laz": ".laz"}
    if all(any(n.startswith(prefix[k]) and n.endswith(f"{w}{ext[k]}") for n in have) for w in want for k in kinds)             and all(f"DSM_17TNE{w}.tif" in have or any(n.startswith("DSM_") and n.endswith(f"{w}.tif") for n in have) for w in want):
        print("  have every tile (no download needed)")
        return
    for kind, dataset in DATASETS.items():
        if kind not in kinds:
            continue
        items = [it for it in query(dataset) if any(f"{w}." in it["downloadURL"] for w in want)]
        print(f"{kind}: {len(items)} {LIDAR_PROJECT} tile(s)")
        if not items:
            sys.exit(f"No {LIDAR_PROJECT} {kind} tiles found for AOI")
        for it in items:
            url = it["downloadURL"]
            download(url, LIDAR_DIR / url.rsplit("/", 1)[1], it.get("sizeInBytes"))
            m = re.search(rf"/{LIDAR_PROJECT}/([^/]+)/.*?(\d{{2}}[A-Z]{{3}}\d{{6}})\.(laz|tif)$", url)
            if m:
                tiles.add((m.group(1), m.group(2)))
    # Contractor max-surface DSM (not indexed by TNM): derive from work unit + tile name.
    for unit, tile in sorted(tiles):
        url = DSM_URL.format(project=LIDAR_PROJECT, unit=unit, tile=tile)
        try:
            download(url, LIDAR_DIR / f"DSM_{tile}.tif")
        except Exception as e:  # optional product
            print(f"  DSM {tile} unavailable: {e}")


if __name__ == "__main__":
    main(kinds=("dem",) if "--no-laz" in sys.argv else ("dem", "laz"))
