"""Bridges from OSM (bridge=yes highways/footways) with deck heights from lidar -> public/data/bridges.json.

The terrain is bare earth, so a bridge over a valley (Forbes Ave over Junction Hollow, the Pausch
footbridge) has nothing under the walker unless we build the deck. build_ground.py already skips
bridge ways (no road paint on the valley floor); this script builds the decks instead.

Deck elevation per 2 m station along the centreline: median z of lidar class-17 (bridge deck) returns
within 2.5 m, else the class-1 returns' upper surface near the line, else a straight line between the
abutments (DEM at the two ends). Smoothed, clamped to never dip below the ground at the ends.

Each deck: {"id", "name", "kind": road|cycleway|footway|steps, "width", "lanes",
            "path": [[x, y, z], ...], "parapet": [left: bool, right: bool]}   (z local, NAVD88 - ELEV_OFFSET)
Parapets go only on outer edges: a side that touches another deck ribbon (e.g. Forbes' bike lane next
to the carriageway) gets none.
Lighting (the Pausch Bridge's LED screen) comes from data/bridge_lights.json, keyed by OSM id, and is copied into
the deck as "lights". `uv run python build_bridges.py --lights-only` re-attaches it to the existing bridges.json
without reading the lidar.
"""
import json
import sys

import laspy
import numpy as np
import shapely
from shapely.geometry import Polygon
from pyproj import CRS, Transformer
from scipy.ndimage import median_filter
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, box

import rasters
from config import ELEV_OFFSET, LIDAR_DIR, LOCAL_CRS, OUT, RAW_AOI, ROOT, aoi_rect
from osm import OsmData, parse_length

WIDTH = {"primary": 12.0, "secondary": 10.5, "tertiary": 9.0, "residential": 8.0, "service": 5.0,
         "footway": 3.0, "path": 2.5, "cycleway": 2.0, "steps": 2.5, "pedestrian": 4.0}
KIND = {"footway": "footway", "path": "footway", "pedestrian": "footway", "steps": "steps", "cycleway": "cycleway"}
STATION = 2.0
MIN_CLEARANCE = 1.5   # m between deck and ground at the highest point; below this it's a culvert/at-grade
MIN_SPAN_FOR_SURFACE = 25.0  # only long spans read their deck from elevated returns; short ones (tree canopy risk) interpolate
CACHE = RAW_AOI / "points_bridge.npz"
LIGHTS = ROOT / "data" / "bridge_lights.json"


def attach_lights(decks):
    """Copy the data/bridge_lights.json entries (keyed by OSM id) into their decks as "lights"."""
    spec = json.loads(LIGHTS.read_text(encoding="utf-8")) if LIGHTS.exists() else {}
    for d in decks:
        d.pop("lights", None)
        lit = spec.get(d["id"])
        if lit:
            d["lights"] = {k: v for k, v in lit.items() if k not in ("name", "sources")}
            print(f"lights {d['id']:>16} {lit.get('name', '')}: default pattern {lit.get('pattern', 'rainbow')}")
    return decks


def bridge_points():
    """Class-17 (bridge deck) lidar returns in the AOI, cached (x, y, z NAVD88)."""
    if CACHE.exists():
        z = np.load(CACHE)
        return z["x"], z["y"], z["z"]
    xs, ys, zs = [], [], []
    for path in sorted(LIDAR_DIR.glob("*.laz")):
        with laspy.open(path) as f:
            tf = Transformer.from_crs(CRS.from_epsg(6346), LOCAL_CRS, always_xy=True)
            for ch in f.chunk_iterator(5_000_000):
                keep = np.asarray(ch.classification) == 17
                if not keep.any():
                    continue
                x, y = tf.transform(np.asarray(ch.x)[keep], np.asarray(ch.y)[keep])
                z = np.asarray(ch.z)[keep]
                m = rasters.inside_grid(x, y)
                xs.append(x[m]); ys.append(y[m]); zs.append(z[m])
    x = np.concatenate(xs) if xs else np.zeros(0)
    y = np.concatenate(ys) if ys else np.zeros(0)
    z = np.concatenate(zs) if zs else np.zeros(0)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, x=x, y=y, z=z)
    return x, y, z


