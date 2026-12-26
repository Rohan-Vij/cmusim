"""Road paint from the road profiles (called by build_ground.build_streets): lane, centre, bike and parking lines, stop
bars and lane-use arrows -> streets.json `markings`.

  lines    every line of a road's cross-section runs the length of its OSM way and stops at the carriageway of a street
           that crosses or joins (not at a fixed circle round the node), at a crosswalk, and between a junction and the
           crosswalk on its arm. Where one way goes on in another with a different width, shift or lane plan, the lines that go on
           are bent to meet (TAPER m per metre sideways) instead of jumping; a line that goes on in a spec's hand-placed
           line is bent to that line's end.
  bars     one per approach that has to stop: where traffic arrives at a signalled junction, at a signalled crosswalk of its
           own, or at a stop sign; never on the side where traffic leaves. Across the arriving lanes (and their bike
           lane), from the centre line, clear of the crosswalk also where that is skewed. Not where a spec has painted one.
  arrows   from OSM turn:lanes, where the lanes arriving are as many as the tag says: at the stop bar and once more
           ARROW_GAP m back. The line beside a turn-only lane is solid for the last SOLID m.
"""
import json
import math
from collections import defaultdict

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

import bus_lanes

BAR_W, BAR_GAP = 0.45, 1.5      # stop bar width, and its centre's distance from the crosswalk's edge (m)
NEAR = 24.0                     # a crosswalk / signal / stop sign this close to a junction node belongs to it (m)
STUB = 30.0                     # how far along an arm a joining street's carriageway cuts the lines (m)
TAPER = 9.0                     # a line moves 1 m sideways in this many metres
CORNER = 4.0                    # a line rounds a corner of its way over this much on each side (m)
SOLID = 18.0                    # the solid line beside a turn lane (m)
ARROW_L, ARROW_AT, ARROW_GAP = 2.4, 3.5, 18.0
ARROW_KIND = {frozenset(k.split("+")): v for k, v in {
    "left": "left", "right": "right", "through": "straight", "left+through": "straight_left",
    "right+through": "straight_right", "left+right": "left_right"}.items()}


def _parts(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "LineString" and not p.is_empty]


def _unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def _frame(line, s):
    """(point, direction along, right normal) at arc length s"""
    p, q = line.interpolate(max(s - 0.4, 0)), line.interpolate(min(s + 0.4, line.length))
    t = _unit(q.x - p.x, q.y - p.y)
    return line.interpolate(s), t, (t[1], -t[0])


def _off(line, u):
    """line moved u m to the right"""
    return line if abs(u) < 1e-3 else line.offset_curve(-u, join_style="round")


def _smooth(g):
    """g with its corners rounded over up to CORNER m each way, as paint runs (an OSM way bends in single corners)"""
    c = [p[:2] for p in g.coords]
    out = [c[0]]
    for a, b, d in zip(c, c[1:], c[2:]):
        la, lb = math.dist(a, b), math.dist(b, d)
        if min(la, lb) < 0.3:
            out.append(b)
            continue
        u, v = ((b[0] - a[0]) / la, (b[1] - a[1]) / la), ((d[0] - b[0]) / lb, (d[1] - b[1]) / lb)
        if u[0] * v[0] + u[1] * v[1] > math.cos(math.radians(6)):
            out.append(b)
            continue
        r = min(CORNER, 0.45 * la, 0.45 * lb)
        p, q = (b[0] - u[0] * r, b[1] - u[1] * r), (b[0] + v[0] * r, b[1] + v[1] * r)
        for i in range(7):
            t = i / 6
            out.append(tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * b[k] + t * t * q[k] for k in (0, 1)))
    return LineString([*out, c[-1]])


