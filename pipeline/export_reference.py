"""Export modeling reference for one building -> blender/reference/<slug>/ref.json

Contents (all local frame, metres, z = NAVD88 - ELEV_OFFSET):
  footprint: OSM outline rings; ground: min/median ground under it
  points:    above-ground lidar returns within the footprint + PAD (x, y, z flat list)
  dsm/dem:   1 m grid patches {x0, y0, nx, ny, cell, z: [...row-major, south row first]}
  neighbors: nearby procedural parts (outer ring, bottom, top) for context

Usage: uv run python export_reference.py way/583510520 tepper [--pad 25]
"""
import json
import sys

import numpy as np
import shapely

import lidar_points
import rasters
from config import ELEV_OFFSET, OUT, ROOT
from osm import OsmData, polygons_of


def main(key, slug, pad=25.0):
    osm = OsmData()
    kind, oid = key.split("/")
    if kind == "way":
        geom = osm.way_polygon(osm.ways[int(oid)])
        tags = osm.ways[int(oid)].get("tags", {})
    else:
        geom = osm.relation_polygon(osm.rels[int(oid)])
        tags = osm.rels[int(oid)].get("tags", {})
    polys = polygons_of(geom)
    area = geom.buffer(pad)
    minx, miny, maxx, maxy = area.bounds

    r = rasters.load()
    i0 = max(int((minx - rasters.X0) // rasters.CELL), 0)
    i1 = min(int((maxx - rasters.X0) // rasters.CELL) + 1, rasters.NX - 1)
    j0 = max(int((miny - rasters.Y0) // rasters.CELL), 0)
    j1 = min(int((maxy - rasters.Y0) // rasters.CELL) + 1, rasters.NY - 1)

    def patch(arr):
        sub = arr[j0:j1 + 1, i0:i1 + 1] - ELEV_OFFSET
        return {"x0": rasters.X0 + i0 * rasters.CELL, "y0": rasters.Y0 + j0 * rasters.CELL,
                "nx": int(sub.shape[1]), "ny": int(sub.shape[0]), "cell": rasters.CELL,
                "z": [round(float(v), 2) for v in sub.ravel()]}

    pts = lidar_points.load()
    sel = shapely.contains_xy(area, pts["x"], pts["y"])
    xyz = np.stack([pts["x"][sel], pts["y"][sel], pts["z"][sel] - ELEV_OFFSET], 1)

    # ground under the footprint
    xs, ys = rasters.grid_xy()
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    inside = shapely.contains_xy(geom, xs[ii], ys[jj])
    g = r["dem"][jj[inside], ii[inside]] - ELEV_OFFSET

    neighbors = []
    bj = OUT / "buildings.json"
    if bj.exists():
        for b in json.loads(bj.read_text())["buildings"]:
            if b["id"] == key:
                continue
            for p in b["parts"]:
                if shapely.Polygon(p["outer"]).intersects(geom.buffer(pad + 40)):
                    neighbors.append({"id": p["id"], "name": b["name"], "outer": p["outer"],
                                      "bottom": p["bottom"], "top": p["top"]})

    out = {
        "key": key, "name": tags.get("name", ""), "tags": tags,
        "elevOffset": ELEV_OFFSET,
        "footprint": [[[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]] for p in polys],
        "footprintHoles": [[[[round(x, 3), round(y, 3)] for x, y in list(h.coords)[:-1]] for h in p.interiors] for p in polys],
        "footprintArea": round(geom.area, 1),
        "ground": {"min": round(float(g.min()), 2), "median": round(float(np.median(g)), 2), "max": round(float(g.max()), 2)},
        "points": [round(float(v), 2) for v in xyz.ravel()],
        "pointCount": int(len(xyz)),
        "dsm": patch(r["dsm"]) if "dsm" in r else None,
        "dem": patch(r["dem"]),
        "neighbors": neighbors,
        "notes": "Lidar: USGS 3DEP PA_17County_D24 (Apr-May 2024, QL1). Points are class-1 returns >1.5 m above "
                 "bare earth (roofs + trees). DSM = contractor max-surface 1 m. OSM outline may be offset ~1 m.",
    }
    dest = ROOT / "blender" / "reference" / slug
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "ref.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"{dest / 'ref.json'}: {len(xyz):,} points, footprint {geom.area:.0f} m², ground {out['ground']}, "
          f"{len(neighbors)} neighbor parts, lidar top p95 {np.percentile(xyz[:, 2], 95) if len(xyz) else 'n/a'}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pad = float(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 25.0
    main(args[0], args[1], pad)
