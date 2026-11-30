"""Individual trees from lidar -> public/data/trees.json (and data/raw/trees.json for tooling).

Canopy height model (CHM) = 1 m max-surface DSM - bare-earth DEM, with all building
footprints (buffered 1.5 m) masked out. Tree tops are local maxima of the smoothed
CHM; crowns come from a marker watershed. The 2024 flight was leaf-off, so crowns are
branch structure - good for positions and heights, crown radius is a slight underestimate.

Each tree: {id, x, y, h (top above ground), r (crown radius), z (ground, local), kind}
kind: "deciduous" | "conifer" (conifer if the crown is tall and narrow).
"""
import json

import numpy as np
import shapely
from scipy import ndimage

import rasters
from config import ELEV_OFFSET, OUT, RAW
from osm import OsmData, polygons_of

MIN_H = 3.0       # m above ground to count as a tree
MIN_SEP = 3       # cells (m) between tree tops (maximum filter half-size)
BUILDING_BUFFER = 1.5


def building_mask(xs, ys):
    osm = OsmData()
    geoms = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        if "building" in t or "building:part" in t:
            g = osm.way_polygon(w)
            if g is not None:
                geoms.append(g)
    for r in osm.rels.values():
        t = r.get("tags", {})
        if t.get("type") == "multipolygon" and ("building" in t or "building:part" in t):
            g = osm.relation_polygon(r)
            if g is not None:
                geoms += polygons_of(g)
    union = shapely.union_all([g.buffer(BUILDING_BUFFER) for g in geoms])
    gx, gy = np.meshgrid(xs, ys)
    shapely.prepare(union)
    return shapely.contains_xy(union, gx, gy)


def main():
    r = rasters.load()
    if "dsm" not in r:
        raise SystemExit("needs the DSM raster")
    xs, ys = rasters.grid_xy()
    chm = (r["dsm"] - r["dem"]).astype("float64")
    chm[chm < 0] = 0
    blocked = building_mask(xs, ys)
    chm[blocked] = 0
    sm = ndimage.gaussian_filter(chm, 0.8)
    peaks = (sm == ndimage.maximum_filter(sm, size=2 * MIN_SEP + 1)) & (sm > MIN_H)
    markers, n = ndimage.label(peaks)
    # watershed on inverted CHM, limited to canopy cells
    canopy = sm > 2.0
    inv = (np.clip(sm.max() - sm, 0, None) / max(sm.max(), 1) * 65000).astype("uint16")
    mk = markers.astype("int32")
    mk[~canopy] = -1  # background marker
    seg = ndimage.watershed_ift(inv, mk)
    seg[~canopy] = 0
    trees = []
    areas = ndimage.sum(np.ones_like(seg), seg, index=np.arange(1, n + 1))
    centres = ndimage.center_of_mass(peaks, markers, index=np.arange(1, n + 1))
    for k, ((cj, ci), area) in enumerate(zip(centres, areas), start=1):
        j, i = int(round(cj)), int(round(ci))
        h = float(chm[j, i] if chm[j, i] > 0 else sm[j, i])
        h = float(np.max(chm[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]))
        if h < MIN_H or area < 2:
            continue
        rad = float(np.sqrt(area / np.pi))
        rad = min(max(rad, 1.2), 0.45 * h + 2.0)
        x, y = float(xs[i]), float(ys[j])
        kind = "conifer" if (h > 8 and rad < 0.18 * h) else "deciduous"
        trees.append({"id": f"t{k}", "x": round(x, 2), "y": round(y, 2), "h": round(h, 1), "r": round(rad, 1),
                      "z": round(float(rasters.sample(r["dem"], x, y)) - ELEV_OFFSET, 2), "kind": kind})
    data = {"source": "lidar CHM (USGS 3DEP PA_17County_D24, leaf-off 2024)", "trees": trees}
    (OUT / "trees.json").write_text(json.dumps(data, separators=(",", ":")))
    (RAW / "trees.json").write_text(json.dumps(data))
    hs = [t["h"] for t in trees]
    print(f"trees: {len(trees)} detected (h median {np.median(hs):.1f} m, max {max(hs):.1f} m)")
    return trees


if __name__ == "__main__":
    main()
