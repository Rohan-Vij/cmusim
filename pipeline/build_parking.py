"""Parked cars and the painted stall rows they stand in -> public/data/parked_cars.json (src/parking reads it),
data/landscape/parking_lots.json (the stall lines streets.ts draws) and the roof-deck stall lines a hero bakes in.

One stall layout drives both the paint and the cars. Every stall is the space between two painted dividers of a
`parking` row in the landscape spec format (`along` = the stall mouths, `side`, `stall` = the width across the
dividers, `depth` = the divider length, `angle` off the row, `count`): expand_row() below is the same math as
build_landscape.py, which draws the dividers.

Rows come from, in order of trust:
  painted    the `parking` rows of the hand-authored landscape specs (data/landscape/*.json), already painted
  paint      measured rows in data/parking.json (`paint`: rows in the landscape format, from imagery and the lidar)
  rows       hand-authored aisle rows in data/parking.json (`rows`: an aisle centre line, the side(s) it serves, the
             stall angle), measured on the 2024 lidar's car-height returns and checked against aerial imagery
  aisles     OSM `service=parking_aisle` ways inside the lot: a row of stalls on each side of every aisle
  axis       lots without either: double-loaded rows along the lot's long axis (minimum rotated rectangle),
             2 x DEPTH + AISLE per module; `layout: "row"` lays one row on the lot's centre line instead
  deck       the roof deck of a multi-storey garage (`deck` in data/parking.json): rows in the hero's own frame, the
             deck height from the lidar the hero's deck was fitted to (the same nodes), lines baked into the hero
Everything but `painted` is written to data/landscape/parking_lots.json (`deck` to the hero's roof-line file), so
the lines and the cars always agree; build_landscape.py is re-run when that spec changes.

A candidate ground stall is kept only if it lies inside the lot (shrunk by EDGE), off every drive lane (the lot's
own aisles, service roads, streets, entrances), footway, building, tree trunk, low lidar structure (sheds, kiosks,
small trees: DSM - DEM between LOW_MIN and LOW_MAX m), landscape line (walls, hedges, curbs, fences), site object,
OSM lamp / pole / bollard and the buggy race corridor (data/race/course.json, RACE_MARGIN m past the road edge), on
paved ground (the top-most ground class), and clear of the stalls placed before it. Rows centre their stalls in
every free run; each run of neighbouring stalls is one painted row.

Each stall then gets a car, seeded by the stall id (blake2b), so every load and every player sees the same cars:
type (TYPES, weighted; a shorter one where it doesn't fit), colour (PALETTE, weighted like the US fleet), nose-in or
backed in (angled stalls are always nose-in), and a small believable offset: up to SIDE_MAX m sideways, LONG_MAX m
along (pulled toward the head) and YAW_MAX deg of yaw. A car always sits inside its stall's lines (contained(),
asserted for every car): every corner between the dividers' inner edges and behind the head line; at the mouth of
an angled stall it may reach the end of the outer divider, as real cars do. The occupancy threshold u in [0, 1)
makes the runtime park a car where u < occupancy(lot) x f(lot kind, time of day), so a stall fills and empties at
one stable moment and never flickers.

Output (x east, y north, local m; headings compass degrees, 0 = north, clockwise):
  {version, about, types: [{id, length, width, height}], palette: [hex], fields: [...],
   lots: [{id, name, kind, occupancy, stalls, source}],
   stalls: [[sx, sy, sh, sw, sd, lot, type, colour, x, y, heading, u, sk, sl, z, zf, zr], ...]}
  sx, sy = the stall's centre (between the dividers, half way along them); sh = the heading pointing into it from
  its aisle; sw = the width between the dividers' centre lines; sd = the dividers' length; sk = the skew of the
  mouth line (along the stall, its offset per metre across it: 0 for perpendicular stalls); sl = where a centred
  car's centre sits along the stall, from (sx, sy); x, y, heading = the car's centre and the way its nose points;
  z, zf, zr = the deck height under a roof-deck car's centre and the deck's grade along its nose and to its right
  (null on the ground, where the runtime poses cars on the terrain).

  cd pipeline && uv run python build_parking.py      (after build_landscape.py and build_trees.py)
    --report        also prints the lidar check per lot (share of car-height returns that fall inside a stall)
    --debug <json>  writes every rejected candidate stall with its reason (for plotting a lot)
    --no-landscape  don't re-run build_landscape.py when the generated spec changes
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
from config import ELEV_OFFSET, OUT, ROOT, in_aoi
from osm import OsmData

CONFIG = ROOT / "data" / "parking.json"
LANDSCAPE_DIR = ROOT / "data" / "landscape"
GEN_AREA = "parking_lots"
GEN_SPEC = LANDSCAPE_DIR / f"{GEN_AREA}.json"
COURSE = ROOT / "data" / "race" / "course.json"
OUT_FILE = OUT / "parked_cars.json"

STALL, DEPTH, AISLE = 2.6, 5.5, 7.0
LINE_W = 0.1          # painted line width (build_landscape.py draws the dividers 0.1 m wide)
EDGE = 0.3            # m kept clear inside the lot outline
STEP = 0.25           # m, search step along a row
RACE_MARGIN = 2.0     # m past the race road's edge
TRUNK_CLEAR = 1.0     # m between a stall and a trunk (lot trees stand in curbed islands about a stall wide)
LOW_MIN, LOW_MAX = 2.9, 4.8   # m above the DEM: low structures and small crowns (vans and trucks are rarely > 2.8 m)
PAVED = {"parking", "road", "paved_area", "asphalt", "concrete", "crosswalk"}
SIDE_TAG = {-1: "R", 1: "L", 0: "C"}
NO_OBSTACLE = {"wheel_stop", "drain", "manhole", "lettering", "banner", "parking_meter"}
KINDS = ("commuter", "resident", "visitor")
COLOURS = ("white", "yellow", "blue")
# a car's offset in its stall: sideways, along (from the centred position, toward the head), yaw
SIDE_MAX, LONG_MAX, YAW_MAX = 0.25, 0.4, 2.5
CLEAR = 0.03          # m kept between a car and a divider's inner edge
WN = 1.85             # nominal car width: where a car centres in an angled stall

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


# ---------------------------------------------------------------------------------------------------- stall geometry
class Stall:
    """The space between two painted dividers a0-a1 and b0-b1 (mouth ends a0, b0; length d)."""

    def __init__(self, a0, a1, b0, b1, d, sid=None, lot=None):
        self.a0, self.a1, self.b0, self.b1, self.d = a0, a1, b0, b1, d
        self.id, self.lot = sid, lot
        self.c = ((a0[0] + a1[0] + b0[0] + b1[0]) / 4, (a0[1] + a1[1] + b0[1] + b1[1]) / 4)
        vx, vy = (a1[0] - a0[0]) + (b1[0] - b0[0]), (a1[1] - a0[1]) + (b1[1] - b0[1])
        vl = math.hypot(vx, vy) or 1
        self.v = (vx / vl, vy / vl)
        self.r = (self.v[1], -self.v[0])
        mx, my = b0[0] - a0[0], b0[1] - a0[1]
        mr = mx * self.r[0] + my * self.r[1]
        self.w = abs(mr)                                              # across the dividers
        self.k = (mx * self.v[0] + my * self.v[1]) / mr if abs(mr) > 1e-6 else 0.0   # mouth slope dl / dr
        self.angled = abs(self.k) > 0.05
        self.seat = -abs(self.k) * (WN / 2 + self.w / 2) / 2          # a centred car's centre, along v from c
        self.z = None
        self.poly = Polygon([a0, b0, b1, a1])
        self.parallel = False

    def local(self, x, y):
        dx, dy = x - self.c[0], y - self.c[1]
        return dx * self.r[0] + dy * self.r[1], dx * self.v[0] + dy * self.v[1]

    def world(self, r, l):
        return (self.c[0] + self.r[0] * r + self.v[0] * l, self.c[1] + self.r[1] * r + self.v[1] * l)

    def hull(self, L=4.9, W=WN):
        """The stall and a centred car (what an obstacle must keep clear of)."""
        x, y = self.world(0, self.seat)
        return unary_union([self.poly, rect(x, y, *self.v, W, L)]).convex_hull


def expand_row(along, side, stall, depth, angle_deg, count=None):
    """Dividers [(mouth, end)] and stalls of a landscape-format `parking` row: the math of build_landscape.py."""
    line = LineString(along)
    ang = math.radians(angle_deg)
    sgn = -1 if side == "right" else 1
    spacing = stall / math.sin(ang)
    n = int(count) if count is not None else max(int(line.length / spacing), 1)
    divs = []
    for j in range(n + 1):
        d = j * spacing
        if d > line.length + 0.01:
            break
        q0 = line.interpolate(d)
        q1 = line.interpolate(min(d + 0.1, line.length)) if d + 0.1 <= line.length else line.interpolate(d)
        q_ = line.interpolate(max(d - 0.1, 0))
        tx, ty = q1.x - q_.x, q1.y - q_.y
        tl = math.hypot(tx, ty) or 1
        tx, ty = tx / tl, ty / tl
        nx, ny = -ty * sgn, tx * sgn
        dx, dy = math.cos(ang) * tx + math.sin(ang) * nx, math.cos(ang) * ty + math.sin(ang) * ny
        divs.append(((q0.x, q0.y), (q0.x + dx * depth, q0.y + dy * depth)))
    stalls = [Stall(divs[j][0], divs[j][1], divs[j + 1][0], divs[j + 1][1], depth) for j in range(len(divs) - 1)]
    return divs, stalls


def car_corners(st, rc, lc, yaw, L, W):
    """Corners (r, l) in the stall frame of an L x W car centred at (rc, lc), turned `yaw` deg off v."""
    a = math.radians(yaw)
    f = (-math.sin(a), math.cos(a))
    g = (math.cos(a), math.sin(a))
    return [(rc + f[0] * L / 2 * s + g[0] * W / 2 * t, lc + f[1] * L / 2 * s + g[1] * W / 2 * t)
            for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def contained(st, corners, slack=0.0):
    """Every corner between the dividers' inner edges, behind the head line (the dividers' far ends), and not past
    the outer divider's end at the mouth."""
    lim = st.w / 2 - LINE_W / 2 - slack
    for r, l in corners:
        if abs(r) > lim + 1e-6:
            return False
        if l > st.d / 2 + st.k * r - LINE_W / 2 - slack + 1e-6:
            return False
        if l < -st.d / 2 - abs(st.k) * st.w / 2 + slack - 1e-6:
            return False
    return True


