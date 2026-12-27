"""Structured street sidewalks, generated along the kerbs of build_ground.build_streets().

The model: every kerb run (the major carriageway's edge, roadway on its LEFT) is walked in 1 m stations. Each
station is matched to the street it runs along (the nearest parallel major road) and the side of that street
(north / south / east / west); stations that match no street are corner returns. Per street side the sidewalk is a
band of `width` m behind a tree lawn of `lawn` m (0 = the sidewalk meets the kerb), so it follows the kerb, its
rounded corner returns and its drops exactly instead of OSM's hand-traced offsets.

  presence  the side has a sidewalk where OSM maps one along it (a footway=sidewalk way, or another parallel
            footway, found by a ray cast from the kerb up to SEARCH m back, not through a building) or the road
            way's sidewalk / sidewalk:<side> tag says yes; never where the tag says no. Gaps up to GAP_FILL m
            (driveways, breaks in OSM, short corners) are paved through, corner returns between two sidewalks
            are paved (up to CORNER_FILL m, and always where a crosswalk lands on the corner), a sidewalk that stops
            within GAP_FILL m of a crosswalk landing runs on to it, isolated pieces under MIN_RUN m are dropped, and a
            crosswalk landing on a side without a sidewalk gets a landing pad.
  profile   data/sidewalks.json: width and tree lawn per street and side (checked against imagery), `overrides`
            near a point, else the default for the road class. Not OSM's offsets: where it draws a sidewalk a few
            metres off the kerb, imagery mostly shows it against the kerb.
  corners   no tree lawn within CORNER_EXT m of a corner return: the corner is paved from the kerb to the back
            of the sidewalk, as one pad, so the crosswalk ramps land on paving.
  shifts    where the band moves between the kerb and a tree lawn, so that its two parts would only touch, it is paved
            across over SHIFT_L m.
  joins     driveway aprons: where a minor drivable way crosses the tree lawn it is paved, and the sidewalk runs
            on across the driveway (it is drawn over the minor carriageway). Crosswalk landings pave the lawn in
            front of the ramp. The band stops at buildings and at the major carriageway.
  joints    the band is split where the kerb turns by more than ANGLE_TOL degrees; each piece carries the kerb
            direction as its pattern angle, so the scored transverse joints (groundcover.ts `sidewalk`) are square
            to the walk everywhere.
  scope     hand-landscaped areas are left as they are: a kerb with a landscape spec surface (or steps / ramp)
            within SPEC_PROBE m behind it gets no generated sidewalk, the band never runs under spec surfaces, and
            the OSM footways there are drawn as before.

The OSM footways the band replaces are cut out: every footway loses its stretches inside the corridor (the band +
ABSORB m, or as deep as OSM drew that side's sidewalk), a leftover piece lying wholly within MARGIN m of the corridor
(the old sidewalk drawn a little further back) is dropped, a piece that stopped there gets a straight link to the band,
and every remaining path is cut back to the band's edge so it joins the sidewalk instead of patching over it.
"""
import json
import math

import shapely
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import nearest_points, split, substring, unary_union

from config import ROOT

TABLE = ROOT / "data" / "sidewalks.json"
LANDSCAPE_DIR = ROOT / "data" / "landscape"

STEP = 1.0          # station spacing along a kerb run (m)
PARALLEL = 0.8      # |cos| between kerb and road / footway directions to count as running along it
GAP_FILL = 16.0     # gaps in a side's sidewalk up to this long are paved through
CORNER_FILL = 40.0  # a corner return between two sidewalks is paved up to this long
MIN_RUN = 6.0       # isolated sidewalk pieces shorter than this are dropped (unless a crosswalk lands there)
CORNER_EXT = 1.5    # the lawn-free corner pad reaches this far past the corner return
SEARCH = 9.0        # how far behind the kerb an OSM footway counts as this side's sidewalk
GENERIC_MAX = 6.0   # untagged footways count only this close to the kerb
ABSORB = 2.0        # footway stretches inside the band + this margin are replaced by it
MARGIN = 1.5        # and a leftover piece lying wholly within this of that corridor is dropped
ANGLE_TOL = 15.0    # a new joint direction where the kerb turns by more than this (deg)
BLD_GAP = 10.0      # a building footprint within 1.5 m of the kerb for up to this long doesn't break the sidewalk
SPEC_PROBE = 6.0    # a kerb is left to a landscape spec that authors any surface this close behind it
SHIFT_LAP = 1.2     # where the band moves sideways and its two parts overlap by less than this, it is paved across ...
SHIFT_L = 3.0       # ... over this length along the kerb (m)
LANDING_W = 2.0     # depth of a crosswalk landing pad on a side without a sidewalk
FOOT = {"footway", "path", "pedestrian", "cycleway"}

