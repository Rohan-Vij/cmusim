"""Campus walks as crisp, straight-edged strips: OSM footways plus the corrections in data/campus_paths.json.

Called by build_ground.py (the ground pieces) and build_landscape.py (the 3D stairs and ramps of `steps` / `ramps`).

The network
  Every footway, path, cycleway, pedestrian street and stair way (and every `add` entry) is one centreline with a
  width and a ground class. connect() joins the network to the street sidewalks and the paving around it: a free end
  pointing at paving within REACH m is carried on into it, sidewalk spurs that lead nowhere are dropped. Ends that
  stop short of another walk (or overshoot it) by up to SNAP m are snapped onto it. Chains of the same class and width are merged across their shared nodes, straightened (Douglas-Peucker,
  STRAIGHTEN m: OSM's hand-traced jitter, not its real curves) and buffered with flat ends and mitred bends, so a
  walk has constant width, square ends and sharp corners. Where two or more strip ends meet, a junction hub (the
  convex hull of the strip ends' cross-sections) fills the wedge between them with straight edges instead of
  overlapping round caps. Strips are split where they turn (sidewalks.angled_pieces) so the scored joints stay square
  to the walk.

  tidy()    clears what a hand-landscaped area leaves of the OSM strips round it: slivers beside a spec's own walk and
            short stubs behind the joint of two pavings. A crossing way is asphalt on the roadway only (build_ground).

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
from shapely.ops import nearest_points, substring, unary_union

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


# road widths for the deck footprints of OSM bridges (bridge_decks); a road deck carries its sidewalks / cycle track
# beyond the carriageway, up to DECK_WALKS m each side
ROAD_WIDTH = {"motorway": 14.0, "trunk": 13.0, "primary": 12.0, "secondary": 10.5, "tertiary": 9.0, "residential": 8.5,
              "unclassified": 7.0, "service": 5.0, "living_street": 6.0}
DECK_WALKS = 6.0
DECK_ALONG = 30.0      # degrees: a walk within this of a deck's direction, inside its footprint, runs on the deck


def bridge_decks(osm):
    """Footprints of the OSM bridges: [(centreline, polygon)]. A walk mapped as its own way along a bridge without a
    bridge tag of its own (a cycle track or sidewalk drawn beside the road) lies on the deck, not on the valley floor."""
    out = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if t.get("bridge") in (None, "no") or not hw:
            continue
        line = osm.way_line(w)
        if line is None or line.length < 5:
            continue
        width = parse_length(t.get("width"))
        if hw in ROAD_WIDTH:
            half = max(width or 0, ROAD_WIDTH[hw]) / 2 + DECK_WALKS
        else:
            half = (width or WIDTH.get(hw, 2.5)) / 2 + 1.0
        out.append((line, line.buffer(half, cap_style="flat")))
    return out


def off_decks(line, decks, tree):
    """`line` without the stretches that run along a bridge deck (inside its footprint, within DECK_ALONG degrees of
    its direction, over 3 m long): [LineString]. Walks crossing under a bridge keep their full length."""
    cut = []
    for k in tree.query(line):
        dl, dp = decks[k]
        inter = line.intersection(dp)
        for piece in getattr(inter, "geoms", [inter]):
            if piece.geom_type != "LineString" or piece.length < 3:
                continue
            a, b = piece.coords[0], piece.coords[-1]
            s = dl.project(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
            p0, p1 = dl.interpolate(max(s - 2, 0)), dl.interpolate(min(s + 2, dl.length))
            ang = abs(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(p1.y - p0.y, p1.x - p0.x))) % 180
            if min(ang, 180 - ang) <= DECK_ALONG:
                cut.append(dp)
                break
    if not cut:
        return [line]
    rest = line.difference(shapely.union_all(cut))
    return [g for g in getattr(rest, "geoms", [rest]) if g.geom_type == "LineString" and g.length >= 0.3]


def osm_walks(osm, table):
    """The OSM walks with the corrections applied, plus the added ones: [Walk]. Stretches that run along a bridge deck
    (bridge_decks) are dropped: the deck carries them (pipeline/build_bridges.py)."""
    decks = bridge_decks(osm)
    deck_tree = shapely.STRtree([p for _, p in decks]) if decks else None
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
        for part in (off_decks(line, decks, deck_tree) if deck_tree is not None and not fix.get("path") else [line]):
            out.append(Walk(w["id"], part, width, cls, kind, crossing))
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


def connect(walks, band, barriers, entrances, kerbed=None):
    """Join the walk network to itself and to the paving around it (`band`: the generated street sidewalks, the OSM
    plazas, the correction file's areas and the hand-landscaped areas' paving), on each walk's `parts` (after
    build_ground's sidewalk replacement):
      stubs   a piece left over from a replaced OSM sidewalk (or a crossing way's tail behind the kerb) that touches the
              sidewalk at one end and leads nowhere at the other, shorter than STUB m, is dropped: it was the OSM
              sidewalk's own spur, and would be a stray strip of paving behind the real one. So is a crossing way's tail
              behind the `kerbed` carriageway that leads nowhere.
      ends    a free end (touching no other walk or the sidewalk) that points at another walk or the sidewalk within
              REACH m is carried straight on into it; one that has paving within LINK m to the side is linked to the
              nearest point. Never through `barriers` (buildings, the kerbed carriageway), and never from an end at a
              building door (within DOOR m of `entrances`, the building footprints): those ends are real."""
    parts = [(w, ln) for w in walks for ln in w.parts if ln.length >= 0.3]
    stats = {"stubs": 0, "carried": 0, "linked": 0}
    if not parts:
        return stats
    lines = [ln for _, ln in parts]
    tree = shapely.STRtree(lines)
    strips_ = [ln.buffer(w.width / 2, cap_style="flat") for w, ln in parts]
    shapely.prepare(band)

    def touching(i, p, tol=0.3):
        if band.distance(p) <= tol:
            return True
        return any(j != i and lines[j].distance(p) <= tol for j in tree.query(p.buffer(tol)))

    def free(i, p):
        return not touching(i, p) and not any(j != i and strips_[j].distance(p) <= 0.2 for j in tree.query(p.buffer(0.5)))

    if kerbed is not None:
        # a crossing way's tail behind the kerb that leads nowhere (its OSM sidewalk replaced, or the corner paved by a
        # spec) is cut off at the kerb
        cut = False
        for i, (w, ln) in enumerate(parts):
            if not w.crossing:
                continue
            keep = ln
            for t in getattr(ln.difference(kerbed), "geoms", [ln.difference(kerbed)]):
                if t.geom_type != "LineString" or t.length >= STUB or t.length < 0.05:
                    continue
                a, b = Point(t.coords[0]), Point(t.coords[-1])
                near_, far = (a, b) if kerbed.distance(a) < kerbed.distance(b) else (b, a)
                if kerbed.distance(near_) < 0.3 and kerbed.distance(far) > 0.3 and free(i, far) and entrances.distance(far) > DOOR:
                    keep = keep.difference(t.buffer(0.02, cap_style="flat"))
            if keep is not ln:
                cut = True
                ls = [g for g in getattr(keep, "geoms", [keep]) if g.geom_type == "LineString" and g.length >= 0.3]
                parts[i] = (w, max(ls, key=lambda g: g.length) if ls else LineString())
                stats["stubs"] += 1
        if cut:
            parts = [(w, ln) for w, ln in parts if not ln.is_empty and ln.length >= 0.3]
            lines = [ln for _, ln in parts]
            tree = shapely.STRtree(lines)
            strips_ = [ln.buffer(w.width / 2, cap_style="flat") for w, ln in parts]
    drop = set()
    for i, (w, ln) in enumerate(parts):
        if w.kind == "steps" or ln.length >= STUB:
            continue
        a, b = Point(ln.coords[0]), Point(ln.coords[-1])
        for p, q in ((a, b), (b, a)):
            if band.distance(p) <= 0.35 and free(i, q) and entrances.distance(q) > DOOR:
                drop.add(i)
    new = {}
    for i, (w, ln) in enumerate(parts):
        if i in drop:
            continue
        c = list(ln.coords)
        if len(c) < 2:
            continue
        for end, inner in ((0, 1), (-1, -2)):
            p = Point(c[end])
            if not free(i, p) or entrances.distance(p) <= DOOR:
                continue
            ux, uy = _unit(c[end][0] - c[inner][0], c[end][1] - c[inner][1])
            ray = LineString([c[end], (c[end][0] + ux * REACH, c[end][1] + uy * REACH)])
            best = None
            for g in [band] + [strips_[j] for j in tree.query(ray.buffer(w.width / 2)) if j != i and j not in drop]:
                x = ray.intersection(g)
                if not x.is_empty:
                    d = p.distance(x)
                    if best is None or d < best:
                        best = d
            kind = "carried"
            if best is not None:
                q = (c[end][0] + ux * (best + 0.3), c[end][1] + uy * (best + 0.3))
            else:
                kind = "linked"
                # paving off to the side, close by: a straight link to its nearest point
                near = [band] + [strips_[j] for j in tree.query(p.buffer(LINK)) if j != i and j not in drop]
                cand = [(g.distance(p), g) for g in near if not g.is_empty and g.distance(p) <= LINK]
                if not cand:
                    continue
                d, g = min(cand, key=lambda t: t[0])
                n = nearest_points(g, p)[0]
                vx, vy = _unit(n.x - p.x, n.y - p.y)
                if vx * ux + vy * uy < -0.2:
                    continue   # behind the end: the walk turned away from it
                q = (n.x + vx * 0.3, n.y + vy * 0.3)
            seg = LineString([c[end], q])
            if barriers.intersects(seg.buffer(w.width / 2 - 0.1, cap_style="flat")):
                continue
            c = [q] + c if end == 0 else c + [q]
            stats[kind] += 1
        new[i] = LineString(c)
    for w in walks:
        w.parts = []
    for i, (w, ln) in enumerate(parts):
        if i in new:
            w.parts.append(new[i])
    stats["stubs"] += len(drop)
    return stats


STUB = 5.0     # a sidewalk spur shorter than this that leads nowhere is dropped (m)
REACH = 6.0    # a free walk end is carried straight on into paving this close ahead (m)
LINK = 2.0     # or linked to paving this close to the side (m)
DOOR = 1.5     # a walk ending this close to a building ends at its door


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


def _parts(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and not p.is_empty]


def tidy(pieces, spec_walks, paving, carriage, keep):
    """What is left of the walks round a hand-landscaped area, cleaned up in place (`pieces`: [cls, polygon, angle,
    width]): a spec draws a walk a little beside OSM's line, and the rest of the OSM strip showed as a second, narrow
    walk along it; and where a spec's paving meets the street sidewalk, the end of an OSM sidewalk poked out behind both.

      beside   the part of a strip narrower than BESIDE of its width that runs along a spec's walk (`spec_walks`): dropped,
               unless it is where the strip itself runs in under the spec's walk at a shallow angle (a taper)
      stub     a leftover up to STUB m² touching only one connected piece of paving (the specs', the sidewalks', the
               plazas'), away from buildings and stairs (`keep`) and from any road (`carriage`): dropped"""
    n_beside = n_stubs = 0
    shapely.prepare(spec_walks)
    for pc in pieces:
        g, width = pc[1], pc[3]
        if g.is_empty or not spec_walks.intersects(g.buffer(0.05)):
            continue
        r = width * BESIDE / 2
        whole = g.buffer(-r, join_style="mitre").buffer(r + 0.02, join_style="mitre")
        thin = g.difference(whole)
        near = spec_walks.intersection(g.buffer(1.0)).buffer(0.06)
        for t in _parts(thin):
            taper = t.exterior.intersection(whole.buffer(0.03)).length > TAPER * width * BESIDE
            if not taper and t.length / 2 > 2.5 and t.exterior.intersection(near).length > 0.35 * t.exterior.length:
                g = g.difference(t.buffer(0.01, join_style="mitre"))
                n_beside += 1
        pc[1] = g
    rest = unary_union([pc[1].buffer(0.05, join_style="mitre") for pc in pieces if not pc[1].is_empty])
    around = unary_union([paving, spec_walks])
    shapely.prepare(around)
    drop = []
    for c in _parts(rest):
        if c.area > STUB or keep.distance(c) < 1.5 or carriage.distance(c) < 0.4 or not spec_walks.intersects(c.buffer(0.3)):
            continue
        touch = [t for t in _parts(around.intersection(c.buffer(0.5)).buffer(0.03)) if t.distance(c) < 0.15]
        if len(touch) == 1:
            drop.append(c)
    if drop:
        n_stubs, gone = len(drop), unary_union(drop).buffer(0.01)
        shapely.prepare(gone)
        for pc in pieces:
            if gone.intersects(pc[1]):
                pc[1] = pc[1].difference(gone)
    return n_beside, n_stubs


BESIDE = 0.7       # a leftover narrower than this share of its walk's width is no walk of its own
TAPER = 0.85       # a leftover joined to the rest of its strip over this share of that width tapers off
STUB = 10.0        # m²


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
