"""Parked cars in the surface parking lots -> public/data/parked_cars.json (src/parking reads it).

Stalls come from, in order of trust:
  painted    the `parking` rows of the landscape specs (data/landscape/*.json: the stall lines streets.ts draws);
             one stall between each pair of lines, the same math as build_landscape.py
  rows       hand-authored rows in data/parking.json (`rows`: an aisle centre line, the side(s) it serves, the
             stall angle), measured on the 2024 lidar's car-height returns and checked against aerial imagery
  aisles     OSM `service=parking_aisle` ways inside the lot: a row of stalls on each side of every aisle
  axis       lots without either: double-loaded rows along the lot's long axis (minimum rotated rectangle),
             2 x DEPTH + AISLE per module; `layout: "row"` lays one row on the lot's centre line instead
data/parking.json names the lots and sets the layout per lot (see its `about`). Multi-storey, underground and
rooftop lots are skipped: their insides aren't modelled.

A candidate stall is kept only if its rectangle lies inside the lot (shrunk by EDGE), off every drive lane (the
lot's own aisles, service roads, streets, entrances), footway, building, tree trunk, low lidar structure (sheds,
kiosks, small trees: DSM - DEM between LOW_MIN and LOW_MAX m), landscape line (walls, hedges, curbs, fences), site
object, OSM lamp / pole / bollard and the buggy race corridor (data/race/course.json, RACE_MARGIN m past the road
edge), on paved ground (the top-most ground class), and clear of the stalls placed before it. Each row centres its
stalls in every free run along the aisle.

Each stall then gets a car, seeded by the stall id (blake2b), so every load and every player sees the same cars:
type (TYPES, weighted; a shorter type where a long one would hit a neighbour or an obstacle), colour (PALETTE,
weighted like the US fleet), nose-in or backed in (angled stalls are always nose-in), a pull-in gap, a small
sideways offset and yaw, and an occupancy threshold u in [0, 1): the runtime parks a car where
u < occupancy(lot) x f(lot kind, time of day), so a stall fills and empties at one stable moment and never flickers.

Output (x east, y north, local m; headings compass degrees, 0 = north, clockwise):
  {version, about, types: [{id, length, width, height}], palette: [hex], fields: [...],
   lots: [{id, name, kind, occupancy, stalls, source}],
   stalls: [[sx, sy, sh, sw, sd, lot, type, colour, x, y, heading, u], ...]}
  s* = the stall (centre, the heading pointing into it from its aisle, width, depth);
  x, y, heading = the car's centre and the way its nose points.

  cd pipeline && uv run python build_parking.py      (after build_landscape.py and build_trees.py)
    --report        also prints the lidar check per lot (share of car-height returns that fall inside a stall)
    --debug <json>  writes every rejected candidate stall with its reason (for plotting a lot)
"""
import hashlib
import json
import math
import sys
from collections import Counter

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

import rasters
from config import OUT, ROOT, in_aoi
from osm import OsmData

CONFIG = ROOT / "data" / "parking.json"
LANDSCAPE_DIR = ROOT / "data" / "landscape"
COURSE = ROOT / "data" / "race" / "course.json"
OUT_FILE = OUT / "parked_cars.json"

STALL, DEPTH, AISLE = 2.6, 5.2, 7.0
PAR_W, PAR_D = 2.4, 6.4   # a parallel-parking bay: across, along the kerb
EDGE = 0.3            # m kept clear inside the lot outline
STEP = 0.25           # m, search step along a row
RACE_MARGIN = 2.0     # m past the race road's edge
TRUNK_CLEAR = 1.0     # m between a stall and a trunk (lot trees stand in curbed islands about a stall wide)
LOW_MIN, LOW_MAX = 2.9, 4.8   # m above the DEM: low structures and small crowns (vans and trucks are rarely > 2.8 m)
PAVED = {"parking", "road", "paved_area", "asphalt", "concrete", "crosswalk"}
SIDE_TAG = {-1: "L", 1: "R", 0: "C"}
NO_OBSTACLE = {"wheel_stop", "drain", "manhole", "lettering", "banner", "parking_meter"}
KINDS = ("commuter", "resident", "visitor")