def section(pf):
    """The painted cross-section of a road profile, offsets right of its centre line: (lines, lane edges left to right).
    A line is (offset, style, colour, width, dash, k): k = the number of travel lanes left of it, None for bike / parking."""
    from build_ground import BIKE_W, PARK_W
    W = pf["width"]
    u = -W / 2
    lines = []
    way = [0.0, 0.0]            # a bikeway along the left / right kerb, with its buffer: two-way, or one-way against the traffic
    if pf.get("bikeway"):
        side, bw, buf, against = pf["bikeway"]
        way[side] = bw + buf
        sg = -1 if side == 0 else 1
        if not against:
            lines.append((sg * (W / 2 - bw / 2), "dashed", "yellow", 0.1, [1.0, 2.0], None))
        lines += [(sg * (W / 2 - bw - x), "solid", "yellow" if against else "white", 0.15, None, None) for x in (0.0, buf)]
        u += way[0]
    if pf["park"][0]:
        u += PARK_W
        lines.append((u, "solid", "white", 0.1, None, None))
    if pf["bike"][0]:
        u += BIKE_W
        lines.append((u, "solid", "white", 0.15, None, None))
    right = W / 2 - way[1] - (PARK_W if pf["park"][1] else 0) - (BIKE_W if pf["bike"][1] else 0)
    n = max(pf["lf"] + pf["lb"], 1)
    lw = (right - u) / n
    edges = [u + k * lw for k in range(n + 1)]
    for k in range(1, n):
        if k == pf["lb"] and pf["lb"] > 0 and pf["lf"] > 0:
            if pf["centre"] != "none":
                lines.append((edges[k], "double" if pf["centre"] == "double" else "dashed", "yellow", 0.12, None, k))
        else:
            lines.append((edges[k], "dashed", "white", 0.12, [3.0, 9.0], k))
    if pf["bike"][1]:
        lines.append((right, "solid", "white", 0.15, None, None))
    if pf["park"][1]:
        lines.append((W / 2 - way[1] - PARK_W, "solid", "white", 0.1, None, None))
    return lines, edges


