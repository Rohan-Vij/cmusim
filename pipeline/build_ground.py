"""Ground cover polygons for the terrain texture -> public/data/ground.json.

Each feature: {"cls": <class>, "rings": [[ [x,y], ... ], ...]} (first ring outer, rest holes),
drawn in list order (later on top). Linear highways are buffered to typical widths.
"""
import json

from shapely.geometry import box
from shapely.geometry.polygon import orient

import rasters
from config import HALF_SIZE_M, OUT
from osm import OsmData, parse_length, polygons_of

HIGHWAY_WIDTH = {
    "primary": 13.0, "secondary": 11.0, "tertiary": 9.0, "residential": 7.5, "unclassified": 7.0,
    "service": 5.0, "living_street": 6.0, "pedestrian": 6.0,
    "footway": 2.5, "path": 2.0, "cycleway": 2.5, "steps": 2.5, "track": 3.0,
}
PAVED_PATH = {"footway", "path", "cycleway", "steps", "pedestrian"}
ORDER = ["grass", "forest", "scrub", "sand", "water", "paved_area", "parking", "pitch",
         "road", "sidewalk", "path", "steps"]


def classify_area(t):
    lu, le, na, am = t.get("landuse"), t.get("leisure"), t.get("natural"), t.get("amenity")
    if am == "parking" or t.get("parking"):
        return "parking"
    if le in ("pitch", "track"):
        return "pitch"
    if le in ("park", "garden", "recreation_ground", "common") or lu in ("grass", "recreation_ground", "meadow", "village_green", "cemetery"):
        return "grass"
    if na in ("wood",) or lu == "forest":
        return "forest"
    if na in ("scrub", "heath"):
        return "scrub"
    if na in ("water",) or lu in ("reservoir", "basin"):
        return "water"
    if na in ("sand", "beach"):
        return "sand"
    if "area:highway" in t or t.get("highway") in ("pedestrian",) and t.get("area") == "yes" or le == "plaza" or t.get("place") == "square":
        return "paved_area"
    return None


def main():
    osm = OsmData()
    lim = HALF_SIZE_M + rasters.PAD
    clip = box(-lim, -lim, lim, lim)
    feats = []

    def add(cls, geom):
        geom = geom.intersection(clip)
        for p in polygons_of(geom):
            if p.area < 0.5:
                continue
            p = orient(p.simplify(0.15), 1.0)
            rings = [list(p.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in p.interiors]
            feats.append({"cls": cls, "rings": [[[round(x, 2), round(y, 2)] for x, y in r] for r in rings]})

    for w in osm.ways.values():
        t = w.get("tags", {})
        if "building" in t or "building:part" in t:
            continue
        cls = classify_area(t)
        hw = t.get("highway")
        if cls and w["nodes"][0] == w["nodes"][-1]:
            g = osm.way_polygon(w)
            if g is not None:
                add(cls, g)
        elif hw in HIGHWAY_WIDTH and t.get("area") != "yes" and t.get("tunnel") not in ("yes", "building_passage") \
                and t.get("layer", "0") in ("0", "") :
            line = osm.way_line(w)
            if line is None:
                continue
            width = parse_length(t.get("width")) or HIGHWAY_WIDTH[hw]
            lcls = "steps" if hw == "steps" else ("path" if hw in PAVED_PATH else "road")
            if lcls == "path" and t.get("footway") == "sidewalk":
                lcls = "sidewalk"
            add(lcls, line.buffer(width / 2, cap_style="flat" if lcls == "road" else "round", join_style="round"))
    for r in osm.rels.values():
        t = r.get("tags", {})
        if t.get("type") == "multipolygon" and "building" not in t:
            cls = classify_area(t)
            if cls:
                g = osm.relation_polygon(r)
                if g is not None:
                    add(cls, g)
    feats.sort(key=lambda f: ORDER.index(f["cls"]))
    (OUT / "ground.json").write_text(json.dumps({"features": feats}, separators=(",", ":")))
    counts = {}
    for f in feats:
        counts[f["cls"]] = counts.get(f["cls"], 0) + 1
    print(f"ground: {len(feats)} features {counts}")


if __name__ == "__main__":
    main()
