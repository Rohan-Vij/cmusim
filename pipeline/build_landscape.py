"""Validate + merge hand-authored landscape specs -> public/data/landscape.json, public/data/trees.json.

Specs live in data/landscape/<area>.json (one per area, authored by landscaping agents
from Street View / Google Maps references). Schema (local frame metres, x east, y north):

{
  "area": "tepper_quad", "title": "...", "boundary": [[x,y],...], "references": [...], "notes": "...",
  "surfaces": [{"id", "type": SURFACE_TYPES, "polygon": [[x,y],...], "holes": [[...]]?}],
  "lines":    [{"id", "type": LINE_TYPES, "path": [[x,y],...], "height": m, "width": m, "closed": bool?}],
  "steps":    [{"id", "bottom": [[x,y],[x,y]], "top": [[x,y],[x,y]], "risers": n,
                "zBottom": local z?, "zTop": local z?, "material": "concrete"|"stone"|"brick"?}],
  "objects":  [{"id", "type": OBJECT_TYPES, "x", "y", "heading": deg?}
               | {"id", "type", "along": [[x,y],...], "spacing": m, "offset": m?}],
  "trees":    {"remove": ["t12" | {"x","y","radius"}], "edit": [{"id","h"?,"r"?,"kind"?}],
               "add": [{"x","y","h","r","kind": "deciduous"|"conifer"|"ornamental", "species"?}]}
}
Later specs win on overlap; surfaces are drawn in file order on top of OSM ground cover.
Exit code 1 on validation errors (warnings don't fail).
"""
import json
import math
import sys

import shapely
from shapely.geometry import LineString, Point, Polygon

from config import HALF_SIZE_M, OUT, RAW, ROOT

LANDSCAPE_DIR = ROOT / "data" / "landscape"

SURFACE_TYPES = {"lawn", "planting", "mulch", "pavers_light", "pavers_dark", "brick_pavers", "concrete",
                 "asphalt", "gravel", "stone", "water", "crosswalk", "sports", "wood_deck"}
LINE_TYPES = {"hedge", "wall", "seat_wall", "retaining_wall", "fence", "railing", "curb", "planter_edge", "bollard_row"}
OBJECT_TYPES = {"bench", "lamp", "bollard", "bike_rack", "trash", "planter", "table", "chair", "umbrella",
                "sign", "flagpole", "sculpture", "boulder", "shrub", "light_post_tall", "fire_hydrant", "bus_shelter",
                "traffic_signal", "kiosk", "bike_repair_station"}
TREE_KINDS = {"deciduous", "conifer", "ornamental"}