# station states
X, NO, N, C, Y, L = "x", "no", "n", "c", "y", "l"   # excluded, tagged no, none, corner, sidewalk, landing


def load_table():
    try:
        t = json.loads(TABLE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        t = {}
    return {"defaults": t.get("defaults", {}), "streets": t.get("streets", {}),
            "overrides": [{**o, "_pt": Point(o["near"])} for o in t.get("overrides", [])]}


SPEC_PAVING = {"concrete", "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "asphalt", "granite", "stone",
               "cobble", "gravel", "wood_deck", "tactile", "crosswalk", "setts"}


def spec_zones(paving_only=False, but=()):
    """What the hand-landscaped areas author on the ground: their surfaces, steps and ramps (only the walkable paving
    with `paving_only`, without the types in `but`)."""
    zones = []
    for path in sorted(LANDSCAPE_DIR.glob("*.json")):
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for sf in spec.get("surfaces", []):
            if paving_only and (sf.get("type") not in SPEC_PAVING or sf["type"] in but):
                continue
            try:
                zones.append(Polygon(sf["polygon"], sf.get("holes") or []).buffer(0))
            except Exception:
                pass
        for st in spec.get("steps", []) + spec.get("ramps", []):
            try:
                zones.append(Polygon(st["bottom"] + st["top"][::-1]).buffer(0))
            except Exception:
                pass
    zones = [z for z in zones if not z.is_empty]
    return unary_union(zones) if zones else Polygon()


def _unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def _tangent(line, s, h=0.6):
    L = line.length
    a, b = line.interpolate(max(s - h, 0.0)), line.interpolate(min(s + h, L))
    return _unit(b.x - a.x, b.y - a.y)


def _sub(line, a, b, closed):
    """Sub-line from arc length a to b (a < b); on a closed ring the range may run past either end and wraps."""
    L = line.length
    if not closed:
        return substring(line, max(a, 0.0), min(b, L))
    b = min(b, a + L)
    shift = math.floor(a / L) * L
    a, b = a - shift, b - shift
    if b <= L:
        return substring(line, a, b)
    coords = list(substring(line, a, L).coords) + list(substring(line, 0.0, b - L).coords)[1:]
    return LineString(coords) if len(coords) >= 2 else LineString()


def _tag_side(tags, which):
    """'yes' | 'no' | 'separate' | None for the road way's `which` ('left'/'right') side."""
    def norm(v):
        if v in ("yes", "both", "left", "right"):
            return "yes"
        if v in ("no", "none"):
            return "no"
        if v == "separate":
            return "separate"
        return None
    v = tags.get(f"sidewalk:{which}") or tags.get("sidewalk:both")
    if v:
        return norm(v)
    v = tags.get("sidewalk")
    if v in ("left", "right"):
        return "yes" if v == which else "no"
    return norm(v)


def _heading_breaks(line, tol):
    """Arc lengths where a polyline turns more than `tol` degrees away from the current run's direction."""
    coords = list(line.simplify(0.15).coords)
    out, s, h0 = [], 0.0, None
    for a, b in zip(coords, coords[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 1e-6:
            continue
        h = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        if h0 is not None and abs((h - h0 + 180) % 360 - 180) > tol:
            out.append(line.project(Point(a)))
            h0 = None
        if h0 is None:
            h0 = h
        s += seg
    return out


def angled_pieces(poly, ref, depth, tol=ANGLE_TOL):
    """Split `poly` (paving along the reference line `ref`, within `depth` m of it on either side) where `ref` turns
    by more than `tol` degrees; each piece gets the direction of its stretch of `ref` (deg CCW from east, 0..180)."""
    if poly.is_empty:
        return []
    cuts = []
    for s in _heading_breaks(ref, tol):
        p = ref.interpolate(s)
        tx, ty = _tangent(ref, s, 0.3)
        nx, ny = ty, -tx
        cuts.append(LineString([(p.x - nx * depth, p.y - ny * depth), (p.x + nx * depth, p.y + ny * depth)]))
    pieces = [poly]
    if cuts:
        try:
            pieces = list(split(poly, MultiLineString(cuts)).geoms)
        except Exception:
            pieces = [poly]
    out = []
    breaks = [0.0] + _heading_breaks(ref, tol) + [ref.length]
    for g in pieces:
        for part in getattr(g, "geoms", [g]):
            if part.geom_type != "Polygon" or part.area < 0.05:
                continue
            s = ref.project(part.representative_point())
            k = max(i for i, b in enumerate(breaks[:-1]) if b <= s + 1e-9)
            a, b = ref.interpolate(breaks[k]), ref.interpolate(breaks[k + 1])
            if a.distance(b) < 0.5:
                tx, ty = _tangent(ref, s)
            else:
                tx, ty = _unit(b.x - a.x, b.y - a.y)
            out.append((part, math.degrees(math.atan2(ty, tx)) % 180))
    return out


class Sidewalks:
    """The generated sidewalks: ground pieces, the band (for joining paths to it), the absorb corridor, and the
    structured model for streets.json."""

    def __init__(self):
        self.pieces = []            # (polygon, angle)
        self.band = Polygon()
        self.corridor = Polygon()
        self.margin = Polygon()   # the corridor + MARGIN m
        self.model = []             # streets.json "sidewalks"
        self.stats = {}

    def cut(self, g):
        """`g` minus the sidewalk band (robust overlay on a 1 cm grid when the exact one fails)."""
        if self.band.is_empty or not self.band.intersects(g):
            return g
        try:
            return g.difference(self.band)
        except shapely.errors.GEOSException:
            return shapely.difference(shapely.make_valid(g), self.band, grid_size=0.01)

    def leftover(self, line):
        """A footway minus its stretches inside the corridor (the OSM sidewalks the band replaces); a piece that
        stopped at the corridor is joined to the band by a short straight link to its nearest point."""
        if self.corridor.is_empty or not self.corridor.intersects(line):
            return [line]
        rest = line.difference(self.corridor)
        out = []
        for g in getattr(rest, "geoms", [rest]):
            if g.geom_type != "LineString" or g.length < 1.0:
                continue
            if self.margin.contains(g):
                continue   # the replaced sidewalk drawn a little further back than the corridor reaches: not a walk of its own
            c = list(g.coords)
            for end in (0, -1):
                p = Point(c[end])
                if self.corridor.distance(p) > 0.2:
                    continue
                d = self.band.distance(p)
                if d < 8.0:
                    q = nearest_points(self.band, p)[0]
                    ux, uy = _unit(q.x - p.x, q.y - p.y)
                    link = (q.x + ux * 0.3, q.y + uy * 0.3)
                    c = [link] + c if end == 0 else c + [link]
            out.append(LineString(c))
        return out


def build(osm, curbs, major, roads, crosswalks, major_carriage, buildings, clip):
    """curbs: build_streets' kerb runs ({"path", "closed"?, "drops"?}); major / roads: its road dicts
    ({"name", "hw", "line", "prof", "poly", "tags"}); crosswalks: its crosswalk dicts ({"line", "poly", "width"})."""
    table = load_table()
    zones = spec_zones()
    shapely.prepare(zones)
    bld = [b for b in buildings if b is not None and not b.is_empty]
    bld_tree = shapely.STRtree(bld) if bld else None
    bld_union = unary_union(bld) if bld else Polygon()
    road_tree = shapely.STRtree([r["line"] for r in major]) if major else None
    minor = unary_union([r["poly"].buffer(0.3) for r in roads if not any(r is m for m in major)])
    cw_corr = unary_union([_extend(c["line"], 3.0).buffer(c["width"] / 2 + 0.4, cap_style="flat") for c in crosswalks]) \
        if crosswalks else Polygon()

    # OSM footways behind the kerbs: (line, tagged sidewalk)
    feet = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if hw not in FOOT or t.get("footway") == "crossing" or t.get("area") == "yes" \
                or t.get("layer", "0") not in ("0", "") or t.get("tunnel") not in (None, "no") \
                or t.get("bridge") not in (None, "no") or t.get("indoor") in ("yes", "corridor"):
            continue
        line = osm.way_line(w)
        if line is not None and line.intersects(clip):
            feet.append((line, t.get("footway") == "sidewalk"))
    foot_tree = shapely.STRtree([f[0] for f in feet]) if feet else None

    def evidence(px, py, tx, ty, nx, ny):
        """Offset behind the kerb of the first OSM sidewalk (else parallel footway) along the normal ray."""
        end = (px + nx * SEARCH, py + ny * SEARCH)
        ray = LineString([(px + nx * 0.2, py + ny * 0.2), end])
        stop = SEARCH
        start = Point(px, py)
        if bld_tree is not None:
            for k in bld_tree.query(ray):
                hit = ray.intersection(bld[k])
                if not hit.is_empty:
                    stop = min(stop, start.distance(hit))
        best = {True: None, False: None}
        if foot_tree is None:
            return None
        for k in foot_tree.query(ray):
            line, tagged = feet[k]
            hit = ray.intersection(line)
            if hit.is_empty:
                continue
            for h in getattr(hit, "geoms", [hit]):
                if h.geom_type != "Point":
                    continue
                d = 0.2 + ray.project(h)
                if d > stop or (not tagged and d > GENERIC_MAX):
                    continue
                fx, fy = _tangent(line, line.project(h), 1.0)
                if abs(fx * tx + fy * ty) < PARALLEL:
                    continue
                if best[tagged] is None or d < best[tagged]:
                    best[tagged] = d
        return best[True] if best[True] is not None else best[False]

    def match_road(px, py, tx, ty):
        if road_tree is None:
            return None
        p = Point(px, py)
        best = None
        for k in road_tree.query(p.buffer(16.0)):
            r = major[k]
            d = r["line"].distance(p)
            if d > r["prof"]["width"] / 2 + 3.0:
                continue
            s = r["line"].project(p)
            rx, ry = _tangent(r["line"], s, 1.5)
            if abs(rx * tx + ry * ty) < PARALLEL:
                continue
            if best is None or d < best[0]:
                q = r["line"].interpolate(s)
                best = (d, r, rx, ry, q.x, q.y)
        if best is None:
            return None
        _, r, rx, ry, qx, qy = best
        left = rx * (py - qy) - ry * (px - qx) > 0
        if abs(rx) >= abs(ry):
            compass = "north" if py > qy else "south"
        else:
            compass = "east" if px > qx else "west"
        which = "left" if left else "right"
        if r["tags"].get("oneway") == "-1":     # build_streets reversed the line; tags follow the OSM way
            which = "right" if left else "left"
        return r, compass, _tag_side(r["tags"], which)

    def profile(e, base):
        """the street side's profile, or an override near this station"""
        for o in table["overrides"]:
            if ("width" in o or "lawn" in o) and o["_pt"].distance(Point(e["x"], e["y"])) <= float(o.get("radius", 20)) \
                    and (not o.get("name") or o["name"] == e["road"]["name"]) and (not o.get("side") or o["side"] == e["compass"]):
                return {"width": float(o.get("width", base["width"])), "lawn": float(o.get("lawn", base["lawn"])), "src": "override"}
        return base

    def profile_base(r, compass):
        d = table["defaults"].get(r["hw"], table["defaults"].get("default", {"width": 1.8, "lawn": 0.0}))
        st = table["streets"].get(r["name"]) if r["name"] else None
        if st:
            sd = {**{k: v for k, v in st.items() if k in ("width", "lawn")}, **(st.get(compass) or {})}
            if "width" in sd:
                return {"width": float(sd["width"]), "lawn": float(sd.get("lawn", 0.0)), "src": "table"}
        return {"width": float(d.get("width", 1.8)), "lawn": float(d.get("lawn", 0.0)), "src": "default"}

    def override_present(r, compass, px, py):
        for o in table["overrides"]:
            if "present" in o and o["_pt"].distance(Point(px, py)) <= float(o.get("radius", 20)) \
                    and (not o.get("name") or (r is not None and o["name"] == r["name"])) \
                    and (not o.get("side") or o["side"] == compass):
                return bool(o["present"])
        side = (table["streets"].get(r["name"]) or {}).get(compass) if r is not None and r["name"] else None
        if side and "present" in side:
            return bool(side["present"])
        return None

    out = Sidewalks()
    bands, corridors, pending = [], [], []
    n_st = {k: 0 for k in (Y, C, L)}
    for run in curbs:
        line = LineString(run["path"])
        closed = bool(run.get("closed"))
        if closed and line.coords[0] != line.coords[-1]:
            line = LineString(list(line.coords) + [line.coords[0]])
        Lr = line.length
        if Lr < 2.0:
            continue
        n = max(2, int(math.ceil(Lr / STEP)) + 1)
        ss = [Lr * k / (n - 1) for k in range(n)]
        if closed:
            ss = ss[:-1]
        ds = ss[1] - ss[0] if len(ss) > 1 else STEP
        drops = [(a, b) for a, b, kind in run.get("drops", []) if kind == "crosswalk"]
        st = []   # per station: dict(state, key, road, compass, off, p, n)
        for s in ss:
            p = line.interpolate(s)
            tx, ty = _tangent(line, s)
            nx, ny = ty, -tx          # roadway on the left: the sidewalk side is the right
            e = {"s": s, "x": p.x, "y": p.y, "nx": nx, "ny": ny, "key": None, "off": None, "road": None}
            probe = Point(p.x + nx * 1.5, p.y + ny * 1.5)
            # a hand-landscaped area that paves (or plants) the ground behind this kerb keeps it
            spec = LineString([(p.x + nx * 0.3, p.y + ny * 0.3), (p.x + nx * SPEC_PROBE, p.y + ny * SPEC_PROBE)])
            if zones.intersects(spec) or not clip.contains(p) or (not bld_union.is_empty and bld_union.contains(probe)):
                e["state"] = X
                e["bld"] = not zones.intersects(spec) and clip.contains(p)
                st.append(e)
                continue
            m = match_road(p.x, p.y, tx, ty)
            if m is None:
                pres = override_present(None, None, p.x, p.y)
                e["state"] = C if pres is None else (Y if pres else NO)
                st.append(e)
                continue
            r, compass, tag = m
            e["road"], e["compass"] = r, compass
            e["key"] = (r["name"] or f"#{r['id']}", compass)
            off = evidence(p.x, p.y, tx, ty, nx, ny)
            e["off"] = off
            pres = override_present(r, compass, p.x, p.y)
            if pres is not None:
                e["state"] = Y if pres else NO
            elif tag == "no":
                e["state"] = NO
            elif off is not None or tag == "yes":
                e["state"] = Y
            else:
                e["state"] = N
            st.append(e)
        m = len(st)
        if m == 0:
            continue

        def runs_of(pred):
            return _runs(st, closed, pred)

        # paved through: short gaps and corner returns between sidewalks
        for i0, i1 in runs_of(lambda e: e["state"] in (N, C)):
            b = st[(i0 - 1) % m] if (closed or i0 > 0) else None
            a = st[(i1 + 1) % m] if (closed or i1 + 1 < m) else None
            landed = [k for k in range(i0, i1 + 1) if any(a_ - 0.8 <= st[k % m]["s"] <= b_ + 0.8 for a_, b_ in drops)]
            if b is not None and a is not None and b["state"] == Y and a["state"] == Y:
                length = (i1 - i0 + 1) * ds
                loose = sum(st[k % m]["state"] == N for k in range(i0, i1 + 1)) * ds
                # a corner where a crosswalk lands is paved between the two sidewalks however little of it OSM maps
                if length <= GAP_FILL or (length <= CORNER_FILL and (loose <= GAP_FILL or landed)):
                    for k in range(i0, i1 + 1):
                        st[k % m]["state"] = Y
            elif landed and (b is not None and b["state"] == Y or a is not None and a["state"] == Y):
                # a sidewalk on one side only: it runs on to the crosswalk landing near its end
                if b is not None and b["state"] == Y and (landed[0] - i0) * ds <= GAP_FILL:
                    for k in range(i0, landed[-1] + 1 if (landed[-1] - i0) * ds <= GAP_FILL + 4 else landed[0] + 1):
                        st[k % m]["state"] = Y
                if a is not None and a["state"] == Y and (i1 - landed[-1]) * ds <= GAP_FILL:
                    for k in range(landed[0] if (i1 - landed[0]) * ds <= GAP_FILL + 4 else landed[-1], i1 + 1):
                        st[k % m]["state"] = Y
        # a building corner reaching the kerb for a metre or two doesn't break the sidewalk past it (the band is cut
        # round the footprint)
        for i0, i1 in runs_of(lambda e: e["state"] == X and e.get("bld")):
            b = st[(i0 - 1) % m] if (closed or i0 > 0) else None
            a = st[(i1 + 1) % m] if (closed or i1 + 1 < m) else None
            if b is not None and a is not None and b["state"] == Y and a["state"] == Y and (i1 - i0 + 1) * ds <= BLD_GAP:
                for k in range(i0, i1 + 1):
                    st[k % m]["state"] = Y
                    st[k % m]["key"], st[k % m]["road"], st[k % m]["compass"] = b["key"], b["road"], b.get("compass")
        # isolated short pieces go, unless a crosswalk lands on them
        for i0, i1 in runs_of(lambda e: e["state"] == Y):
            if (i1 - i0 + 1) * ds < MIN_RUN and not any(a - 1 <= st[k % m]["s"] <= b + 1 for k in range(i0, i1 + 1) for a, b in drops):
                for k in range(i0, i1 + 1):
                    st[k % m]["state"] = N
        # crosswalk landings where no sidewalk is
        for a, b in drops:
            for e in st:
                if a - 0.8 <= e["s"] <= b + 0.8 and e["state"] in (N, C):
                    e["state"] = L
        pending.append((run, line, closed, Lr, ds, st))

    # one profile per street side (so a street is consistent along its length)
    first = {}
    for *_, st in pending:
        for e in st:
            if e["key"] is not None and e["state"] == Y:
                first.setdefault(e["key"], e)
    side_prof = {k: profile_base(e["road"], e["compass"]) for k, e in first.items()}

    for run, line, closed, Lr, ds, st in pending:
        m = len(st)

        def runs_of(pred):
            return _runs(st, closed, pred)

        for i0, i1 in runs_of(lambda e: e["state"] == Y):
            for q in range(i0, i1 + 1):
                e = st[q % m]
                if e["key"] is not None:
                    pr = profile(e, side_prof[e["key"]])
                    e["lawn"], e["width"], e["src"] = pr["lawn"], pr["width"], pr["src"]
            # corner returns (no street): no lawn, as deep as the deeper neighbour
            k = i0
            while k <= i1:
                if st[k % m].get("width") is not None:
                    k += 1
                    continue
                j = k
                while j + 1 <= i1 and st[(j + 1) % m].get("width") is None:
                    j += 1
                depth = max([st[q % m]["lawn"] + st[q % m]["width"] for q in (k - 1, j + 1)
                             if i0 <= q <= i1 and st[q % m].get("width") is not None] or [2.0])
                for q in range(k, j + 1):
                    st[q % m]["lawn"], st[q % m]["width"], st[q % m]["corner"] = 0.0, depth, True
                # the corner pad reaches CORNER_EXT past the return
                ext = int(round(CORNER_EXT / ds))
                for q in list(range(k - ext, k)) + list(range(j + 1, j + 1 + ext)):
                    if i0 <= q <= i1 and st[q % m].get("width") is not None and not st[q % m].get("corner"):
                        e = st[q % m]
                        e["width"], e["lawn"], e["corner"] = e["lawn"] + e["width"], 0.0, True
                k = j + 1
        for e in st:
            if e["state"] == L:
                e["lawn"], e["width"] = 0.0, LANDING_W
            if e["state"] in (Y, L):
                n_st[L if e["state"] == L else (C if e.get("corner") else Y)] += 1
        # where the kerb has unpaved ground right behind it (a tree lawn, or no sidewalk at all): streets.ts gives
        # the kerb a short, steep back there instead of the slope that lifts a sidewalk's edge
        soft = []
        for e in st:
            if e["state"] in (N, NO, C) or (e["state"] == Y and (e.get("lawn") or 0) > 0):
                a, b = max(e["s"] - ds / 2, 0.0), min(e["s"] + ds / 2, Lr)
                if soft and a <= soft[-1][1] + 1e-6:
                    soft[-1][1] = b
                else:
                    soft.append([a, b])
        soft = [[round(a, 2), round(b, 2)] for a, b in soft if b - a >= 1.0]
        if soft:
            run["soft"] = soft

        # geometry: one band per stretch of equal profile
        run_bands, run_lawns, run_corr = [], [], []
        for i0, i1 in runs_of(lambda e: e["state"] in (Y, L)):
            k = i0
            while k <= i1:
                e0 = st[k % m]
                prof = (e0["lawn"], e0["width"])
                j = k
                while j + 1 <= i1 and (st[(j + 1) % m]["lawn"], st[(j + 1) % m]["width"]) == prof:
                    j += 1
                a = st[k % m]["s"] + Lr * (k // m) - ds / 2 - 0.3
                b = st[j % m]["s"] + Lr * (j // m) + ds / 2 + 0.3
                sub = _sub(line, a, b, closed)
                if k > i0:
                    # the sidewalk moves in or out between the kerb and a tree lawn: paved across at the change
                    was = st[(k - 1) % m]
                    lo, hi = min(was["lawn"], prof[0]), max(was["lawn"] + was["width"], sum(prof))
                    if min(was["lawn"] + was["width"], sum(prof)) - max(was["lawn"], prof[0]) < SHIFT_LAP:
                        at = _sub(line, a - SHIFT_L / 2, a + SHIFT_L / 2, closed)
                        if at.length > 0.5:
                            across = at.buffer(-hi, single_sided=True, join_style="round")
                            run_bands.append(across.difference(at.buffer(-lo, single_sided=True, join_style="round")) if lo > 0 else across)
                if sub.length > 0.2:
                    lawn, width = prof
                    outer = sub.buffer(-(lawn + width), single_sided=True, join_style="round")
                    if lawn > 0:
                        inner = sub.buffer(-lawn, single_sided=True, join_style="round")
                        run_bands.append(outer.difference(inner))
                        run_lawns.append(inner)
                    else:
                        run_bands.append(outer)
                    # the OSM sidewalk this replaces may be drawn further back than the real one
                    seen = max([st[q % m]["off"] or 0.0 for q in range(k, j + 1)] + [0.0])
                    run_corr.append(sub.buffer(-max(lawn + width + ABSORB, seen + 1.5), single_sided=True, join_style="round"))
                    if e0.get("key") is not None and e0["state"] == Y and not e0.get("corner"):
                        out.model.append({"street": e0["key"][0], "side": e0["key"][1], "lawn": lawn, "width": width,
                                          "src": e0.get("src"), "path": [[round(x, 2), round(y, 2)] for x, y in sub.simplify(0.05).coords]})
                k = j + 1
        if not run_bands:
            continue
        band = unary_union(run_bands)
        if run_lawns:
            lawn_u = unary_union(run_lawns)
            band = band.union(lawn_u.intersection(minor)).union(lawn_u.intersection(cw_corr))   # aprons + landings
        band = band.difference(major_carriage).difference(zones)
        if not bld_union.is_empty:
            band = band.difference(bld_union)
        band = band.intersection(clip)
        if band.is_empty:
            continue
        depth = max((e.get("lawn") or 0) + (e.get("width") or 0) for e in st) + 1.0
        out.pieces += angled_pieces(band, line, depth)
        bands.append(band)
        corridors.append(unary_union(run_corr).difference(major_carriage).difference(zones))
    out.band = shapely.make_valid(unary_union(bands)) if bands else Polygon()
    out.corridor = unary_union(corridors) if corridors else Polygon()
    out.margin = out.corridor.buffer(MARGIN)
    shapely.prepare(out.band)
    shapely.prepare(out.corridor)
    shapely.prepare(out.margin)
    out.stats = {"sidewalk_m": round(n_st[Y] * STEP), "corner_m": round(n_st[C] * STEP), "landing_m": round(n_st[L] * STEP),
                 "segments": len(out.model), "area_m2": round(out.band.area)}
    return out


def _runs(st, closed, pred):
    """Maximal runs [i0, i1] of stations where pred holds (inclusive; on a ring i1 may pass the end: index % len)."""
    m = len(st)
    flags = [pred(e) for e in st]
    if all(flags):
        return [(0, m - 1)]
    start = next(i for i in range(m) if not flags[i]) if closed else 0
    res, k = [], 0
    while k < m:
        if flags[(start + k) % m]:
            j = k
            while j + 1 < m and flags[(start + j + 1) % m]:
                j += 1
            res.append((start + k, start + j))
            k = j + 1
        else:
            k += 1
    return res


def _extend(line, d):
    c = list(line.coords)
    (x0, y0), (x1, y1) = c[0], c[1]
    ux, uy = _unit(x0 - x1, y0 - y1)
    c[0] = (x0 + ux * d, y0 + uy * d)
    (x0, y0), (x1, y1) = c[-1], c[-2]
    ux, uy = _unit(x0 - x1, y0 - y1)
    c[-1] = (x0 + ux * d, y0 + uy * d)
    return LineString(c)
