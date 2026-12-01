"""Export modeling reference for one building -> blender/reference/<slug>/ref.json

Contents (all local frame, metres, z = NAVD88 - ELEV_OFFSET):
  footprint: OSM outline rings; ground: min/median ground under it
  points:    above-ground lidar returns within the footprint + PAD (x, y, z flat list)
  dsm/dem:   1 m grid patches {x0, y0, nx, ny, cell, z: [...row-major, south row first]}
  neighbors: nearby procedural parts (outer ring, bottom, top) for context

Usage: uv run python export_reference.py <way/N|relation/N> <slug> [--pad 25] [--out <ref.json>]
   e.g. uv run python export_reference.py way/583510520 tepper --pad 25
Usually run through the hero kit: node scripts/hero.mjs ref <slug> --osm <way/N>.
Prints a last line `CMUSIM_RESULT {json}` with the output path and counts.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import shapely

import lidar_points
import rasters
from config import ELEV_OFFSET, OUT, ROOT
from osm import OsmData, polygons_of


def main(key, slug, pad=25.0, out_path=None):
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
    dest = out_path or ROOT / "blender" / "reference" / slug / "ref.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{dest}: {len(xyz):,} points, footprint {geom.area:.0f} m², ground {out['ground']}, "
          f"{len(neighbors)} neighbor parts, lidar top p95 {np.percentile(xyz[:, 2], 95) if len(xyz) else 'n/a'}")
    print("CMUSIM_RESULT " + json.dumps({"ref": str(dest), "key": key, "slug": slug, "name": out["name"],
                                         "points": out["pointCount"], "footprintArea": out["footprintArea"],
                                         "neighbors": len(neighbors), "ground": out["ground"]}))
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Export the modeling reference of one building (OSM + lidar).")
    ap.add_argument("key", help="OSM id, way/N or relation/N")
    ap.add_argument("slug", help="lower_snake_case building slug")
    ap.add_argument("--pad", type=float, default=25.0, help="context padding around the footprint (m)")
    ap.add_argument("--out", type=Path, default=None, help="output file (default blender/reference/<slug>/ref.json)")
    a = ap.parse_args()
    main(a.key, a.slug, a.pad, a.out)