# generic body types: (id, length, width, height, weight); src/parking/models.ts builds the bodies to these sizes
TYPES = [
    ("compact", 4.55, 1.80, 1.44, 15),
    ("sedan", 4.88, 1.84, 1.45, 23),
    ("hatchback", 4.28, 1.79, 1.47, 10),
    ("small_suv", 4.60, 1.86, 1.66, 24),
    ("large_suv", 5.02, 1.98, 1.78, 16),
    ("pickup", 5.35, 1.98, 1.86, 12),
]
# shorter fall-backs when a type doesn't fit
SHORTER = {"pickup": "large_suv", "large_suv": "small_suv", "sedan": "compact", "small_suv": "compact", "compact": "hatchback"}
PALETTE = [  # (hex, weight): white, black, greys and silvers lead; some blue and red; the odd green, beige, brown
    ("#e9eae8", 14), ("#f4f3ee", 8), ("#16181b", 13), ("#0c0d0f", 7), ("#5b5f64", 9), ("#3e4246", 7), ("#80858a", 5),
    ("#a9adb1", 8), ("#c3c6c9", 4), ("#1f3a66", 5), ("#2f5d8f", 3), ("#7c1418", 4), ("#a3191f", 3), ("#2c4a3a", 1.2),
    ("#b9a98a", 1.3), ("#5a4636", 0.8), ("#8a8f7a", 0.7),
]


def h01(*key):
    """Deterministic hash of the key to [0, 1)."""
    d = hashlib.blake2b("|".join(str(k) for k in key).encode(), digest_size=8).digest()
    return int.from_bytes(d, "little") / 2 ** 64


def pick(weights, u):
    t = u * sum(weights)
    for i, w in enumerate(weights):
        t -= w
        if t < 0:
            return i
    return len(weights) - 1


def rect(cx, cy, vx, vy, w, d):
    """Oriented rectangle: centre, unit `into` direction (depth axis), width w across, depth d along v."""
    rx, ry = vy, -vx
    hw, hd = w / 2, d / 2
    return Polygon([(cx + vx * hd + rx * hw, cy + vy * hd + ry * hw), (cx + vx * hd - rx * hw, cy + vy * hd - ry * hw),
                    (cx - vx * hd - rx * hw, cy - vy * hd - ry * hw), (cx - vx * hd + rx * hw, cy - vy * hd + ry * hw)])


def compass(vx, vy):
    return round((math.degrees(math.atan2(vx, vy)) + 360) % 360, 2)


class Ground:
    """Top-most ground class at a point: landscape surfaces over ground.json (which is drawn in order)."""

    def __init__(self):
        g = json.loads((OUT / "ground.json").read_text())
        land = json.loads((OUT / "landscape.json").read_text())
        layers = [(f["cls"], f["rings"]) for f in g["features"]]
        layers += [(s["type"], s.get("rings") or [s.get("polygon")]) for s in land["surfaces"]]
        self.polys, self.cls = [], []
        for cls, rings in layers:
            try:
                p = Polygon(rings[0], rings[1:]) if rings and rings[0] else None
                if p is not None and not p.is_valid:
                    p = p.buffer(0)
            except Exception:
                p = None
            if p is not None and not p.is_empty:
                self.polys.append(p)
                self.cls.append(cls)
        self.tree = STRtree(self.polys)

    def at(self, x, y):
        pt = Point(x, y)
        hits = [i for i in self.tree.query(pt) if self.polys[i].covers(pt)]
        return self.cls[max(hits)] if hits else None