def spec_lines(landscape_dir):
    """The hand-placed street lines of the area specs: [(LineString, marking)]"""
    out = []
    for path in sorted(landscape_dir.glob("*.json")):
        try:
            spec = bus_lanes.expand(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:
            continue
        for m in spec.get("markings", []):
            if m.get("style") in (None, "solid", "dashed", "double") and len(m.get("path", [])) >= 2 and not m.get("closed"):
                g = LineString([p[:2] for p in m["path"]])
                if g.length > 1:
                    out.append((g, m))
    return out


class Paint:
    def __init__(self, osm, major, crosswalks, signals, stops, clip, specs):
        self.osm, self.major, self.cws, self.signals, self.stops, self.clip = osm, major, crosswalks, signals, stops, clip
        self.spec = [(g, m) for g, m in specs if float(m.get("width") or 0.12) <= 0.25 and g.length > 4]
        self.spec_bars = [g for g, m in specs if float(m.get("width") or 0.12) >= 0.4 and (m.get("colour") or "white") == "white"]
        self.stree = shapely.STRtree([g for g, _ in self.spec]) if self.spec else None
        for r in major:
            r["lines"], r["edges"] = section(r["prof"])
        self.graph()

    # ------------------------------------------------------------------ the road graph
    def graph(self):
        """arms[node] = [(road, station, sign)]: the road leaves the node with its stations rising (+1) or falling (-1)"""
        self.arms = defaultdict(list)
        for r in self.major:
            L, ns = r["line"].length, r["nodes"]
            # stations by vertex: the line has one vertex per node (a shift moves it, but keeps them)
            s, c = [0.0], list(r["line"].coords)
            for a, b in zip(c, c[1:]):
                s.append(s[-1] + math.dist(a, b))
            r["st"] = dict(zip(ns, s))
            for n, x in zip(ns, s):
                if x > 0.5:
                    self.arms[n].append((r, x, -1))
                if x < L - 0.5:
                    self.arms[n].append((r, x, 1))
        self.nodes = {n: a for n, a in self.arms.items() if len(a) >= 3 and self.osm.xy(n) is not None}

    def onward(self, r, s, sign, dist):
        """dist m on along the road from station s: (road, station, sign there), through plain joints; stops at a
        junction or a loose end"""
        while True:
            L = r["line"].length
            room = (L - s) if sign > 0 else s
            if dist <= room:
                return r, s + sign * dist, sign
            n = r["nodes"][-1 if sign > 0 else 0]
            nxt = [a for a in self.arms[n] if a[0] is not r]
            if n in self.nodes or len(nxt) != 1:
                return None
            dist -= room
            r, s, sign = nxt[0]

    def junction_within(self, r, s, sign, dist):
        return any(n in self.nodes and 0 <= (x - s) * sign < dist for n, x in r["st"].items()) or \
            (((r["line"].length - s) if sign > 0 else s) < dist and self.onward(r, s, sign, dist) is None)

    # ------------------------------------------------------------------ where the lines stop
    def cutters(self):
        cuts, self.side_cuts = defaultdict(list), defaultdict(list)
        for n, arms in self.nodes.items():
            for r, s, sg in arms:
                _, t, _ = _frame(r["line"], min(max(s + sg * 4, 0), r["line"].length))
                u = (t[0] * sg, t[1] * sg)
                for q, s2, sh in arms:
                    if q is r:
                        continue
                    p, t2, _ = _frame(q["line"], min(max(s2 + sh * 4, 0), q["line"].length))
                    v = (t2[0] * sh, t2[1] * sh)
                    dot = u[0] * v[0] + u[1] * v[1]
                    if dot < -0.86:
                        continue    # its own continuation
                    a, b = sorted((s2, min(max(s2 + sh * STUB, 0), q["line"].length)))
                    g = substring(q["line"], a, b)
                    if g.length < 0.5:
                        continue
                    wide = q["prof"]["width"] / 2 + 0.6
                    self.side_cuts[id(r)].append(g.buffer(wide, cap_style="flat"))   # bike and parking lines run on past the far side of a T
                    if dot < 0.86:  # carried back over the street it joins
                        c = list(g.coords) if sh > 0 else list(g.coords)[::-1]
                        back = r["prof"]["width"] / 2 + 1
                        g = LineString([(c[0][0] - v[0] * back, c[0][1] - v[1] * back), *c])
                    cuts[id(r)].append(g.buffer(wide, cap_style="flat"))
        for c in self.cws:
            poly = c["poly"].buffer(BAR_GAP - BAR_W / 2)
            for r in self.major:
                if not r["poly"].intersects(c["poly"]):
                    continue
                cuts[id(r)].append(poly)
                self.side_cuts[id(r)].append(poly)
                x = r["line"].intersection(c["line"].buffer(0.5))
                if x.is_empty:
                    continue
                s = r["line"].project(x.centroid)
                for n in r["st"]:   # nothing between the junction and its crosswalk
                    if n in self.nodes and 0.5 < abs(r["st"][n] - s) < NEAR:
                        a, b = sorted((r["st"][n], s))
                        band = substring(r["line"], a, b).buffer(r["prof"]["width"] / 2 + 0.5, cap_style="flat")
                        cuts[id(r)].append(band)
                        self.side_cuts[id(r)].append(band)
        for r, poly in self.bar_cuts:
            cuts[id(r)].append(poly)
            self.side_cuts[id(r)].append(poly)
        return cuts

    # ------------------------------------------------------------------ lines
    def bend(self):
        """r["geo"] = the road's lines as [LineString, entry], their ends moved to meet the lines they go on in"""
        for r in self.major:
            r["geo"] = []
            if r["prof"]["marked"]:
                for e in r["lines"]:
                    for g in _parts(_off(r["line"], e[0])):
                        if g.length > 1:
                            r["geo"].append([_smooth(g), e])
        ends = []
        for r in self.major:
            for k, (g, e) in enumerate(r["geo"]):
                for end in (0, -1):
                    n = r["nodes"][end]
                    if n not in self.nodes and len(self.arms[n]) == 2:
                        ends.append((r, k, end, n))
        by = defaultdict(list)
        for x in ends:
            by[x[3]].append(x)
        moves = []
        def info(r, k, end):
            g = r["geo"][k][0]
            c = g.coords
            a, b = (c[0], c[1]) if end == 0 else (c[-1], c[-2])
            return Point(a), _unit(a[0] - b[0], a[1] - b[1])
        for n, xs in by.items():
            pairs = []
            for i, a in enumerate(xs):
                for b in xs[i + 1:]:
                    if a[0] is b[0]:
                        continue
                    ea, eb = a[0]["geo"][a[1]][1], b[0]["geo"][b[1]][1]
                    if ea[2] != eb[2] or (ea[5] is None) != (eb[5] is None):
                        continue
                    (p, t), (q, _) = info(*a[:3]), info(*b[:3])
                    side = abs((q.x - p.x) * -t[1] + (q.y - p.y) * t[0])
                    if side < (1.8 if ea[5] is not None and ea[2] == "white" else 2.8):
                        pairs.append((side, a, b, p, q))
            used = set()
            for side, a, b, p, q in sorted(pairs, key=lambda v: v[0]):
                ka, kb = (id(a[0]), a[1]), (id(b[0]), b[1])
                if ka in used or kb in used:
                    continue
                used |= {ka, kb}
                m = ((p.x + q.x) / 2, (p.y + q.y) / 2)
                moves += [(a, m), (b, m)]
            for x in xs:            # a spec's line goes on from here
                if (id(x[0]), x[1]) in used or self.stree is None:
                    continue
                p, t = info(*x[:3])
                e = x[0]["geo"][x[1]][1]
                best = None
                for j in self.stree.query(p.buffer(13)):
                    g, m = self.spec[j]
                    if m.get("colour", "white") != e[2]:
                        continue
                    for z in (g.coords[0], g.coords[-1]):
                        f = (z[0] - p.x) * t[0] + (z[1] - p.y) * t[1]
                        side = abs((z[0] - p.x) * -t[1] + (z[1] - p.y) * t[0])
                        if -2 < f < 12 and side < 1.8 and (best is None or side < best[0]):
                            best = (side, z)
                if best:
                    moves.append((x, tuple(best[1][:2])))
        for (r, k, end, _), m in moves:
            r["geo"][k][0] = self.warp(r["geo"][k][0], end, m)

    @staticmethod
    def warp(g, end, to):
        c = [p[:2] for p in g.coords]
        if end == -1:
            c = c[::-1]
        dx, dy = to[0] - c[0][0], to[1] - c[0][1]
        d = math.hypot(dx, dy)
        if d < 0.02:
            return g
        line = LineString(c)
        D = min(max(TAPER * d, 4.0), line.length * 0.6)
        st = sorted({0.0, D, line.length, *(D * i / 6 for i in range(1, 6)), *(line.project(Point(p)) for p in c)})
        out = []
        for s in st:
            p = line.interpolate(s)
            x = min(s / D, 1.0)
            w = 1 - x * x * (3 - 2 * x)
            out.append((p.x + dx * w, p.y + dy * w))
        return LineString(out if end == 0 else out[::-1])

    def lines(self):
        self.bend()
        cuts = self.cutters()
        out = []
        for r in self.major:
            # where a spec has painted the same line by hand, it is not painted twice
            near = [self.spec[j] for j in self.stree.query(r["poly"])] if self.stree is not None else []
            own = {c: unary_union([g.buffer(0.55, cap_style="flat") for g, m in near if m.get("colour", "white") == c]) for c in ("white", "yellow")}
            cut, side_cut = (unary_union(c[id(r)]) if c[id(r)] else Polygon() for c in (cuts, self.side_cuts))
            solid = [z for q, z in self.solid if q is r]
            for g, (u, style, colour, width, dash, k) in r["geo"]:
                for piece in _parts(g.difference(cut if k is not None else side_cut).difference(own[colour]).intersection(self.clip)):
                    if piece.length < (3.0 if style == "dashed" else 2.0):
                        continue
                    bits = [(piece, style, dash)]
                    if style == "dashed" and colour == "white":
                        for poly, ks in solid:
                            if k in ks:
                                bits = [b for q, st, da in bits for b in
                                        [(x, "solid", None) for x in _parts(q.intersection(poly))] + [(x, st, da) for x in _parts(q.difference(poly))]]
                    for q, st, da in bits:
                        if q.length < 1.0:
                            continue
                        m = {"path": [[round(x, 2), round(y, 2)] for x, y in q.simplify(0.03).coords], "style": st, "colour": colour, "width": width}
                        if da:
                            m["dash"] = da
                        out.append(m)
        return out

    # ------------------------------------------------------------------ approaches
    def arriving(self, r, s, d):
        """The lanes at station s of traffic running with the stations (d = +1) or against (-1):
        ([(left, right)] offsets right of the centre line, left to right for the driver; centre edge; outer edge)"""
        pf = r["prof"]
        lb, lf = pf["lb"], pf["lf"]
        if (lf if d > 0 else lb) == 0:
            return None
        p, t, n = _frame(r["line"], s)
        half = pf["width"] / 2 + 0.5
        hits = []
        if not pf["marked"] and self.stree is not None:
            bar = LineString([(p.x - n[0] * half, p.y - n[1] * half), (p.x + n[0] * half, p.y + n[1] * half)])
            for j in self.stree.query(bar, predicate="intersects"):
                g, m = self.spec[j]
                x = g.intersection(bar)
                for q in [x] if x.geom_type == "Point" else [y for y in getattr(x, "geoms", []) if y.geom_type == "Point"]:
                    tt = _frame(g, g.project(q))[1]
                    if abs(tt[0] * t[0] + tt[1] * t[1]) > 0.94:
                        hits.append(((q.x - p.x) * n[0] + (q.y - p.y) * n[1], m.get("colour", "white")))
        kerb = pf["width"] / 2 - 0.35
        if any(c == "yellow" for _, c in hits):
            ys = [u for u, c in hits if c == "yellow"]
            inner = max(ys) if d > 0 else min(ys)
            whites = sorted((u for u, c in hits if c == "white" and (u - inner) * d > 1.0), key=lambda u: u * d)
            cells, a = [], inner
            for w in [*whites, kerb * d]:
                if (w - a) * d >= 2.4:
                    cells.append((a, w))
                a = w
            return cells, inner, kerb * d
        e = r["edges"]
        mine = [(e[k], e[k + 1]) for k in range(lb, lb + lf)] if d > 0 else [(e[k + 1], e[k]) for k in range(lb - 1, -1, -1)]
        side = 1 if d > 0 else 0
        outer = (pf["width"] / 2 - (2.4 if pf["park"][side] else 0.3)) * d
        if not pf["marked"] and not pf["park"][side]:
            mine = [(mine[0][0], outer)] if len(mine) == 1 else mine
        return mine, (-outer if pf["oneway"] and not pf["bike"][0] and not pf["park"][0] and not pf.get("bikeway") else mine[0][0]), outer

    def bars_and_arrows(self):
        out, self.bar_cuts, self.solid = [], [], []
        cw_polys = [c["poly"] for c in self.cws]
        tree = shapely.STRtree(cw_polys) if cw_polys else None
        done = []
        def bar(r, s, d, tag):
            """a stop bar at station s or as much further back as it takes to be clear of every crosswalk"""
            for k in range(14):
                at = self.onward(r, s, -d, 0.5 * k)
                if at is None:
                    return None
                q, x, back = at
                dd = -back
                a = self.arriving(q, x, dd)
                if a is None:
                    return None
                cells, c, o = a
                p, t, n = _frame(q["line"], x)
                c += 0.2 * dd if not q["prof"]["oneway"] else 0
                P = lambda u: (p.x + n[0] * u, p.y + n[1] * u)
                g = LineString([P(c), P(o)])
                if g.length < 1.5:
                    return None
                if tree is None or not any(cw_polys[j].distance(g) < BAR_GAP - BAR_W / 2 - 0.3 for j in tree.query(g.buffer(2))):
                    break
            else:
                return None
            if any(b.distance(g) < 7 for b in self.spec_bars) or any(b.distance(g) < 1.2 for b in done):
                return None
            done.append(g)
            if self.clip.contains(g.centroid):
                out.append({"path": [[round(x_, 2), round(y_, 2)] for x_, y_ in g.coords], "style": "solid", "colour": "white", "width": BAR_W})
            self.bar_cuts.append((q, Polygon([P(c), P(o), *[(x_ + t[0] * dd * (2.5 + 0.5 * k), y_ + t[1] * dd * (2.5 + 0.5 * k)) for x_, y_ in (P(o), P(c))]])))
            return q, x, dd, cells

        def turns(r, d, at):
            """arrows for the lanes arriving at `at` (road, station, direction, lanes), from the tags of road r"""
            q, x, dd, cells = at
            tags = q["tags"]
            v = tags.get("turn:lanes:forward" if dd > 0 else "turn:lanes:backward") or (tags.get("turn:lanes") if dd > 0 and q["prof"]["oneway"] else None)
            if not v:
                return
            lanes = [frozenset(m.replace("slight_", "") for m in w.split(";") if m not in ("", "none")) for w in v.split("|")]
            if len(lanes) != len(cells) or not any(w & {"left", "right"} for w in lanes):
                return
            if not (q["prof"]["marked"] or self.spec_painted(q)):
                return
            for back in (ARROW_AT, ARROW_AT + ARROW_GAP):
                far = self.onward(q, x, -dd, back + ARROW_L + 3)
                if far is None or far[0] is not q:
                    break
                here = self.arriving(q, x - dd * (back + ARROW_L), dd)
                if here is None or len(here[0]) != len(lanes):
                    break
                for w, (a, b) in zip(lanes, here[0]):
                    kind = ARROW_KIND.get(w)
                    if not kind:
                        continue
                    u = (a + b) / 2 if abs(b - a) < 4.6 else a + 1.8 * dd
                    pts = []
                    for s in (x - dd * (back + ARROW_L), x - dd * back):
                        p, _, n = _frame(q["line"], s)
                        pts.append([round(p.x + n[0] * u, 2), round(p.y + n[1] * u, 2)])
                    if self.clip.contains(Point(pts[0])):
                        out.append({"path": pts, "style": "arrow", "colour": "white", "width": 0.15, "arrow": kind})
            ks = set()
            for i, (a, b) in enumerate(zip(lanes, lanes[1:])):
                if a != b and (len(a) == 1 and a & {"left", "right"} or len(b) == 1 and b & {"left", "right"}):
                    pf = q["prof"]
                    ks.add(pf["lb"] + i + 1 if dd > 0 else pf["lb"] - i - 1)
            if ks:
                a, b = sorted((x, min(max(x - dd * SOLID, 0), q["line"].length)))
                self.solid.append((q, (substring(q["line"], a, b).buffer(q["prof"]["width"] / 2 + 1, cap_style="flat"), ks)))

        def on_road(c, r):
            x = r["line"].intersection(c["line"])
            return None if x.is_empty else r["line"].project(x.centroid)

        claimed = set()
        for n, arms in self.nodes.items():
            pn = Point(self.osm.xy(n))
            lit = any(pn.distance(q) < NEAR for q in self.signals)
            for r, s, sg in arms:
                d = -sg         # traffic arriving runs against the arm's direction
                # the crosswalk on this arm: walk out along it
                best, sign = None, None
                q, x, w, gone = r, s, sg, 0.0
                while q is not None and gone < NEAR:
                    for k, c in enumerate(self.cws):
                        if not q["poly"].intersects(c["line"]):
                            continue
                        sc = on_road(c, q)
                        if sc is None:
                            continue
                        f = (sc - x) * w
                        if 1.0 < f and gone + f < NEAR and (best is None or gone + f < best[0]):
                            best = (gone + f, q, sc, w, c, k)
                    for m in self.stops:
                        if m in q["st"] and 0.5 < (q["st"][m] - x) * w and gone + (q["st"][m] - x) * w < NEAR:
                            face = self.osm.nodes[m]["tags"].get("direction")
                            if face not in ("forward", "backward") or (face == "forward") == (w < 0):
                                sign = (q, q["st"][m], w)
                    room = (q["line"].length - x) if w > 0 else x
                    e = q["nodes"][-1 if w > 0 else 0]
                    nx = [a for a in self.arms[e] if a[0] is not q]
                    if e in self.nodes or len(nx) != 1:
                        break
                    gone += room
                    q, x, w = nx[0]
                if best:
                    claimed.add(best[5])
                if not (lit or sign or (best and best[4]["signal"])) or (d > 0 and r["prof"]["lf"] == 0) or (d < 0 and r["prof"]["lb"] == 0):
                    continue
                if best:
                    _, q, sc, w, c, _ = best
                    at = self.onward(q, sc, w, c["width"] / 2 + BAR_GAP)
                elif sign:
                    at = sign
                else:           # no crosswalk: at the edge of the widest street that crosses
                    others = [a[0]["prof"]["width"] / 2 for a in arms if a[0] is not r and a[0]["name"] != r["name"]]
                    at = self.onward(r, s, sg, max(others, default=5.0) + 2.0)
                if at is None:
                    continue
                q, x, w = at
                got = bar(q, x, -w, "node")
                if got:
                    turns(r, d, got)
        # signalled crosswalks on their own, away from the junctions
        for k, c in enumerate(self.cws):
            mid = c["line"].interpolate(0.5, normalized=True)
            if k in claimed or not (c["signal"] or any(mid.distance(q) < 12 for q in self.signals)):
                continue
            for r in self.major:
                s = on_road(c, r) if r["poly"].intersects(c["line"]) else None
                if s is None:
                    continue
                for d in (1, -1):
                    if (r["prof"]["lf"] if d > 0 else r["prof"]["lb"]) and not self.junction_within(r, s, -d, 16):
                        at = self.onward(r, s, -d, c["width"] / 2 + BAR_GAP)
                        if at:
                            bar(at[0], at[1], -at[2], "cw")
                break
        return out

    def spec_painted(self, r):
        return self.stree is not None and any(self.spec[j][1].get("colour") == "yellow" for j in self.stree.query(r["line"].buffer(3), predicate="intersects"))


def build(osm, major, crosswalks, signals, clip, landscape_dir):
    stops = {n["id"] for n in osm.nodes.values() if n.get("tags", {}).get("highway") == "stop" and osm.xy(n["id"]) is not None}
    p = Paint(osm, major, crosswalks, signals, stops, clip, spec_lines(landscape_dir))
    marks = p.bars_and_arrows()
    lines = p.lines()
    for r in major:         # the manholes' lanes (build_ground.py)
        r["lane_u0"], r["lane_w"] = r["edges"][0], r["edges"][1] - r["edges"][0]
        for k in ("lines", "edges", "geo", "st"):
            r.pop(k, None)
    return keep_streets(lines + marks, major, landscape_dir.parent / "kept_paint.json")


def keep_streets(marks, major, path):
    """data/kept_paint.json: streets whose paint is given there, in place of what is generated on them."""
    if not path.exists():
        return marks
    out = []
    kept = json.loads(path.read_text(encoding="utf-8"))["streets"]
    tree = shapely.STRtree([r["poly"] for r in major])
    for m in marks:
        g = LineString(m["path"]).interpolate(0.5, normalized=True)
        on = min((major[j] for j in tree.query(g, predicate="intersects")), key=lambda r: r["line"].distance(g), default=None)
        if on is None or on["name"] not in kept:
            out.append(m)
    return out + [m for ms in kept.values() for m in ms]
