"""Campus walks as crisp, straight-edged strips: OSM footways plus the corrections in data/campus_paths.json.

Called by build_ground.py (the ground pieces) and build_landscape.py (the 3D stairs and ramps of `steps` / `ramps`).

The network
  Every footway, path, cycleway, pedestrian street and stair way (and every `add` entry) is one centreline with a
  width and a ground class. Ends that stop short of another walk (or overshoot it) by up to SNAP m are snapped onto
  it. Chains of the same class and width are merged across their shared nodes, straightened (Douglas-Peucker,
  STRAIGHTEN m: OSM's hand-traced jitter, not its real curves) and buffered with flat ends and mitred bends, so a
  walk has constant width, square ends and sharp corners. Where two or more strip ends meet, a junction hub (the
  convex hull of the strip ends' cross-sections) fills the wedge between them with straight edges instead of
  overlapping round caps. Strips are split where they turn (sidewalks.angled_pieces) so the scored joints stay square
  to the walk.

  surface   the ground class comes from the way's OSM `surface` (SURFACE), else `path`; a correction's `surface` wins
            (an added walk of kind "steps" is the painted `steps` class). A stair way is paved like a walk: its steps
            are the 3D flight flights() puts where the ground climbs. The classes are GROUND_CLASSES in
            src/groundcover.ts.

data/campus_paths.json (hand-checked against imagery; local metres, x east, y north)
  "ways":  {"<osm way id>": {"width"?: m, "surface"?: SURFACES, "path"?: [[x, y], ...] (reshaped centreline),
                             "remove"?: true, "why": "..."}}
  "add":   [{"id", "path": [[x, y], ...], "width": m, "surface"?: SURFACES, "kind"?: "path" | "steps", "why"}]
  "areas": [{"id", "polygon": [[x, y], ...], "surface": SURFACES, "angle"?: deg CCW from east, "why"}]
           paved aprons and plazas a strip can't describe (drawn on top of the walks)
  "steps": [{"id", "bottom": [[x, y], [x, y]], "top": [[x, y], [x, y]], "risers": n, "landings"?, "handrails"?,
             "material"?, "cheeks"?, "why"}]   3D stairs outside the hand-landscaped areas (the landscape `steps`
             schema; build_landscape.py adds them to public/data/landscape.json as area "campus_paths")
  "ramps": [{"id", "bottom", "top", "handrails"?, "material"?, "curbs"?, "why"}]   the same for ramps
"""
import json
import math

import shapely
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point, Polygon
from shapely.ops import nearest_points, substring

from config import ROOT, aoi_rect
from osm import parse_length
from sidewalks import angled_pieces

TABLE = ROOT / "data" / "campus_paths.json"

WIDTH = {"footway": 2.5, "path": 2.0, "cycleway": 2.5, "steps": 2.5, "pedestrian": 6.0}
WALKS = set(WIDTH)
# OSM surface -> ground class (src/groundcover.ts GROUND_CLASSES); None = not drawn
SURFACE = {"concrete": "path", "paved": "path", "concrete:plates": "path", "concrete:lanes": "path",
           "asphalt": "asphalt", "paving_stones": "pavers_light", "brick": "brick_pavers", "bricks": "brick_pavers",
           "sett": "granite", "unhewn_cobblestone": "cobble", "cobblestone": "cobble", "metal": "path",
           "dirt": "dirt", "earth": "dirt", "ground": "dirt", "unpaved": "dirt", "mud": "dirt",
           "compacted": "gravel", "gravel": "gravel", "fine_gravel": "gravel", "pebblestone": "gravel",
           "wood": "wood_deck", "grass": None, "grass_paver": None}