def main():
    osm = OsmData()
    dem = rasters.load()["dem"]
    bx, by, bz = bridge_points()
    kd17 = cKDTree(np.stack([bx, by], 1)) if len(bx) else None
    import lidar_points
    pts = lidar_points.load()
    kd1 = cKDTree(np.stack([pts["x"], pts["y"]], 1)) if len(pts["x"]) else None
    aoi = box(*aoi_rect(rasters.PAD))
    bld = None
    bj = OUT / "buildings.json"
    if bj.exists():
        polys = [Polygon(p["outer"]).buffer(0.5) for b in json.loads(bj.read_text())["buildings"] for p in b["parts"]]
        bld = shapely.union_all([p for p in polys if p.is_valid and not p.is_empty])
        shapely.prepare(bld)

    decks = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if t.get("bridge") in (None, "no") or hw not in WIDTH:
            continue
        line = osm.way_line(w)
        if line is None or line.length < 3 or not line.intersects(aoi):
            continue
        width = parse_length(t.get("width")) or WIDTH[hw]
        n = max(int(line.length // STATION), 1)
        stations = [line.interpolate(min(i * STATION, line.length)) for i in range(n + 1)]
        if stations[-1].distance(Point(line.coords[-1])) > 0.01:
            stations.append(Point(line.coords[-1]))
        sx = np.array([p.x for p in stations]); sy = np.array([p.y for p in stations])
        z_end0 = float(rasters.sample(dem, sx[0], sy[0])); z_end1 = float(rasters.sample(dem, sx[-1], sy[-1]))
        lin = np.interp(np.arange(len(sx)), [0, len(sx) - 1], [z_end0, z_end1])
        zs, src17 = [], 0
        for i, (x, y) in enumerate(zip(sx, sy)):
            z = None
            if kd17 is not None:
                idx = kd17.query_ball_point([x, y], 2.5)
                if len(idx) >= 3:
                    z = float(np.median(bz[idx])); src17 += 1
            if z is None and kd1 is not None and line.length >= MIN_SPAN_FOR_SURFACE:
                # Unclassified decks (e.g. the Pausch footbridge, which also sits ~3 m off its OSM way):
                # take elevated returns (>2 m above bare earth) within 4 m and use their lower quartile —
                # the deck surface, below railings / lights / overhanging trees. Lawn points are < 2 m HAG.
                idx = np.asarray(kd1.query_ball_point([x, y], 4.0), dtype=int)
                if len(idx):
                    keep = pts["hag"][idx] > 2.0
                    if bld is not None:   # bridges end at buildings: their walls/roofs aren't deck
                        keep &= ~shapely.contains_xy(bld, pts["x"][idx], pts["y"][idx])
                    cand = pts["z"][idx][keep]
                    if len(cand) >= 5:
                        z = float(np.percentile(cand, 25))
            zs.append(lin[i] if z is None else z)
        zs = median_filter(np.array(zs), size=5, mode="nearest")
        # never sink into the abutments
        zs = np.maximum(zs, np.minimum(lin, np.array([rasters.sample(dem, x, y) for x, y in zip(sx, sy)])))
        decks.append({
            "id": f"way/{w['id']}", "name": t.get("name", ""), "kind": KIND.get(hw, "road"), "highway": hw,
            "width": round(width, 2), "lanes": t.get("lanes"),
            "path": [[round(float(x), 2), round(float(y), 2), round(float(z) - ELEV_OFFSET, 2)] for x, y, z in zip(sx, sy, zs)],
            "lidarStations": src17, "clearance": round(float(np.max(zs - np.array([rasters.sample(dem, x, y) for x, y in zip(sx, sy)]))), 1),
        })

    # culverts / at-grade "bridges" need no deck: the terrain already carries the path
    decks = [d for d in decks if d["clearance"] >= MIN_CLEARANCE]

    # parapets only on outer edges: a side gets none when most of its length runs alongside another
    # deck ribbon (Forbes' bike lane and footway beside the carriageway). A deck merely crossing the
    # end of a side (a crosswalk ramp) doesn't count.
    lines = [LineString([(p[0], p[1]) for p in d["path"]]) for d in decks]
    for i, d in enumerate(decks):
        l = lines[i]
        sides = []
        for side in (1, -1):
            off = l.offset_curve(side * (d["width"] / 2 + 0.8))
            samples = [off.interpolate(s) for s in np.arange(0, off.length + 0.01, 2.0)] or [off.interpolate(0.5, normalized=True)]
            near = 0
            for p in samples:
                if any(j != i and p.distance(lines[j]) < decks[j]["width"] / 2 + 0.5 for j in range(len(decks))):
                    near += 1
            sides.append(near / len(samples) < 0.5)
        d["parapet"] = sides
    attach_lights(decks)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bridges.json").write_text(json.dumps({"bridges": decks}, separators=(",", ":")))
    for d in decks:
        print(f"bridge {d['id']:>16} {d['kind']:8} {d['name'][:30]:30} len {lines[decks.index(d)].length:5.0f} m  "
              f"z {d['path'][0][2]:6.1f}..{d['path'][-1][2]:6.1f}  clearance {d['clearance']:5.1f} m  "
              f"class-17 stations {d['lidarStations']}/{len(d['path'])}  parapets {d['parapet']}")
    return decks


if __name__ == "__main__":
    if "--lights-only" in sys.argv:
        out = OUT / "bridges.json"
        data = json.loads(out.read_text())
        attach_lights(data["bridges"])
        out.write_text(json.dumps(data, separators=(",", ":")))
    else:
        main()