class Space:
    """Everything a stall must keep clear of, with the reason a candidate fails."""

    def __init__(self, o):
        hard, drive = [], []   # hard: never under a car; drive: never a stall on it
        tags = []
        bj = json.loads((OUT / "buildings.json").read_text())
        for b in bj["buildings"]:
            for p in b["parts"]:
                if len(p.get("outer") or []) >= 3:
                    pg = Polygon(p["outer"])
                    hard.append((pg if pg.is_valid else pg.buffer(0)).buffer(0.4))
                    tags.append("building")
        self.trees = json.loads((OUT / "trees.json").read_text())["trees"]
        for t in self.trees:
            r = min(0.55, max(0.12, (0.06 if t.get("kind") == "conifer" else 0.075) * t.get("r", 2)))
            hard.append(Point(t["x"], t["y"]).buffer(r + TRUNK_CLEAR, 8))
            tags.append("trunk")
        land = json.loads((OUT / "landscape.json").read_text())
        for ln in land["lines"]:
            if len(ln["path"]) >= 2:
                pts = ln["path"] + ([ln["path"][0]] if ln.get("closed") else [])
                hard.append(LineString(pts).buffer(ln.get("width", 0.3) / 2 + 0.25, cap_style="flat"))
                tags.append(f"line:{ln.get('type', '?')}")
        for ob in land["objects"]:
            if "x" in ob and ob["type"] not in NO_OBSTACLE:
                sz = ob.get("size")
                rr = 0.6 if not sz else max(0.6, math.hypot(sz[0], sz[1]) / 2 + 0.3)
                hard.append(Point(ob["x"], ob["y"]).buffer(rr, 8))
                tags.append(f"object:{ob['type']}")
        for st in land["steps"] + land.get("ramps", []):
            hard.append(shapely.MultiPoint(st["bottom"] + st["top"]).convex_hull.buffer(0.5))
            tags.append("steps")
        streets = json.loads((OUT / "streets.json").read_text())
        for cr in streets["curbs"]:
            if len(cr["path"]) >= 2:
                hard.append(LineString(cr["path"]).buffer(0.35))
                tags.append("curb")
        dtags = []
        for r in streets["roads"]:
            drive.append(LineString(r["path"]).buffer(r.get("width", 7) / 2 + 0.3))
            dtags.append("road")
        self.aisles = []
        for w in o.ways.values():
            t = w.get("tags", {})
            hw = t.get("highway")
            if not hw:
                continue
            ln = o.way_line(w)
            if ln is None:
                continue
            if t.get("service") == "parking_aisle":
                self.aisles.append((w["id"], ln))
            elif hw in ("footway", "path", "pedestrian", "steps", "cycleway"):
                drive.append(ln.buffer(1.0))
                dtags.append(f"footway:{w['id']}")
            elif hw not in ("construction", "proposed"):
                drive.append(ln.buffer(3.3 if hw == "service" else 4.5))
                dtags.append(f"highway:{hw}:{w['id']}")
        for n in o.nodes.values():
            t = n.get("tags") or {}
            if t.get("highway") == "street_lamp" or t.get("man_made") in ("utility_pole", "mast") \
                    or t.get("power") == "pole" or t.get("barrier") in ("bollard", "gate", "lift_gate"):
                x, y = o.xy(n["id"])
                hard.append(Point(x, y).buffer(0.6, 8))
                tags.append("pole")
        course = json.loads(COURSE.read_text())
        cpts, cw = course["points"], course["width"]
        for i in range(len(cpts) - 1):
            hw = max(cw[i], cw[i + 1]) / 2 + RACE_MARGIN
            drive.append(LineString([cpts[i][:2], cpts[i + 1][:2]]).buffer(hw))
            dtags.append("race")
        self.hard, self.hard_tags, self.hard_tree = hard, tags, STRtree(hard)
        self.drive, self.drive_tags, self.drive_tree = drive, dtags, STRtree(drive)
        r = rasters.load()
        self.nd = r["dsm"] - r["dem"]
        self.ground = Ground()

    def hit(self, poly, drive=True, ignore=()):
        """The first obstacle `poly` touches, as a reason string, else None. `ignore`: OSM way ids (footways
        and service roads painted across a lot) that don't block stalls."""
        for i in self.hard_tree.query(poly):
            if self.hard[i].intersects(poly):
                return self.hard_tags[i]
        if drive:
            for i in self.drive_tree.query(poly):
                if self.drive[i].intersects(poly):
                    tag = self.drive_tags[i]
                    if ignore and tag.rsplit(":", 1)[-1] in ignore:
                        continue
                    return tag
        return None

    def low_structure(self, poly):
        """Lidar cells under the stall that stand LOW_MIN..LOW_MAX m off the ground (sheds, kiosks, small crowns)."""
        x0, y0, x1, y1 = poly.bounds
        i0 = max(int(math.floor((x0 - rasters.X0) / rasters.CELL)), 0)
        i1 = min(int(math.ceil((x1 - rasters.X0) / rasters.CELL)), self.nd.shape[1] - 1)
        j0 = max(int(math.floor((y0 - rasters.Y0) / rasters.CELL)), 0)
        j1 = min(int(math.ceil((y1 - rasters.Y0) / rasters.CELL)), self.nd.shape[0] - 1)
        n = 0
        inner = poly.buffer(-0.4)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                v = self.nd[j, i]
                if LOW_MIN < v < LOW_MAX and inner.contains(Point(rasters.X0 + i * rasters.CELL, rasters.Y0 + j * rasters.CELL)):
                    n += 1
        return n >= 2

    def paved(self, poly, k=0.8, extra=()):
        """The centre and the corners pulled `k` of the way out stand on a paved ground class (or one of `extra`)."""
        c = poly.centroid
        xs = list(poly.exterior.coords)[:4]
        for x, y in [(c.x, c.y)] + [(c.x + (px - c.x) * k, c.y + (py - c.y) * k) for px, py in xs]:
            cls = self.ground.at(x, y)
            if cls not in PAVED and cls not in extra:
                return False
        return True