# correction `surface` values -> ground class
SURFACES = {"concrete": "path", "path": "path", "asphalt": "asphalt", "brick_pavers": "brick_pavers",
            "pavers_light": "pavers_light", "pavers_dark": "pavers_dark", "pavers_red": "pavers_red",
            "granite": "granite", "stone": "stone", "aggregate": "aggregate", "gravel": "gravel", "dirt": "dirt",
            "cobble": "cobble", "wood_deck": "wood_deck", "steps": "steps"}
# the walk classes, in paint order after "path" (build_ground.ORDER)
CLASSES = ["path", "asphalt", "aggregate", "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "granite",
           "stone", "cobble", "gravel", "dirt", "wood_deck"]

SNAP = 1.5           # a free end this close to another walk is snapped onto it (m)
STRAIGHTEN = 0.25    # Douglas-Peucker tolerance on the centrelines (m)
MITRE = 2.5          # mitre limit of the bends (beyond it the corner is bevelled)
KEY = 0.05           # node identity grid (m)


def load_table():
    try:
        t = json.loads(TABLE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        t = {}
    return {"ways": {str(k): v for k, v in t.get("ways", {}).items()}, "add": t.get("add", []),
            "areas": t.get("areas", []), "steps": t.get("steps", []), "ramps": t.get("ramps", [])}


def _key(p):
    return (round(p[0] / KEY), round(p[1] / KEY))


def _unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


class Walk:
    __slots__ = ("id", "line", "width", "cls", "kind", "crossing", "parts")

    def __init__(self, wid, line, width, cls, kind, crossing=False):
        self.id, self.line, self.width, self.cls, self.kind, self.crossing = wid, line, width, cls, kind, crossing
        self.parts = [line]   # the centreline after build_ground's sidewalk replacement (sidewalks.leftover)


def at_grade(t):
    """A walk on the ground: not a bridge, tunnel or indoor corridor. OSM's layer 1 / -1 without a bridge or tunnel
    is mostly only relative (a Mall walk passing over or under a neighbour) and is kept; layer 2 and up is a deck."""
    try:
        layer = int(str(t.get("layer") or 0).split(";")[0])
    except ValueError:
        layer = 0
    return t.get("bridge") in (None, "no") and t.get("tunnel") in (None, "no") and abs(layer) < 2 \
        and t.get("indoor") not in ("yes", "corridor", "room")


def osm_walks(osm, table):
    """The OSM walks with the corrections applied, plus the added ones: [Walk]."""
    out = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if hw not in WALKS or t.get("area") == "yes" or not at_grade(t):
            continue
        fix = table["ways"].get(str(w["id"]), {})
        if fix.get("remove"):
            continue
        line = LineString(fix["path"]) if fix.get("path") else osm.way_line(w)
        if line is None or line.length < 0.3:
            continue
        kind = "steps" if hw == "steps" else "path"
        # a stair is paved like a walk underneath: the 3D flight (flights()) stands on it where the ground climbs
        cls = SURFACE.get(t.get("surface"), "path")
        if fix.get("surface"):
            cls = SURFACES[fix["surface"]]
        if cls is None:
            continue
        crossing = t.get("footway") == "crossing" or hw == "crossing"
        if cls == "path" and t.get("footway") in ("sidewalk", "crossing"):
            cls = "sidewalk"
        width = float(fix.get("width") or parse_length(t.get("width")) or WIDTH[hw])
        out.append(Walk(w["id"], line, width, cls, kind, crossing))
    for a in table["add"]:
        kind = a.get("kind", "path")
        cls = "steps" if kind == "steps" else SURFACES[a.get("surface", "concrete")]
        out.append(Walk(a["id"], LineString(a["path"]), float(a["width"]), cls, kind))
    return out


def _snap_ends(lines):
    """Snap free ends (used by one line only) onto the nearest other line within SNAP m: a walk that stops short of
    the one it joins is extended to it, one that overshoots is trimmed back to it."""
    deg = {}
    for ln in lines:
        c = ln.coords
        for p in (c[0], c[-1]):
            deg[_key(p)] = deg.get(_key(p), 0) + 1
    tree = shapely.STRtree(lines)
    out = []
    for i, ln in enumerate(lines):
        c = list(ln.coords)
        for end in (0, -1):
            p = Point(c[end])
            if deg[_key(c[end])] > 1 or len(c) < 2:
                continue
            best, bd = None, SNAP
            for j in tree.query(p.buffer(SNAP)):
                if j == i:
                    continue
                d = lines[j].distance(p)
                if d < bd:
                    best, bd = j, d
            if best is None or bd < 0.02:
                continue
            q = nearest_points(lines[best], p)[0]
            inner = c[1] if end == 0 else c[-2]
            tx, ty = _unit(c[end][0] - inner[0], c[end][1] - inner[1])     # outward direction of the end
            ux, uy = _unit(q.x - p.x, q.y - p.y)
            if tx * ux + ty * uy > 0.5 or bd < 0.4:
                c[end] = (q.x, q.y)                                         # short of it: extend (or nudge) onto it
        out.append(LineString(c) if LineString(c).length > 0.3 else ln)
    # overshoots: an end that ran up to SNAP m past a crossing line is cut back to the crossing
    tree = shapely.STRtree(out)
    res = []
    for i, ln in enumerate(out):
        c = list(ln.coords)
        L = ln.length
        for end in (0, -1):
            if deg.get(_key(c[end]), 0) > 1:
                continue
            ref = ln
            cut = None
            for j in tree.query(Point(c[end]).buffer(SNAP)):
                if j == i:
                    continue
                x = ref.intersection(out[j])
                for g in getattr(x, "geoms", [x]):
                    if g.geom_type != "Point":
                        continue
                    s = ref.project(g)
                    tail = s if end == 0 else L - s
                    if 0.05 < tail <= SNAP and L - tail > 0.5 and (cut is None or tail < cut[1]):
                        cut = (s, tail)
            if cut is not None:
                s = cut[0]
                ref = substring(ref, s, L) if end == 0 else substring(ref, 0, s)
                if ref.geom_type == "LineString" and ref.length > 0.5:
                    c, L, ln = list(ref.coords), ref.length, ref
        res.append(ln)
    return res


def strips(walks):
    """The walks as crisp strips: [(polygon, cls, angle, width, crossing)]. Lines come from each walk's `parts`."""
    items = [(ln, w) for w in walks for ln in w.parts if ln.length >= 0.3]
    if not items:
        return []
    lines = _snap_ends([ln for ln, _ in items])
    groups = {}
    for ln, (_, w) in zip(lines, items):
        groups.setdefault((w.cls, round(w.width, 2), w.kind, w.crossing), []).append(ln)
    merged = []   # (line, cls, width, kind)
    for (cls, width, kind, crossing), lns in groups.items():
        if crossing:   # crossings stay as drawn (they are cut at the kerbs)
            merged += [(ln, cls, width, kind, True) for ln in lns]
            continue
        m = shapely.line_merge(MultiLineString(lns)) if len(lns) > 1 else lns[0]
        merged += [(g, cls, width, kind, False) for g in getattr(m, "geoms", [m])]
    out = []
    ends = {}     # node key -> [(point, outward unit, width, cls)]
    through = {}  # node key -> [(point, tangent unit, width)] for lines passing through a junction node
    for ln, cls, width, kind, crossing in merged:
        ref = ln.simplify(STRAIGHTEN) if ln.length > 2 * STRAIGHTEN else ln
        if ref.length < 0.3:
            continue
        poly = ref.buffer(width / 2, cap_style="flat", join_style="mitre", mitre_limit=MITRE)
        if not poly.is_valid:
            poly = poly.buffer(0)
        out += [(p, cls, a, width, crossing) for p, a in angled_pieces(poly, ref, width, 12.0)]
        c = list(ref.coords)
        if not ref.is_ring:
            for end, inner in ((c[0], c[1]), (c[-1], c[-2])):
                ends.setdefault(_key(end), []).append((end, _unit(end[0] - inner[0], end[1] - inner[1]), width, cls))
        for k in range(1, len(c) - 1):
            through.setdefault(_key(c[k]), []).append((c[k], _unit(c[k + 1][0] - c[k - 1][0], c[k + 1][1] - c[k - 1][1]), width))
    # junction hubs where two or more strip ends meet: the convex hull of their cross-sections at the node
    for k, es in ends.items():
        if len(es) < 2:
            continue
        pts = []
        for (px, py), (ux, uy), width, _ in es + [(p, t, w, None) for p, t, w in through.get(k, [])]:
            h = width / 2
            pts += [(px - uy * h, py + ux * h), (px + uy * h, py - ux * h)]
        hub = MultiPoint(pts).convex_hull
        if hub.geom_type != "Polygon" or hub.area < 0.05:
            continue
        top = max(es, key=lambda e: (e[3] != "steps", e[2]))
        ang = math.degrees(math.atan2(top[1][1], top[1][0])) % 180
        out.append((hub, top[3], ang, top[2], False))
    return out


RISER = 0.16        # riser height the stair count is estimated with (m)
FLIGHT_TREAD = 0.34  # a flight on a long, gentle steps way is this deep per tread, on its steepest stretch (m)


def _hand_zone(specs):
    """Where the hand-landscaped areas own the stairs: the boundary of every spec that draws ground (surfaces,
    steps or ramps), and 2 m round each of their stairs and ramps."""
    zones = []
    for spec in specs:
        if spec.get("surfaces") or spec.get("steps") or spec.get("ramps"):
            b = spec.get("boundary") or []
            if len(b) >= 3:
                zones.append(Polygon(b).buffer(0))
        for s in spec.get("steps", []) + spec.get("ramps", []):
            try:
                zones.append(Polygon(s["bottom"] + s["top"][::-1]).buffer(2.0))
            except Exception:
                pass
    return shapely.union_all(zones) if zones else Polygon()


def flights(osm, table, specs, buildings=None):
    """3D stair flights for the OSM steps ways outside the hand-landscaped areas (and away from the correction
    file's own stairs), in the landscape `steps` schema. Each straight run of a way is a flight; the stair count
    is the way's `step_count`, else the lidar ground's rise / RISER, shared out over the runs by their rise (a
    level run is a landing). A run much longer than its treads (a gentle way) gets a compact flight on its
    steepest stretch. The renderer takes the flight's end heights from the terrain, so it meets the ground."""
    import numpy as np

    import rasters
    dem = rasters.load()["dem"]

    def z(x, y):
        return float(rasters.sample(dem, np.array([x]), np.array([y]))[0])

    zone = _hand_zone(specs)
    own = [Polygon(s["bottom"] + s["top"][::-1]).buffer(2.0) for s in table["steps"] + table["ramps"]]
    zone = shapely.union_all([zone] + own) if own else zone
    shapely.prepare(zone)
    out = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        if t.get("highway") != "steps" or not at_grade(t):
            continue
        fix = table["ways"].get(str(w["id"]), {})
        if fix.get("remove") or fix.get("flight") is False:
            continue
        line = LineString(fix["path"]) if fix.get("path") else osm.way_line(w)
        if line is None or line.length < 0.8 or zone.intersects(line):
            continue
        width = float(fix.get("width") or parse_length(t.get("width")) or WIDTH["steps"])
        c = list(line.simplify(0.3).coords)
        if z(*c[-1]) < z(*c[0]):
            c.reverse()
        # straight runs (a turn of more than 25 degrees starts a new one)
        runs, start = [], 0
        for k in range(1, len(c) - 1):
            a = math.atan2(c[k][1] - c[start][1], c[k][0] - c[start][0])
            b = math.atan2(c[k + 1][1] - c[k][1], c[k + 1][0] - c[k][0])
            if abs((math.degrees(b - a) + 180) % 360 - 180) > 25:
                runs.append((c[start], c[k]))
                start = k
        runs.append((c[start], c[-1]))
        rise = [max(z(*q) - z(*p), 0.0) for p, q in runs]
        H = sum(rise)
        try:
            total = int(str(fix.get("risers") or t.get("step_count") or 0).split(";")[0])
        except ValueError:
            total = 0
        if H < 0.15 or (not total and H < 0.3):
            continue   # level on the lidar ground: the painted stair is all there is room for
        if not total or not 0.1 <= H / total <= 0.22:
            total = max(2, round(H / RISER))   # the tagged count doesn't fit the ground the flight has to climb
        # a run of more than 40 stairs is split into flights of its own (with a landing between them)
        split = []
        for (p, q), dz in zip(runs, rise):
            m = max(1, math.ceil(total * dz / H / 40))
            split += [((p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m),
                       (p[0] + (q[0] - p[0]) * (i + 0.9 if i < m - 1 else m) / m, p[1] + (q[1] - p[1]) * (i + 0.9 if i < m - 1 else m) / m))
                      for i in range(m)]
        runs = split
        rise = [max(z(*q) - z(*p), 0.0) for p, q in runs]
        H = sum(rise) or H
        for k, ((p, q), dz) in enumerate(zip(runs, rise)):
            n = round(total * dz / H)
            L = math.dist(p, q)
            if n < 1 or L < 0.3 or dz < 0.1:
                continue
            if dz / n < 0.08:
                n = max(1, round(dz / RISER))   # this run climbs less than its share: fewer, real risers
            ux, uy = _unit(q[0] - p[0], q[1] - p[1])
            s0, s1 = 0.0, L
            if L / n > 0.6:
                # a compact flight on the steepest stretch of the run if that stretch holds most of its rise, else one
                # with 0.6 m treads on the steepest stretch it fits
                for Lf in (n * FLIGHT_TREAD, n * 0.6):
                    if Lf >= L:
                        break
                    best, b0, s = -1e9, 0.0, 0.0
                    while s + Lf <= L + 1e-6:
                        d = z(p[0] + ux * (s + Lf), p[1] + uy * (s + Lf)) - z(p[0] + ux * s, p[1] + uy * s)
                        if d > best:
                            best, b0 = d, s
                        s += 0.25
                    if best >= 0.6 * dz or Lf > n * 0.5:
                        s0, s1 = b0, b0 + Lf
                        break
            h = width / 2
            nx, ny = -uy * h, ux * h

            def cross(s):
                cx, cy = p[0] + ux * s, p[1] + uy * s
                return [[round(cx + nx, 2), round(cy + ny, 2)], [round(cx - nx, 2), round(cy - ny, 2)]]
            item = {"id": f"osm{w['id']}_{k}", "bottom": cross(s0), "top": cross(s1), "risers": n, "material": "concrete"}
            # a stair crossing the world's edge (AOI + 40 m terrain pad) has no ground under part of it: leave it out
            x0, y0, x1, y1 = aoi_rect(40)
            if any(not (x0 <= x <= x1 and y0 <= y <= y1) for x, y in item["bottom"] + item["top"]):
                continue
            if buildings is not None:
                quad = Polygon(item["bottom"] + item["top"][::-1])
                if quad.intersection(buildings).area > 0.5 * quad.area:
                    continue
            if n >= 3:
                item["handrails"] = "both" if width < 5 else "all"
            out.append(item)
    return out


def areas(table):
    """The correction file's paved areas: [(polygon, cls, angle | None)]."""
    res = []
    for a in table["areas"]:
        poly = Polygon(a["polygon"]).buffer(0)
        if not poly.is_empty:
            res.append((poly, SURFACES[a.get("surface", "concrete")], a.get("angle")))
    return res