def fit(st, L, W, want_r, want_l, yaw):
    """The car's (r, l, yaw) in the stall nearest the wanted pose, inside the lines and within the offset limits;
    None when the car doesn't fit."""
    for yw in ((yaw, 0.0) if yaw else (0.0,)):
        a = math.radians(yw)
        ext = W / 2 * math.cos(a) + L / 2 * abs(math.sin(a))
        rmax = min(st.w / 2 - LINE_W / 2 - CLEAR - ext, SIDE_MAX)
        if rmax < 0:
            continue
        rc = max(-rmax, min(rmax, want_r))
        base = car_corners(st, 0.0, 0.0, yw, L, W)
        hi = min(st.d / 2 + st.k * (rc + dr) - LINE_W / 2 - CLEAR - dl for dr, dl in base)
        lo = max(-st.d / 2 - abs(st.k) * st.w / 2 + CLEAR - dl for dr, dl in base)
        lo, hi = max(lo, st.seat - LONG_MAX), min(hi, st.seat + LONG_MAX)
        if lo > hi:
            continue
        lc = max(lo, min(hi, st.seat + want_l))
        if contained(st, car_corners(st, rc, lc, yw, L, W), CLEAR * 0.5):
            return rc, lc, yw
    return None


# ---------------------------------------------------------------------------------------------------- obstacles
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