def painted_rows():
    """Stall rectangles of every landscape-spec `parking` row: (row id, [(cx, cy, vx, vy, w, d), ...])."""
    rows = []
    for path in sorted(LANDSCAPE_DIR.glob("*.json")):
        spec = json.loads(path.read_text())
        for k, p in enumerate(spec.get("parking", []) or []):
            pid = f"{path.stem}:{p.get('id', k)}"
            line = LineString(p["along"])
            stall, depth = float(p.get("stall", 2.7)), float(p.get("depth", 5.5))
            ang = math.radians(float(p.get("angle", 90.0)))
            side = -1 if p.get("side", "left") == "right" else 1
            spacing = stall / math.sin(ang)
            count = int(p.get("count", max(int(line.length / spacing), 1)))
            out = []
            for j in range(count):
                d = (j + 0.5) * spacing
                if d > line.length:
                    break
                q = line.interpolate(d)
                a, b = line.interpolate(max(d - 0.1, 0)), line.interpolate(min(d + 0.1, line.length))
                tx, ty = b.x - a.x, b.y - a.y
                tl = math.hypot(tx, ty) or 1
                tx, ty = tx / tl, ty / tl
                nx, ny = -ty * side, tx * side
                vx, vy = math.cos(ang) * tx + math.sin(ang) * nx, math.cos(ang) * ty + math.sin(ang) * ny
                # the stall is the parallelogram between lines j and j+1 (`stall` apart across v); the car-sized
                # rectangle sits mid-depth: across the lines it is `stall` wide, along them `depth` deep
                cx = q.x + vx * depth / 2
                cy = q.y + vy * depth / 2
                out.append((cx, cy, vx, vy, stall, depth))
            rows.append((pid, out))
    return rows


def load_lots(o, cfg):
    lot_cfg = {l["osm"]: l for l in cfg["lots"]}
    lots = []
    for kind, table in (("way", o.ways), ("relation", o.rels)):
        for e in table.values():
            t = e.get("tags", {})
            if t.get("amenity") != "parking":
                continue
            oid = f"{kind}/{e['id']}"
            poly = o.way_polygon(e) if kind == "way" else o.relation_polygon(e)
            if poly is None:
                continue
            c = poly.centroid
            if not in_aoi(c.x, c.y):
                continue
            lc = lot_cfg.get(oid, {})
            if t.get("parking") in ("multi-storey", "underground", "rooftop") or lc.get("skip"):
                continue
            if "grow" in lc:   # the OSM outline stops short of stalls the imagery and lidar show
                poly = poly.union(unary_union([Polygon(g) for g in lc["grow"]])).buffer(0)
            lots.append({"id": oid, "poly": poly, "tags": t, "cfg": lc, "name": lc.get("name") or t.get("name") or oid})
    lots.sort(key=lambda l: l["id"])
    return lots