class Report:
    def __init__(self, area):
        self.area, self.errors, self.warnings = area, [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def _pts(v, n_min, rep, ctx):
    try:
        pts = [(float(p[0]), float(p[1])) for p in v]
    except Exception:
        rep.err(f"{ctx}: coordinates must be [[x,y],...]")
        return None
    if len(pts) < n_min:
        rep.err(f"{ctx}: needs at least {n_min} points")
        return None
    lim = HALF_SIZE_M + 40
    if any(abs(x) > lim or abs(y) > lim for x, y in pts):
        rep.err(f"{ctx}: point outside the world ({lim} m)")
    return pts


def load_buildings():
    path = OUT / "buildings.json"
    if not path.exists():
        return None
    polys = []
    for b in json.loads(path.read_text())["buildings"]:
        for p in b["parts"]:
            try:
                polys.append(Polygon(p["outer"]))
            except Exception:
                pass
    u = shapely.union_all(polys)
    shapely.prepare(u)
    return u


def validate(spec, buildings, rep):
    out = {"surfaces": [], "lines": [], "steps": [], "objects": []}
    ids = set()

    def uid(item, kind, k):
        i = item.get("id") or f"{kind}{k}"
        if i in ids:
            rep.err(f"duplicate id {i}")
        ids.add(i)
        return f"{spec['area']}:{i}"

    for k, s in enumerate(spec.get("surfaces", [])):
        ctx = f"surface {s.get('id', k)}"
        if s.get("type") not in SURFACE_TYPES:
            rep.err(f"{ctx}: type {s.get('type')!r} not in {sorted(SURFACE_TYPES)}")
            continue
        ring = _pts(s.get("polygon", []), 3, rep, ctx)
        holes = [_pts(h, 3, rep, ctx + " hole") for h in s.get("holes", [])]
        if ring is None or any(h is None for h in holes):
            continue
        poly = Polygon(ring, holes)
        if not poly.is_valid:
            rep.warn(f"{ctx}: self-intersecting polygon repaired")
            poly = poly.buffer(0)
        if poly.area < 0.2:
            rep.warn(f"{ctx}: tiny ({poly.area:.2f} mÂ²)")
        rings = []
        for g in getattr(poly, "geoms", [poly]):
            rings.append([list(map(lambda c: [round(c[0], 2), round(c[1], 2)], g.exterior.coords[:-1]))] +
                         [[[round(x, 2), round(y, 2)] for x, y in h.coords[:-1]] for h in g.interiors])
        for r in rings:
            out["surfaces"].append({"id": uid(s, "s", k), "type": s["type"], "rings": r})

    for k, l in enumerate(spec.get("lines", [])):
        ctx = f"line {l.get('id', k)}"
        if l.get("type") not in LINE_TYPES:
            rep.err(f"{ctx}: type {l.get('type')!r} not in {sorted(LINE_TYPES)}")
            continue
        path = _pts(l.get("path", []), 2, rep, ctx)
        if path is None:
            continue
        h, w = float(l.get("height", 0.9)), float(l.get("width", 0.4))
        max_h = 15 if l["type"] == "retaining_wall" else 6
        if not (0.05 <= h <= max_h) or not (0.02 <= w <= 4):
            rep.err(f"{ctx}: height {h} / width {w} out of range")
        if buildings is not None and LineString(path).within(buildings):
            rep.warn(f"{ctx}: entirely inside a building footprint")
        out["lines"].append({"id": uid(l, "l", k), "type": l["type"], "path": [[round(x, 2), round(y, 2)] for x, y in path],
                             "height": h, "width": w, "closed": bool(l.get("closed", False))})

    for k, s in enumerate(spec.get("steps", [])):
        ctx = f"steps {s.get('id', k)}"
        b, t = _pts(s.get("bottom", []), 2, rep, ctx + " bottom"), _pts(s.get("top", []), 2, rep, ctx + " top")
        n = int(s.get("risers", 0))
        if b is None or t is None:
            continue
        if not 1 <= n <= 80:
            rep.err(f"{ctx}: risers must be 1..80")
            continue
        item = {"id": uid(s, "st", k), "bottom": b[:2], "top": t[:2], "risers": n, "material": s.get("material", "concrete")}
        for key in ("zBottom", "zTop"):
            if key in s:
                item[key] = float(s[key])
        out["steps"].append(item)

    for k, o in enumerate(spec.get("objects", [])):
        ctx = f"object {o.get('id', k)}"
        if o.get("type") not in OBJECT_TYPES:
            rep.err(f"{ctx}: type {o.get('type')!r} not in {sorted(OBJECT_TYPES)}")
            continue
        base = {"id": uid(o, "o", k), "type": o["type"]}
        if "along" in o:
            path = _pts(o["along"], 2, rep, ctx)
            sp = float(o.get("spacing", 10))
            if path is None or sp <= 0.3:
                rep.err(f"{ctx}: needs along path and spacing > 0.3")
                continue
            line = LineString(path)
            off = float(o.get("offset", 0))
            d, j = sp / 2, 0
            while d <= line.length:
                p = line.interpolate(d)
                p2 = line.interpolate(min(d + 0.1, line.length))
                p1 = line.interpolate(max(d - 0.1, 0))
                hd = math.degrees(math.atan2(p2.x - p1.x, p2.y - p1.y))
                nx, ny = math.cos(math.radians(hd)), -math.sin(math.radians(hd))
                out["objects"].append({**base, "id": f"{base['id']}.{j}", "x": round(p.x + nx * off, 2),
                                       "y": round(p.y + ny * off, 2), "heading": round(hd + float(o.get("heading", 0)), 1)})
                d += sp
                j += 1
        else:
            try:
                x, y = float(o["x"]), float(o["y"])
            except Exception:
                rep.err(f"{ctx}: needs x, y (or along)")
                continue
            if buildings is not None and buildings.contains(Point(x, y)) and o["type"] not in ("sign", "lamp"):
                rep.warn(f"{ctx}: inside a building footprint at ({x:.1f}, {y:.1f})")
            out["objects"].append({**base, "x": round(x, 2), "y": round(y, 2), "heading": float(o.get("heading", 0))})
    return out


def apply_tree_edits(trees, spec, rep):
    t = spec.get("trees", {})
    by_id = {tr["id"]: tr for tr in trees}
    removed = set()
    for r in t.get("remove", []):
        if isinstance(r, str):
            if r not in by_id:
                rep.warn(f"tree remove: unknown id {r}")
            removed.add(r)
        else:
            c = Point(float(r["x"]), float(r["y"]))
            rad = float(r.get("radius", 2))
            removed |= {tr["id"] for tr in trees if Point(tr["x"], tr["y"]).distance(c) <= rad}
    for e in t.get("edit", []):
        tr = by_id.get(e.get("id"))
        if tr is None:
            rep.warn(f"tree edit: unknown id {e.get('id')}")
            continue
        for key in ("h", "r", "kind", "species"):
            if key in e:
                tr[key] = e[key]
        tr["edited"] = spec["area"]
    out = [tr for tr in trees if tr["id"] not in removed]
    for k, a in enumerate(t.get("add", [])):
        kind = a.get("kind", "deciduous")
        if kind not in TREE_KINDS:
            rep.err(f"tree add {k}: kind {kind!r} not in {sorted(TREE_KINDS)}")
            continue
        out.append({"id": f"{spec['area']}:t{k}", "x": float(a["x"]), "y": float(a["y"]), "h": float(a.get("h", 8)),
                    "r": float(a.get("r", 3)), "kind": kind, "species": a.get("species"), "added": spec["area"]})
    return out, len(removed)


def main(only=None):
    raw_trees = RAW / "trees.json"
    trees = json.loads(raw_trees.read_text())["trees"] if raw_trees.exists() else []
    buildings = load_buildings()
    merged = {"surfaces": [], "lines": [], "steps": [], "objects": [], "areas": []}
    failed = False
    specs = sorted(LANDSCAPE_DIR.glob("*.json")) if LANDSCAPE_DIR.exists() else []
    for path in specs:
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec.setdefault("area", path.stem)
        rep = Report(spec["area"])
        part = validate(spec, buildings, rep)
        trees, nrem = apply_tree_edits(trees, spec, rep)
        for k in ("surfaces", "lines", "steps", "objects"):
            merged[k] += part[k]
        merged["areas"].append({"area": spec["area"], "title": spec.get("title", ""), "boundary": spec.get("boundary", [])})
        print(f"[{spec['area']}] {len(part['surfaces'])} surfaces, {len(part['lines'])} lines, {len(part['steps'])} steps, "
              f"{len(part['objects'])} objects, trees -{nrem} +{len(spec.get('trees', {}).get('add', []))}")
        for w in rep.warnings:
            print(f"  warn: {w}")
        for e in rep.errors:
            print(f"  ERROR: {e}")
        failed |= bool(rep.errors)
    (OUT / "landscape.json").write_text(json.dumps(merged, separators=(",", ":")))
    (OUT / "trees.json").write_text(json.dumps({"source": "lidar CHM + landscape specs", "trees": trees}, separators=(",", ":")))
    print(f"landscape: {len(specs)} spec(s); {len(trees)} trees after edits")
    return not failed


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