# ---------------------------------------------------------------------------------------------------- rows
def painted_rows():
    """Stalls of every hand-authored landscape-spec `parking` row (drawn already): [(row id, [Stall])]."""
    rows = []
    for path in sorted(LANDSCAPE_DIR.glob("*.json")):
        if path == GEN_SPEC:
            continue
        spec = json.loads(path.read_text(encoding="utf-8"))
        for k, p in enumerate(spec.get("parking", []) or []):
            _, stalls = expand_row(p["along"], p.get("side", "left"), float(p.get("stall", 2.7)), float(p.get("depth", 5.5)),
                                   float(p.get("angle", 90.0)), p.get("count"))
            rows.append((f"{path.stem}:{p.get('id', k)}", stalls))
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
            if lc.get("skip"):
                continue
            if t.get("parking") in ("multi-storey", "underground", "rooftop") and "deck" not in lc:
                continue   # the insides aren't modelled; a garage with a `deck` gets its roof deck
            if "grow" in lc:   # the OSM outline stops short of stalls the imagery and lidar show
                poly = poly.union(unary_union([Polygon(g) for g in lc["grow"]])).buffer(0)
            lots.append({"id": oid, "poly": poly, "tags": t, "cfg": lc, "name": lc.get("name") or t.get("name") or oid})
    lots.sort(key=lambda l: l["id"])
    return lots