def row_lines(lot, space, w_st, d_st, ai):
    """(row id, aisle centre line, sides, aisle width, source) for the lot's automatic layout."""
    lc, poly = lot["cfg"], lot["poly"]
    rows = []
    for k, r in enumerate(lc.get("rows", [])):
        sides = {"left": (1,), "right": (-1,), "both": (-1, 1)}[r.get("side", "both")]
        par = bool(r.get("parallel"))
        rows.append((r.get("id", f"h{k}"), LineString(r["line"]), (0,) if par else sides, 0.0 if par else float(r.get("aisle", ai)),
                     "rows", float(r.get("angle", lc.get("angle", 90))), float(r.get("lean", lc.get("lean", 1))), par))
    if lc.get("rows") and not lc.get("auto_rows", False):
        return rows
    angle, lean = float(lc.get("angle", 90)), float(lc.get("lean", 1))
    mine = [(aid, ln.intersection(poly.buffer(4))) for aid, ln in space.aisles if ln.intersects(poly)]
    mine = [(aid, g) for aid, g in mine if not g.is_empty and aid not in set(lc.get("ignore_aisles", []))]
    layout = lc.get("layout", "aisles" if mine else "rows")
    mrr = list(poly.minimum_rotated_rectangle.exterior.coords)
    e1 = (mrr[1][0] - mrr[0][0], mrr[1][1] - mrr[0][1])
    e2 = (mrr[2][0] - mrr[1][0], mrr[2][1] - mrr[1][1])
    long_e, short_e = (e1, e2) if math.hypot(*e1) >= math.hypot(*e2) else (e2, e1)
    L, W = math.hypot(*long_e), math.hypot(*short_e)
    ax = (long_e[0] / L, long_e[1] / L)
    if "axis" in lc:  # compass degrees of the reference axis
        a = math.radians(lc["axis"])
        ax = (math.sin(a), math.cos(a))
    ctr = poly.minimum_rotated_rectangle.centroid
    nrm = (-ax[1], ax[0])

    def line_at(off):
        return LineString([(ctr.x + nrm[0] * off - ax[0] * L / 2, ctr.y + nrm[1] * off - ax[1] * L / 2),
                           (ctr.x + nrm[0] * off + ax[0] * L / 2, ctr.y + nrm[1] * off + ax[1] * L / 2)])

    if layout == "aisles":
        for aid, g in mine:
            for part in getattr(g, "geoms", [g]):
                if part.geom_type != "LineString":
                    continue
                cs = list(part.simplify(0.6).coords)
                for s in range(len(cs) - 1):
                    seg = LineString([cs[s], cs[s + 1]])
                    if seg.length >= w_st:
                        rows.append((f"a{aid}.{s}", seg, (-1, 1), ai, "osm-aisles", angle, lean, False))
    elif layout == "row":
        rows.append(("c", line_at(0.0), (0,), 0.0, "centre-row", angle, lean, False))
    elif layout == "rows":
        module = 2 * d_st + ai
        m = int(W // module)
        if m == 0 and W >= d_st + ai:   # one single-loaded aisle along the long side
            rows.append(("r0", line_at(-W / 2 + d_st + ai / 2 + (W - d_st - ai) / 2), (-1,), ai, "long-axis-rows", angle, lean, False))
        for k in range(m):
            rows.append((f"r{k}", line_at(-W / 2 + (W - m * module) / 2 + d_st + ai / 2 + k * module), (-1, 1), ai,
                         "long-axis-rows", angle, lean, False))
    return rows, ax


def layout_lot(li, lot, space, painted, placed, debug):
    """Stalls of one lot (dicts), appended after the painted ones; `placed` holds every stall polygon so far."""
    lc, poly = lot["cfg"], lot["poly"]
    inner = poly.buffer(-EDGE)
    excl = [Polygon(e).buffer(0) for e in lc.get("exclude", [])]
    local = [p for p in placed if p.intersects(poly.buffer(10))]
    stalls, sources = [], []
    rejected = debug.setdefault(lot["id"], []) if debug is not None else None
    why = Counter()

    def reject(rp, reason, cx, cy, vx, vy, w, d):
        why[reason] += 1
        if rejected is not None:
            rejected.append([round(cx, 2), round(cy, 2), compass(vx, vy), round(w, 2), round(d, 2), reason])

    for pid, row in painted:
        if not any(poly.buffer(3).contains(Point(s[0], s[1])) for s in row):
            continue
        sources.append("painted")
        for k, (cx, cy, vx, vy, w, d) in enumerate(row):
            if not poly.buffer(3).contains(Point(cx, cy)):
                continue
            rp = rect(cx, cy, vx, vy, w - 0.05, d - 0.1)
            r = space.hit(rect(cx, cy, vx, vy, 1.8, 4.4), drive=False)
            if r:
                reject(rp, r, cx, cy, vx, vy, w, d)
                continue
            stalls.append({"id": f"{pid}#{k}", "lot": li, "c": (cx, cy), "v": (vx, vy), "w": w, "d": d, "angled": False,
                           "poly": rp})
            local.append(rp)
    paint_zone = unary_union([s["poly"].buffer(1.0) for s in stalls]) if stalls else None

    if lc.get("auto", True):
        w_st, d_st, ai = float(lc.get("stall", STALL)), float(lc.get("depth", DEPTH)), float(lc.get("aisle", AISLE))
        got = row_lines(lot, space, w_st, d_st, ai)
        rows, ax = (got if isinstance(got, tuple) else (got, None))
        if ax is None:
            ax = (1.0, 0.0)
        extra = excl + ([paint_zone] if paint_zone is not None else [])
        # drive lanes of this lot's own aisles keep stalls out of every aisle
        extra += [ln.buffer(a_w / 2 - 0.1, cap_style="flat") for _, ln, _, a_w, _, _, _, _ in rows if a_w > 0]
        rows.sort(key=lambda r: (r[4] != "rows", -r[1].length))

        ignore = {str(w) for w in lc.get("ignore_ways", [])}
        paved_extra = set(lc.get("paved", []))

        loose = poly.buffer(2.5)   # hand-authored rows are measured: they may run past a tight OSM outline

        def free(rp, hand=False):
            if not rp.within(loose if hand else inner):
                return "edge"
            r = space.hit(rp, ignore=ignore)
            if r:
                return r
            if any(g.intersects(rp) for g in extra):
                return "aisle/exclude"
            if any(p.intersects(rp) for p in local):
                return "stall"
            if not space.paved(rp, 0.5 if hand else 0.8, paved_extra):
                return "unpaved"
            if space.low_structure(rp):
                return "lidar-structure"
            return None

        for rid, seg, sides, a_w, src, angle_deg, lean, par in rows:
            sources.append(src)
            angle = math.radians(angle_deg)
            (x0, y0), (x1, y1) = seg.coords[0], seg.coords[-1]
            tl = seg.length
            tx, ty = (x1 - x0) / tl, (y1 - y0) / tl
            # every automatic row runs the same way along the lot's reference axis (angled stalls lean lot-wide);
            # a hand-authored row keeps its own direction
            if src != "rows" and tx * ax[0] + ty * ax[1] < 0:
                x0, y0, x1, y1, tx, ty = x1, y1, x0, y0, -tx, -ty
            hand = src == "rows"
            w_row, d_row = (PAR_W, PAR_D) if par else (w_st, d_st)
            for side in sides:
                nx, ny = (-ty, tx) if side >= 0 else (ty, -tx)
                if par:
                    vx, vy = tx, ty
                    spacing = PAR_D
                elif abs(angle - math.pi / 2) < 1e-3:
                    vx, vy = nx, ny
                    spacing = w_st
                else:
                    ca, sa = math.cos(angle), math.sin(angle) * lean
                    ux, uy = tx * ca - ty * sa, tx * sa + ty * ca   # the axis rotated CCW by lean x angle
                    if ux * nx + uy * ny < 0:
                        ux, uy = -ux, -uy
                    vx, vy = ux, uy
                    spacing = w_st / max(0.3, abs(vx * nx + vy * ny))
                # depth of the stall rectangle measured across the aisle
                across = d_row * abs(vx * nx + vy * ny) + w_row * abs(vx * tx + vy * ty)
                off = (a_w / 2 + across / 2) if side != 0 else 0.0
                n_steps = int(tl / STEP) + 1
                ok = []
                for i in range(n_steps):
                    t = i * STEP
                    cx, cy = x0 + tx * t + nx * off, y0 + ty * t + ny * off
                    ok.append(free(rect(cx, cy, vx, vy, w_row - 0.05, d_row - 0.1), hand) is None)
                # free runs -> stalls centred in each run, re-checked against the ones just placed
                i = k = 0
                while i < n_steps:
                    if not ok[i]:
                        if i % int(round(w_row / STEP)) == 0:
                            t = i * STEP
                            cx, cy = x0 + tx * t + nx * off, y0 + ty * t + ny * off
                            reject(None, free(rect(cx, cy, vx, vy, w_row - 0.05, d_row - 0.1), hand) or "?", cx, cy, vx, vy, w_row, d_row)
                        i += 1
                        continue
                    j = i
                    while j + 1 < n_steps and ok[j + 1]:
                        j += 1
                    run = (j - i) * STEP
                    n = int(run // spacing) + 1
                    start = i * STEP + (run - (n - 1) * spacing) / 2
                    for q in range(n):
                        t = start + q * spacing
                        cx, cy = x0 + tx * t + nx * off, y0 + ty * t + ny * off
                        rp = rect(cx, cy, vx, vy, w_row - 0.05, d_row - 0.1)
                        if free(rp, hand) is not None:
                            continue
                        stalls.append({"id": f"{lot['id']}:{rid}:{SIDE_TAG[side]}{k}", "lot": li, "c": (cx, cy),
                                       "v": (vx, vy), "w": w_row, "d": d_row, "parallel": par,
                                       "angled": not par and abs(angle - math.pi / 2) > 1e-3, "poly": rp})
                        k += 1
                        local.append(rp)
                    i = j + 1
    return stalls, sources, why


def assign_cars(stalls, space):
    """A car per stall (type, back-in, gap, offsets), shortened or straightened until no two cars or a car and an
    obstacle overlap; returns (cars, keep flags)."""
    tw = [t[4] for t in TYPES]
    types = {t[0]: t for t in TYPES}
    cars = []
    for s in stalls:
        sid = s["id"]
        ty = TYPES[pick(tw, h01(sid, "type"))][0]
        back_in = (not s["angled"]) and h01(sid, "backin") < (0.5 if s.get("parallel") else 0.18)
        gap = (0.5 + 0.4 * h01(sid, "gap")) if s.get("parallel") else 0.15 + 0.45 * h01(sid, "gap")
        side = (h01(sid, "side") - 0.5) * 0.36
        yaw = (h01(sid, "yaw") - 0.5) * 2 * (2.5 if not s["angled"] else 1.5)
        cars.append({"type": ty, "back": back_in, "gap": gap, "side": side, "yaw": yaw})

    def footprint(s, c):
        _, L, Wd, _, _ = types[c["type"]]
        vx, vy = s["v"]
        # nose-in: the nose sits `gap` short of the stall's head; backed in: the tail does
        along = s["d"] / 2 - c["gap"] - L / 2
        rx, ry = vy, -vx
        cx = s["c"][0] + vx * along + rx * c["side"]
        cy = s["c"][1] + vy * along + ry * c["side"]
        a = math.radians(c["yaw"])
        fx, fy = vx * math.cos(a) - vy * math.sin(a), vx * math.sin(a) + vy * math.cos(a)
        hx, hy = (-fx, -fy) if c["back"] else (fx, fy)
        return cx, cy, hx, hy, rect(cx, cy, fx, fy, Wd + 0.1, L + 0.1)

    def bad(i, fps, tr):
        return any(j != i and fps[j].intersects(fps[i]) for j in tr.query(fps[i])) or space.hit(fps[i], drive=False)

    for _ in range(5):
        fps = [footprint(s, c)[4] for s, c in zip(stalls, cars)]
        tr = STRtree(fps)
        changed = 0
        for i, (s, c) in enumerate(zip(stalls, cars)):
            if not bad(i, fps, tr):
                continue
            changed += 1
            if c["side"] or c["yaw"]:
                c["side"], c["yaw"] = 0.0, 0.0
            elif c["type"] in SHORTER:
                c["type"] = SHORTER[c["type"]]
            else:
                c["gap"] = max(0.05, (s["d"] - types[c["type"]][1]) / 2)
        if not changed:
            break
    fps = [footprint(s, c)[4] for s, c in zip(stalls, cars)]
    tr = STRtree(fps)
    keep = [not bad(i, fps, tr) for i in range(len(stalls))]
    return cars, keep, footprint


def main(report=False, debug_path=None):
    cfg = json.loads(CONFIG.read_text())
    o = OsmData()
    lots = load_lots(o, cfg)
    space = Space(o)
    painted = painted_rows()
    debug = {} if debug_path else None

    stalls, placed, lot_out = [], [], []
    for li, lot in enumerate(lots):
        st, sources, why = layout_lot(li, lot, space, painted, placed, debug)
        stalls += st
        placed += [s["poly"] for s in st]
        kind = lot["cfg"].get("kind", "commuter")
        assert kind in KINDS, f"{lot['id']}: kind {kind!r} not in {KINDS}"
        occ = float(lot["cfg"].get("occupancy", round(0.55 + 0.3 * h01(lot["id"], "occupancy"), 2)))
        lot_out.append({"id": lot["id"], "name": lot["name"], "kind": kind, "occupancy": occ, "stalls": len(st),
                        "source": "+".join(dict.fromkeys(sources)) or "-", "why": why})

    cars, keep, footprint = assign_cars(stalls, space)
    tidx = {t[0]: i for i, t in enumerate(TYPES)}
    pw = [p[1] for p in PALETTE]
    remap, lots_json = {}, []
    for li, l in enumerate(lot_out):
        l["stalls"] = sum(1 for s, k in zip(stalls, keep) if k and s["lot"] == li)
        if l["stalls"]:
            remap[li] = len(lots_json)
            lots_json.append({k: v for k, v in l.items() if k != "why"})
    rows_out = []
    for s, c, k in zip(stalls, cars, keep):
        if not k:
            continue
        cx, cy, hx, hy, _ = footprint(s, c)
        rows_out.append([round(s["c"][0], 2), round(s["c"][1], 2), compass(*s["v"]), round(s["w"], 2), round(s["d"], 2),
                         remap[s["lot"]], tidx[c["type"]], pick(pw, h01(s["id"], "colour")),
                         round(cx, 2), round(cy, 2), compass(hx, hy), round(h01(s["id"], "occupancy"), 4)])
    out = {
        "version": 1,
        "about": "Generated by pipeline/build_parking.py from OSM lots + aisles, the landscape specs' painted stalls and "
                 "data/parking.json; local metres, compass headings",
        "types": [{"id": t[0], "length": t[1], "width": t[2], "height": t[3]} for t in TYPES],
        "palette": [p[0] for p in PALETTE],
        "fields": ["sx", "sy", "sh", "sw", "sd", "lot", "type", "colour", "x", "y", "heading", "u"],
        "lots": lots_json,
        "stalls": rows_out,
    }
    OUT_FILE.write_text(json.dumps(out, separators=(",", ":")))
    dropped = keep.count(False)
    print(f"wrote {OUT_FILE}: {len(rows_out)} stalls in {len(lots_json)} lots ({dropped} dropped for overlaps)")
    for l in lot_out:
        top = ", ".join(f"{k} {v}" for k, v in l["why"].most_common(4))
        print(f"  {l['id']:<18} {l['name'][:36]:<36} {l['stalls']:>4} stalls  {l['kind']:<8} occ {l['occupancy']:.2f}  "
              f"{l['source']:<28} rejected: {top}")
    if debug_path:
        with open(debug_path, "w") as f:
            json.dump(debug, f)
    if report:
        lidar_report(lots, remap, rows_out, space)
    return out


def lidar_report(lots, remap, rows, space):
    """Share of the lidar's car-height returns (1.0-2.3 m DSM - DEM, away from tree crowns) in each lot that fall
    inside a stall: a check that the rows sit where the 2024 flight saw parked cars."""
    crowns = STRtree([Point(t["x"], t["y"]).buffer(t.get("r", 2)) for t in space.trees])
    st = STRtree([rect(s[0], s[1], math.sin(math.radians(s[2])), math.cos(math.radians(s[2])), s[3], s[4]) for s in rows])
    for li, lot in enumerate(lots):
        if li not in remap:
            continue
        poly = lot["poly"]
        x0, y0, x1, y1 = poly.bounds
        hit = tot = 0
        for y in np.arange(math.floor(y0), y1, 1.0):
            for x in np.arange(math.floor(x0), x1, 1.0):
                i = int(round((x - rasters.X0) / rasters.CELL))
                j = int(round((y - rasters.Y0) / rasters.CELL))
                if not (0 <= j < space.nd.shape[0] and 0 <= i < space.nd.shape[1]):
                    continue
                if not (1.0 < space.nd[j, i] < 2.3):
                    continue
                pt = Point(x, y)
                if not poly.contains(pt) or len(crowns.query(pt, predicate="intersects")):
                    continue
                tot += 1
                if len(st.query(pt, predicate="intersects")):
                    hit += 1
        print(f"  lidar {lot['id']:<18} car-height cells {tot:>5}, inside stalls {100 * hit / max(tot, 1):5.1f} %")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(report="--report" in a, debug_path=a[a.index("--debug") + 1] if "--debug" in a else None)