def row_lines(lot, space, w_st, d_st, ai):
    """(row id, aisle centre line, sides, aisle width, source, angle, lean) for the lot's automatic layout, and the
    lot's reference axis."""
    lc, poly = lot["cfg"], lot["poly"]
    rows = []
    for k, r in enumerate(lc.get("rows", [])):
        sides = {"left": (1,), "right": (-1,), "both": (-1, 1)}[r.get("side", "both")]
        rows.append((r.get("id", f"h{k}"), LineString(r["line"]), sides, float(r.get("aisle", ai)), "rows",
                     float(r.get("angle", lc.get("angle", 90))), float(r.get("lean", lc.get("lean", 1))),
                     float(r.get("stall", w_st)), float(r.get("depth", d_st))))
    mrr = list(poly.minimum_rotated_rectangle.exterior.coords)
    e1 = (mrr[1][0] - mrr[0][0], mrr[1][1] - mrr[0][1])
    e2 = (mrr[2][0] - mrr[1][0], mrr[2][1] - mrr[1][1])
    long_e, short_e = (e1, e2) if math.hypot(*e1) >= math.hypot(*e2) else (e2, e1)
    L, W = math.hypot(*long_e), math.hypot(*short_e)
    ax = (long_e[0] / L, long_e[1] / L)
    if "axis" in lc:  # compass degrees of the reference axis
        a = math.radians(lc["axis"])
        ax = (math.sin(a), math.cos(a))
    if (lc.get("rows") or lc.get("paint")) and not lc.get("auto_rows", False):
        return rows, ax
    angle, lean = float(lc.get("angle", 90)), float(lc.get("lean", 1))
    mine = [(aid, ln.intersection(poly.buffer(4))) for aid, ln in space.aisles if ln.intersects(poly)]
    mine = [(aid, g) for aid, g in mine if not g.is_empty and aid not in set(lc.get("ignore_aisles", []))]
    layout = lc.get("layout", "aisles" if mine else "rows")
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
                        rows.append((f"a{aid}.{s}", seg, (-1, 1), ai, "osm-aisles", angle, lean, w_st, d_st))
    elif layout == "row":
        rows.append(("c", line_at(0.0), (0,), 0.0, "centre-row", angle, lean, w_st, d_st))
    elif layout == "rows":
        module = 2 * d_st + ai
        m = int(W // module)
        if m == 0 and W >= d_st + ai:   # one single-loaded aisle along the long side
            rows.append(("r0", line_at(-W / 2 + d_st + ai / 2 + (W - d_st - ai) / 2), (-1,), ai, "long-axis-rows", angle, lean, w_st, d_st))
        for k in range(m):
            rows.append((f"r{k}", line_at(-W / 2 + (W - m * module) / 2 + d_st + ai / 2 + k * module), (-1, 1), ai,
                         "long-axis-rows", angle, lean, w_st, d_st))
    return rows, ax


class RowMaker:
    """Groups the stalls kept along one side of one row into painted runs (one landscape `parking` row each)."""

    def __init__(self):
        self.rows = []   # (spec row, [Stall])

    def emit(self, rid, run, t, side, stall, depth, angle, colour, spacing):
        """`run`: [(index along the row, mouth start point, Stall)] sorted; consecutive indices make one row."""
        groups, cur = [], []
        for item in run:
            if cur and item[0] != cur[-1][0] + 1:
                groups.append(cur)
                cur = []
            cur.append(item)
        if cur:
            groups.append(cur)
        for g in groups:
            (x0, y0) = g[0][1]
            n = len(g)
            x1, y1 = x0 + t[0] * spacing * n, y0 + t[1] * spacing * n
            spec = {"id": f"{rid}.{g[0][0]}", "along": [[round(x0, 3), round(y0, 3)], [round(x1, 3), round(y1, 3)]],
                    "side": "left" if side > 0 else "right", "stall": round(stall, 3), "depth": round(depth, 3),
                    "angle": round(angle, 3), "count": n, "colour": colour}
            # the stalls exactly as the painted row draws them
            _, stalls = expand_row(spec["along"], spec["side"], spec["stall"], spec["depth"], spec["angle"], n)
            for k, s in enumerate(stalls):
                s.id = f"{rid}#{g[0][0] + k}"
            self.rows.append((spec, stalls))


def layout_lot(li, lot, space, painted, placed, debug, maker):
    """Stalls of one ground lot (painted first, then the generated rows); `placed` holds every stall polygon so far."""
    lc, poly = lot["cfg"], lot["poly"]
    inner = poly.buffer(-EDGE)
    excl = [Polygon(e).buffer(0) for e in lc.get("exclude", [])]
    local = [p for p in placed if p.intersects(poly.buffer(10))]
    stalls, sources = [], []
    rejected = debug.setdefault(lot["id"], []) if debug is not None else None
    why = Counter()
    colour = lc.get("colour", "white")
    assert colour in COLOURS, f"{lot['id']}: colour {colour!r}"

    def reject(reason, st):
        why[reason] += 1
        if rejected is not None:
            rejected.append([round(st.c[0], 2), round(st.c[1], 2), compass(*st.v), round(st.w, 2), round(st.d, 2), reason])

    for pid, row in painted:
        if not any(poly.buffer(3).contains(Point(*s.c)) for s in row):
            continue
        sources.append("painted")
        for k, st in enumerate(row):
            if st.lot is not None or not poly.buffer(3).contains(Point(*st.c)):
                continue
            x, y = st.world(0, st.seat)
            r = space.hit(rect(x, y, *st.v, 1.8, 4.4), drive=False)
            if r:
                reject(r, st)
                continue
            st.id, st.lot, st.source = f"{pid}#{k}", li, "painted"
            stalls.append(st)
            local.append(st.poly.buffer(-0.05))
    paint_zone = unary_union([s.poly.buffer(1.0) for s in stalls]) if stalls else None

    ignore = {str(w) for w in lc.get("ignore_ways", [])}
    paved_extra = set(lc.get("paved", []))
    loose = poly.buffer(2.5)   # measured rows may run past a tight OSM outline
    extra = excl + ([paint_zone] if paint_zone is not None else [])

    def free(st, hand=False, aisles=True):
        p = st.poly.buffer(-0.05)
        if not p.within(loose if hand else inner):
            return "edge"
        r = space.hit(st.hull().buffer(-0.05), ignore=ignore)
        if r:
            return r
        if any(g.intersects(p) for g in (extra if aisles else excl)):
            return "aisle/exclude"
        if any(q.intersects(p) and q.intersection(p).area > 0.02 for q in local):
            return "stall"
        if not space.paved(st.poly, 0.5 if hand else 0.8, paved_extra):
            return "unpaved"
        if space.low_structure(p):
            return "lidar-structure"
        return None

    def measured(st):
        """A measured row stands where the lidar saw parked cars: only what a car would hit rejects a stall (the OSM
        outline, ground classes and building outlines are rougher than the measurement)."""
        x, y = st.world(0, st.seat)
        r = space.hit(rect(x, y, *st.v, 1.8, 4.4), ignore=ignore)
        if r:
            return r
        p = st.poly.buffer(-0.05)
        if any(g.intersects(p) for g in excl):
            return "exclude"
        if any(q.intersects(p) and q.intersection(p).area > 0.02 for q in local):
            return "stall"
        return None

    # measured rows in the landscape format: each stall checked, the kept runs painted as they are
    for k, p in enumerate(lc.get("paint", [])):
        rid = f"{lot['id']}:{p.get('id', f'p{k}')}"
        sources.append("paint")
        ang = float(p.get("angle", lc.get("angle", 90)))
        _, row = expand_row(p["along"], p.get("side", "left"), float(p.get("stall", lc.get("stall", 2.7))),
                            float(p.get("depth", lc.get("depth", DEPTH))), ang, p.get("count"))
        (ax_, ay_), (bx_, by_) = p["along"][0], p["along"][-1]
        tl = math.hypot(bx_ - ax_, by_ - ay_)
        t = ((bx_ - ax_) / tl, (by_ - ay_) / tl)
        run = []
        for j, st in enumerate(row):
            why_ = measured(st)
            if why_:
                reject(why_, st)
                continue
            run.append((j, st.a0, st))
            local.append(st.poly.buffer(-0.05))
        sp = float(p.get("stall", lc.get("stall", 2.7))) / math.sin(math.radians(ang))
        maker_from = len(maker.rows)
        maker.emit(rid, run, t, -1 if p.get("side", "left") == "right" else 1, float(p.get("stall", lc.get("stall", 2.7))),
                   float(p.get("depth", lc.get("depth", DEPTH))), ang, p.get("colour", colour), sp)
        for spec, sts in maker.rows[maker_from:]:
            for s in sts:
                s.lot, s.source = li, "paint"
                stalls.append(s)

    if not lc.get("auto", True):
        return stalls, sources, why

    w_def, d_def, ai = float(lc.get("stall", STALL)), float(lc.get("depth", DEPTH)), float(lc.get("aisle", AISLE))
    rows, ax = row_lines(lot, space, w_def, d_def, ai)
    # drive lanes of this lot's own aisles keep stalls out of every aisle
    extra += [ln.buffer(a_w / 2 - 0.1, cap_style="flat") for _, ln, _, a_w, *_ in rows if a_w > 0]
    rows.sort(key=lambda r: (r[4] != "rows", -r[1].length))

    for rid, seg, sides, a_w, src, angle_deg, lean, w_st, d_st in rows:
        sources.append(src)
        (x0, y0), (x1, y1) = seg.coords[0], seg.coords[-1]
        tl = seg.length
        tx, ty = (x1 - x0) / tl, (y1 - y0) / tl
        # every automatic row runs the same way along the lot's reference axis (angled stalls lean lot-wide);
        # a hand-authored row keeps its own direction
        if src != "rows" and tx * ax[0] + ty * ax[1] < 0:
            x0, y0, x1, y1, tx, ty = x1, y1, x0, y0, -tx, -ty
        hand = src == "rows"
        angle = math.radians(angle_deg)
        for side in sides:
            nx, ny = (-ty, tx) if side >= 0 else (ty, -tx)
            if abs(angle - math.pi / 2) < 1e-3:
                vx, vy = nx, ny
            else:
                ca, sa = math.cos(angle), math.sin(angle) * lean
                vx, vy = tx * ca - ty * sa, tx * sa + ty * ca   # the axis rotated CCW by lean x angle
                if vx * nx + vy * ny < 0:
                    vx, vy = -vx, -vy
            vn, vt = vx * nx + vy * ny, vx * tx + vy * ty
            ang_l = math.degrees(math.atan2(vn, vt))   # off the row direction, toward the stalls: (0, 180)
            spacing = w_st / math.sin(math.radians(ang_l))
            mouth = a_w / 2 if side != 0 else -vn * d_st / 2

            def stall_at(tm):
                qx, qy = x0 + tx * tm + nx * mouth, y0 + ty * tm + ny * mouth
                a0 = (qx - tx * spacing / 2, qy - ty * spacing / 2)
                b0 = (qx + tx * spacing / 2, qy + ty * spacing / 2)
                return Stall(a0, (a0[0] + vx * d_st, a0[1] + vy * d_st), b0, (b0[0] + vx * d_st, b0[1] + vy * d_st), d_st)

            n_steps = int(tl / STEP) + 1
            ok = [free(stall_at(i * STEP), hand) is None for i in range(n_steps)]
            # free runs -> stalls centred in each run, re-checked against the ones just placed
            i = 0
            run, idx = [], 0
            while i < n_steps:
                if not ok[i]:
                    if i % max(int(round(w_st / STEP)), 1) == 0:
                        st = stall_at(i * STEP)
                        reject(free(st, hand) or "?", st)
                    i += 1
                    continue
                j = i
                while j + 1 < n_steps and ok[j + 1]:
                    j += 1
                span = (j - i) * STEP
                n = int(span // spacing) + 1
                start = i * STEP + (span - (n - 1) * spacing) / 2
                idx += 1   # a gap between runs: a new painted row
                for q in range(n):
                    st = stall_at(start + q * spacing)
                    if free(st, hand) is not None:
                        idx += 1
                        continue
                    run.append((idx, st.a0, st))
                    idx += 1
                    local.append(st.poly.buffer(-0.05))
                i = j + 1
            maker_from = len(maker.rows)
            maker.emit(f"{lot['id']}:{rid}:{SIDE_TAG[side]}", run, (tx, ty), 1 if side >= 0 else -1, w_st, d_st, ang_l, colour, spacing)
            for spec, sts in maker.rows[maker_from:]:
                for s in sts:
                    s.lot, s.source = li, src
                    stalls.append(s)
    return stalls, sources, why


# ---------------------------------------------------------------------------------------------------- roof decks
class Deck:
    """A garage roof deck in the hero's frame: x = ox + u cos t - v sin t, y = oy + u sin t + v cos t."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.ox, self.oy, th = cfg["frame"]
        self.c, self.s = math.cos(math.radians(th)), math.sin(math.radians(th))
        sf = cfg["surface"]
        self.tiles = sf["tiles"]
        self.vb, self.ustep = sf["v_breaks"], sf["u_step"]
        self.zb = sf["z_band"]
        self.ramp = sf.get("ramp")
        import lidar_points
        pts = lidar_points.load()
        z = pts["z"] - ELEV_OFFSET
        m = (z > self.zb[0]) & (z < self.zb[1])
        dx, dy = pts["x"][m] - self.ox, pts["y"][m] - self.oy
        self.pu, self.pv, self.pz = dx * self.c + dy * self.s, -dx * self.s + dy * self.c, z[m]
        self.nodes = {name: self._nodes(tile) for name, tile in self.tiles.items()}

    def G(self, u, v):
        return (self.ox + u * self.c - v * self.s, self.oy + u * self.s + v * self.c)

    def U(self, x, y):
        dx, dy = x - self.ox, y - self.oy
        return dx * self.c + dy * self.s, -dx * self.s + dy * self.c

    def _deck_z(self, u, v, tile):
        """p35 of the deck returns around (u, v), 0.7 m inside the tile and off the ramp (the hero's deck nodes)."""
        u0, u1, v0, v1 = tile
        lo_u, hi_u, lo_v, hi_v = u0 + 0.7, u1 - 0.7, v0 + 0.7, v1 - 0.7
        for w in (1.0, 2.0, 3.5):
            m = (self.pu > max(lo_u, u - 3.2 * w)) & (self.pu < min(hi_u, u + 3.2 * w)) \
                & (self.pv > max(lo_v, v - 1.6 * w)) & (self.pv < min(hi_v, v + 1.6 * w))
            if self.ramp:
                ru0, ru1, rv1 = self.ramp
                m &= ~((self.pu > ru0 - 0.5) & (self.pu < ru1 + 0.5) & (self.pv < rv1 + 0.4))
            if m.sum() >= 20:
                return float(np.percentile(self.pz[m], 35))
        raise RuntimeError(f"deck: no returns near u {u:.1f} v {v:.1f}")

    def _nodes(self, tile):
        u0, u1, v0, v1 = tile
        n = max(1, round((u1 - u0) / self.ustep))
        us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
        vs = [v0] + [b for b in self.vb if v0 + 0.5 < b < v1 - 0.5] + [v1]
        return us, vs, [[self._deck_z(u, v, tile) for u in us] for v in vs]

    def z(self, u, v):
        """Deck height at (u, v): the hero's heightfield (each quad split along its flatter diagonal)."""
        for name, (u0, u1, v0, v1) in self.tiles.items():
            if not (u0 - 1e-6 <= u <= u1 + 1e-6 and v0 - 1e-6 <= v <= v1 + 1e-6):
                continue
            us, vs, Z = self.nodes[name]
            i = max(0, min(len(us) - 2, int(np.searchsorted(us, u) - 1)))
            j = max(0, min(len(vs) - 2, int(np.searchsorted(vs, v) - 1)))
            fu = (u - us[i]) / (us[i + 1] - us[i])
            fv = (v - vs[j]) / (vs[j + 1] - vs[j])
            a, b, c, d = Z[j][i], Z[j][i + 1], Z[j + 1][i + 1], Z[j + 1][i]
            if abs(a - c) <= abs(b - d):   # triangles (a, b, c) and (a, c, d)
                return a + fu * (b - a) + fv * (c - b) if fu >= fv else a + fv * (d - a) + fu * (c - d)
            # triangles (a, b, d) and (b, c, d)
            return a + fu * (b - a) + fv * (d - a) if fu + fv <= 1 else c + (1 - fu) * (d - c) + (1 - fv) * (b - c)
        return None


def layout_deck(li, lot):
    """Stalls of a garage roof deck from its rows in the hero frame, kept off its keep-outs (towers, light-pole
    piers, the ramp); returns (stalls, painted line segments in the frame, deck)."""
    dc = lot["cfg"]["deck"]
    deck = Deck(dc)
    wst = float(dc.get("stall", 2.75))
    keep = [Polygon([deck.G(u, v) for u, v in ring]) for ring in dc.get("keepout", [])]
    pr = dc.get("pole", 0.45)
    keep += [Polygon([deck.G(u + a * pr, v + b * pr) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for u, v in dc.get("poles", [])]
    stalls, segs = [], []
    for row in dc["rows"]:
        # stack "u": stalls side by side along u in "u": [a0, a1], dividers from "v": [mouth, head]; stack "v": the reverse
        along_u = row["stack"] == "u"
        (s0, s1), (m, hd) = (row["u"], row["v"]) if along_u else (row["v"], row["u"])
        n = int((s1 - s0) / wst + 1e-6)
        a = (s0 + s1) / 2 - n * wst / 2
        P = (lambda s, q: deck.G(s, q)) if along_u else (lambda s, q: deck.G(q, s))
        depth = abs(hd - m)
        kept = []
        for j in range(n):
            st = Stall(P(a + j * wst, m), P(a + j * wst, hd), P(a + (j + 1) * wst, m), P(a + (j + 1) * wst, hd), depth)
            if any(k.intersects(st.poly.buffer(-0.02)) for k in keep):
                continue
            st.id, st.lot, st.source = f"{lot['id']}:{row['id']}#{j}", li, "deck"
            uu, vv = deck.U(*st.c)
            st.z, st.deck = deck.z(uu, vv), deck
            if st.z is None:
                continue
            kept.append(j)
            stalls.append(st)
        # dividers of the kept stalls (each painted once)
        lines = sorted({j for j in kept} | {j + 1 for j in kept})
        for j in lines:
            s = a + j * wst
            p0, p1 = ((s, m), (s, hd)) if along_u else ((m, s), (hd, s))
            segs.append([[round(p0[0], 3), round(p0[1], 3)], [round(p1[0], 3), round(p1[1], 3)]])
    return stalls, segs, deck


# ---------------------------------------------------------------------------------------------------- cars
def assign_cars(stalls, space):
    """A car per stall: type, nose-in or backed in, and its pose inside the stall's lines; a shorter type where one
    doesn't fit or would touch an obstacle. Returns per stall (car dict or None)."""
    tw = [t[4] for t in TYPES]
    types = {t[0]: t for t in TYPES}
    out = []
    for s in stalls:
        sid = s.id
        ty = TYPES[pick(tw, h01(sid, "type"))][0]
        back = (not s.angled) and h01(sid, "backin") < 0.18
        want_r = (h01(sid, "side") - 0.5) * 2 * 0.2
        want_l = 0.05 + 0.3 * h01(sid, "gap")
        yaw = (h01(sid, "yaw") - 0.5) * 2 * (2.2 if not s.angled else 1.5)
        car = None
        while ty:
            _, L, W, _, _ = types[ty]
            f = fit(s, L, W, want_r, want_l, yaw)
            if f is not None:
                rc, lc, yw = f
                cx, cy = s.world(rc, lc)
                a = math.radians(yw)
                fx = -math.sin(a) * s.r[0] + math.cos(a) * s.v[0]
                fy = -math.sin(a) * s.r[1] + math.cos(a) * s.v[1]
                fp = rect(cx, cy, fx, fy, W, L)
                # a measured or painted stall is where cars park: only a clear overlap rejects its car
                if s.z is not None or not space.hit(fp.buffer(-0.35) if s.source in ("paint", "painted") else fp, drive=False):
                    hx, hy = (-fx, -fy) if back else (fx, fy)
                    car = {"type": ty, "x": cx, "y": cy, "hx": hx, "hy": hy, "r": rc, "l": lc, "yaw": yw, "L": L, "W": W}
                    break
            ty = SHORTER.get(ty)
        out.append(car)
    return out


def main(report=False, debug_path=None, landscape=True):
    cfg = json.loads(CONFIG.read_text())
    o = OsmData()
    lots = load_lots(o, cfg)
    space = Space(o)
    painted = painted_rows()
    debug = {} if debug_path else None
    maker = RowMaker()

    stalls, placed, lot_out, deck_lines = [], [], [], {}
    for li, lot in enumerate(lots):
        if "deck" in lot["cfg"]:
            st, segs, _ = layout_deck(li, lot)
            deck_lines[lot["id"]] = (lot, segs)
            sources, why = ["deck"], Counter()
        else:
            st, sources, why = layout_lot(li, lot, space, painted, placed, debug, maker)
        stalls += st
        placed += [s.poly.buffer(-0.05) for s in st]
        kind = lot["cfg"].get("kind", "commuter")
        assert kind in KINDS, f"{lot['id']}: kind {kind!r} not in {KINDS}"
        occ = float(lot["cfg"].get("occupancy", round(0.55 + 0.3 * h01(lot["id"], "occupancy"), 2)))
        lot_out.append({"id": lot["id"], "name": lot["name"], "kind": kind, "occupancy": occ, "stalls": len(st),
                        "source": "+".join(dict.fromkeys(sources)) or "-", "why": why})

    cars = assign_cars(stalls, space)
    # every car inside its stall's lines, within the offset limits (the runtime test re-checks the drawn lines)
    for s, c in zip(stalls, cars):
        if c is None:
            continue
        assert contained(s, car_corners(s, c["r"], c["l"], c["yaw"], c["L"], c["W"])), s.id
        assert abs(c["r"]) <= SIDE_MAX + 1e-6 and abs(c["l"] - s.seat) <= LONG_MAX + 1e-6 and abs(c["yaw"]) <= YAW_MAX, s.id

    tidx = {t[0]: i for i, t in enumerate(TYPES)}
    pw = [p[1] for p in PALETTE]
    remap, lots_json = {}, []
    for li, l in enumerate(lot_out):
        l["stalls"] = sum(1 for s, c in zip(stalls, cars) if c and s.lot == li)
        l["empty"] = sum(1 for s, c in zip(stalls, cars) if not c and s.lot == li)
        if l["stalls"]:
            remap[li] = len(lots_json)
            lots_json.append({k: v for k, v in l.items() if k not in ("why", "empty")})
    rows_out = []
    for s, c in zip(stalls, cars):
        if not c:
            continue
        z = gf = gr = None
        if s.z is not None:   # the deck under the car: height at its centre, grade along its nose and to its right
            dz = lambda x, y: s.deck.z(*s.deck.U(x, y))
            hx, hy, x, y = c["hx"], c["hy"], c["x"], c["y"]
            z = dz(x, y)
            gf = (dz(x + hx * 1.4, y + hy * 1.4) - dz(x - hx * 1.4, y - hy * 1.4)) / 2.8
            gr = (dz(x + hy * 0.8, y - hx * 0.8) - dz(x - hy * 0.8, y + hx * 0.8)) / 1.6
        rows_out.append([round(s.c[0], 3), round(s.c[1], 3), compass(*s.v), round(s.w, 3), round(s.d, 3),
                         remap[s.lot], tidx[c["type"]], pick(pw, h01(s.id, "colour")),
                         round(c["x"], 3), round(c["y"], 3), compass(c["hx"], c["hy"]), round(h01(s.id, "occupancy"), 4),
                         round(s.k, 4), round(s.seat, 3), None if z is None else round(z, 3),
                         None if gf is None else round(gf, 4), None if gr is None else round(gr, 4)])
    out = {
        "version": 2,
        "about": "Generated by pipeline/build_parking.py from OSM lots + aisles, the landscape specs' painted stalls and "
                 "data/parking.json; local metres, compass headings. Stall frame: r to the right of sh, l along it from "
                 "(sx, sy); the dividers run at r = +-sw/2 from l = -sd/2 + sk r to sd/2 + sk r",
        "types": [{"id": t[0], "length": t[1], "width": t[2], "height": t[3]} for t in TYPES],
        "palette": [p[0] for p in PALETTE],
        "fields": ["sx", "sy", "sh", "sw", "sd", "lot", "type", "colour", "x", "y", "heading", "u", "sk", "sl", "z", "zf", "zr"],
        "lots": lots_json,
        "stalls": rows_out,
    }
    OUT_FILE.write_text(json.dumps(out, separators=(",", ":")))
    print(f"wrote {OUT_FILE}: {len(rows_out)} cars in {len(lots_json)} lots, {len(maker.rows)} generated rows")
    for l in lot_out:
        top = ", ".join(f"{k} {v}" for k, v in l["why"].most_common(4))
        print(f"  {l['id']:<18} {l['name'][:36]:<36} {l['stalls']:>4} stalls (+{l['empty']} empty)  {l['kind']:<8} "
              f"occ {l['occupancy']:.2f}  {l['source']:<28} rejected: {top}")

    changed = write_spec(maker)
    for lid, (lot, segs) in deck_lines.items():
        write_deck_lines(lot, segs)
    if changed and landscape:
        import build_landscape
        print("parking_lots.json changed: rebuilding landscape.json")
        build_landscape.main()
    if debug_path:
        with open(debug_path, "w") as f:
            json.dump(debug, f)
    if report:
        lidar_report(lots, remap, rows_out, space)
    return out


def write_spec(maker):
    """The generated rows as a landscape spec (build_landscape.py paints them); True when it changed."""
    spec = {
        "area": GEN_AREA,
        "title": "Painted stall rows of the parking lots",
        "generated": "pipeline/build_parking.py from data/parking.json (do not edit: change data/parking.json and re-run)",
        "boundary": [],
        "parking": [r for r, _ in maker.rows],
    }
    text = json.dumps(spec, indent=1) + "\n"
    old = GEN_SPEC.read_text(encoding="utf-8") if GEN_SPEC.exists() else None
    if old == text:
        return False
    GEN_SPEC.write_text(text, encoding="utf-8")
    print(f"wrote {GEN_SPEC}: {len(maker.rows)} rows")
    return True


def write_deck_lines(lot, segs):
    """The roof deck's dividers (hero frame u, v) for the hero's facade script to bake onto the deck."""
    dc = lot["cfg"]["deck"]
    path = ROOT / dc["lines"]
    data = {"about": f"Stall dividers of the {lot['name']} in the hero frame (u, v), generated by pipeline/build_parking.py "
                     "from data/parking.json; the hero's facade script drapes them on the deck. Do not edit.",
            "frame": dc["frame"], "colour": lot["cfg"].get("colour", "white"), "width": LINE_W, "lines": segs}
    text = json.dumps(data, indent=0) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}: {len(segs)} dividers (re-bake the hero's roof lines)")


def lidar_report(lots, remap, rows, space):
    """Share of the lidar's car-height returns (1.0-2.3 m DSM - DEM, away from tree crowns) in each lot that fall
    inside a stall: a check that the rows sit where the 2024 flight saw parked cars."""
    crowns = STRtree([Point(t["x"], t["y"]).buffer(t.get("r", 2)) for t in space.trees])
    st = STRtree([rect(s[0], s[1], math.sin(math.radians(s[2])), math.cos(math.radians(s[2])), s[3], s[4]) for s in rows])
    for li, lot in enumerate(lots):
        if li not in remap or "deck" in lot["cfg"]:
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
    main(report="--report" in a, debug_path=a[a.index("--debug") + 1] if "--debug" in a else None,
         landscape="--no-landscape" not in a)
