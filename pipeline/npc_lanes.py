"""NPC driving lanes, junction turns, conflicts and signal phases (called by build_npc_nav.py; docs/NPC.md).

Roads come from build_ground.build_streets (the carriageways the sim paints, with every area's width / lane / shift
correction) plus the road decks of bridges.json. Between two junctions a road is one segment with `lb` lanes against and
`lf` lanes along its direction. A lane starts at its nominal place in the road's cross-section and is then centred, metre
by metre, between the painted lines and kerbs really beside it, kept off kerbside parked cars, and smoothed. Turns are
Bezier curves between the trimmed lane ends, so they meet the lanes with the same heading.
"""
import json
import math
from collections import defaultdict

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import build_ground as bg
import road_paint
from config import OUT

SPEED = {"trunk": 11.2, "primary": 11.2, "secondary": 11.2, "tertiary": 9.8, "residential": 8.0, "unclassified": 8.9, "service": 4.0}
RANK = {"trunk": 6, "primary": 5, "secondary": 4, "tertiary": 3, "residential": 2, "unclassified": 2, "service": 0}
CLIP = (-916.0, -816.0, 756.0, 316.0)   # just inside the terrain, so a car appears on the last metre of ground
# (against, along) the way: lanes as the area specs paint them, where that differs from OSM (their turn lanes, medians and
# bike lanes were painted from imagery with the automatic markings off)
LANES = {335532208: (2, 1), -3355322071: (1, 1), 11729090: (1, 1), 1345264772: (1, 1), 28727103: (2, 1), 1548200013: (2, 1),
         320455187: (1, 1), 1458757671: (1, 1)}
# ways whose lane by the right-hand kerb is a painted bus lane (the red lanes of the University Line, August 2026: Forbes
# outbound, data/landscape/posvar_wpu.json, and Fifth inbound, Bellefield to Craft)
BUS_KERB = {714429624, 293149231, 625479007, 1548313198, 11737884}
# not for cars: the walled walk up to the Cathedral, the stub of Henry Street into a building passage
CLOSED_WAYS = {30678697, 11720583}
STEP = 1.0            # lane station spacing (m)
MIN_SEG = 9.0         # junctions whose link leaves less lane than this are one junction
CAR_HALF = 1.0        # half a car's width plus a little
TURN_R = 6.5          # turns get room for about this radius (m)
JOIN = 10.0           # half-length of a lane-count change (m)


def unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def resample(pts, step):
    P = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    n = max(int(round(s[-1] / step)), 2)
    t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1), t


def gauss(a, sigma, ends=True):
    """Gaussian smoothing along axis 0; odd reflection about the ends keeps them (and their direction) in place."""
    a = np.asarray(a, float)
    r = min(int(3 * sigma) + 1, len(a) - 1)
    if r < 1:
        return a
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    if ends:
        pre, post = 2 * a[0] - a[r:0:-1], 2 * a[-1] - a[-2:-r - 2:-1]
    else:
        pre, post = a[r:0:-1], a[-2:-r - 2:-1]
    b = np.concatenate([pre, a, post])
    if a.ndim == 1:
        return np.convolve(b, k, "valid")
    return np.stack([np.convolve(b[:, i], k, "valid") for i in range(a.shape[1])], 1)


def normals(P):
    """right-hand normals"""
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return np.stack([d[:, 1], -d[:, 0]], 1)


def simplify(P, tol=0.02):
    return [[round(x, 2), round(y, 2)] for x, y in LineString(P).simplify(tol).coords]


def min_radius(P):
    P, _ = resample(P, 0.8)
    if len(P) < 3:
        return 1e9
    h = np.unwrap(np.arctan2(*np.diff(P, axis=0).T[::-1]))
    ds = np.hypot(*np.diff(P, axis=0).T)
    k = np.abs(np.diff(h)) / np.maximum((ds[1:] + ds[:-1]) / 2, 1e-6)
    k = np.convolve(k, np.ones(3) / 3, "same")   # a polyline's kinks are spread over its steps
    return float(1 / max(k.max(), 1e-9))


# ---------------------------------------------------------------------------------------------- roads
def load_roads(osm, bridges, extra_service=()):
    """Road pieces {id, name, hw, line, nodes, lf, lb, bus, prof, tags}; line and nodes run the same way."""
    clip = box(*CLIP)
    ov, su, ta = bg.load_street_specs()
    _, carriage, _, major_carriage, ctx = bg.build_streets(osm, box(CLIP[0] - 4, CLIP[1] - 4, CLIP[2] + 4, CLIP[3] + 4), ov, su, ta)
    roads = []
    def add(wid, name, hw, line, nodes, prof, tags, bridge=None):
        if tags.get("oneway") == "-1":
            nodes = nodes[::-1]
        r = {"id": wid, "name": name, "hw": hw, "line": line, "nodes": list(nodes), "lf": prof["lf"], "lb": prof["lb"], "prof": prof,
             "tags": tags, "bridge": bridge, "bus_b": 0, "bus_f": int(wid in BUS_KERB)}
        if wid in LANES:
            r["lb"], r["lf"] = LANES[wid]
        # a one-way street with a contraflow bus lane (Fifth Avenue had one until January 2026)
        if tags.get("oneway") in ("yes", "1") and tags.get("oneway:bus") == "no" and prof["lb"] > 0:
            r["bus_b"] = prof["lb"]
        roads.append(r)
    for r in ctx["roads"]:
        if (r["hw"] in bg.MAJOR and r["id"] not in CLOSED_WAYS) or r["id"] in extra_service:
            add(r["id"], r["name"], r["hw"], r["line"], r["nodes"], r["prof"], r["tags"])
    for b in bridges:
        if b["kind"] != "road":
            continue
        w = osm.ways[int(b["id"].split("/")[1])]
        t = w["tags"]
        prof = bg.road_profile(t, t["highway"])
        line = LineString([p[:2] for p in b["path"]])
        # the deck's stations run between the abutments: carry it on to the OSM end nodes, where the roads meet it
        c = [tuple(p) for p in line.coords]
        a, z = osm.xy(w["nodes"][0]), osm.xy(w["nodes"][-1])
        if a is None or z is None:
            continue
        if math.dist(c[0], a) > math.dist(c[-1], a):
            c = c[::-1]
        c = [p for p in c if 1.0 < LineString([a, z]).project(Point(p)) < LineString([a, z]).length - 1.0] or c
        half = b["width"] / 2
        prof["width"] = 2 * half
        add(w["id"], t.get("name", ""), t["highway"], LineString([a, *c, z]), w["nodes"], prof, t, b)
    return [r for r in roads if r["line"].intersects(clip)], carriage, major_carriage, ctx


def paint_lines(streets, landscape, bridges):
    """Every line that can bound a lane: (LineString, kind) with kind 'yellow', 'white', ... or 'kerb'."""
    out = []
    for m in streets["markings"] + [m for m in landscape["markings"] if m["area"] != "parking_lots"]:
        if m["width"] > 0.35 or len(m["path"]) < 2:
            continue   # stop bars, filled bike lanes
        l = LineString(m["path"])
        if l.length >= 5:
            out.append((l, m.get("colour", "white")))
    for b in bridges:
        P = np.array([p[:2] for p in b["path"]], float)
        N = normals(P)
        for pa in b.get("paint", []):
            off = np.linspace(pa["off"][0], pa["off"][1], len(P))     # + = left
            out.append((LineString(P - N * off[:, None]), pa["colour"]))
        for sg in (-1, 1):
            out.append((LineString(P + N * (sg * b["width"] / 2)), "kerb"))
    for c in streets["curbs"]:
        if len(c["path"]) > 1:
            out.append((LineString(c["path"]), "kerb"))
    for l in landscape["lines"]:
        if l["type"] == "curb":
            out.append((LineString(l["path"]), "kerb"))
    return out


# ---------------------------------------------------------------------------------------------- the network
class Seg:
    __slots__ = ("a", "b", "P", "lf", "lb", "bus_b", "bus_f", "bits", "hw", "name", "width", "lanes_f", "lanes_b", "trim_a", "trim_b", "tags_a",
                 "tags_b", "bridge", "prof")


def cut_line(line, box_):
    g = line.intersection(box_)
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "LineString" and p.length > 2]


class Net:
    def __init__(self, osm, streets, landscape, bridges, parked, service=()):
        self.osm = osm
        self.crosswalks = [{"a": c["a"], "b": c["b"], "width": c["width"]} for c in streets["crosswalks"] + landscape["crosswalks"]]
        self.roads, self.carriage, self.major, self.ctx = load_roads(osm, bridges, service)
        self.paint = paint_lines(streets, landscape, bridges)
        self.ptree = shapely.STRtree([p[0] for p in self.paint])
        self.kerbs = shapely.STRtree([LineString(c["path"]) for c in streets["curbs"] if len(c["path"]) > 1]
                                     + [LineString(l["path"]) for l in landscape["lines"] if l["type"] == "curb"])
        self.parked = parked
        self.landscape = landscape
        self.build_segments()

    # nodes: OSM ids; ends on the map edge get ("edge", k)
    def build_segments(self):
        clip = box(*CLIP)
        deg = defaultdict(int)
        for r in self.roads:
            for k, n in enumerate(r["nodes"]):
                deg[n] += 1 if k in (0, len(r["nodes"]) - 1) else 2
        self.deg = deg
        breaks = {n for n, d in deg.items() if d >= 3 or d == 1}
        # crossings that stop the traffic: signalled or marked crosswalks away from the junctions get a joint of their own
        pieces = []
        for r in self.roads:
            pts, nodes = list(r["line"].coords), r["nodes"]
            if len(pts) != len(nodes):   # a deck: only its ends are nodes
                nodes = [nodes[0]] + [None] * (len(pts) - 2) + [nodes[-1]]
            start = 0
            for i in range(1, len(pts)):
                if i == len(pts) - 1 or nodes[i] in breaks:
                    pieces.append({"nodes": (nodes[start], nodes[i]), "pts": pts[start:i + 1], "r": r})
                    start = i
        # chain through the plain joints (degree 2, same lanes)
        at = defaultdict(list)
        for k, p in enumerate(pieces):
            at[p["nodes"][0]].append((k, 0))
            at[p["nodes"][1]].append((k, 1))
        used, segs = set(), []
        def key(p, rev):
            r = p["r"]
            return (r["lb"], r["lf"], r["bus_b"], r["bus_f"]) if not rev else (r["lf"], r["lb"], r["bus_f"], r["bus_b"])
        def nxt(k, end):
            """the piece that continues piece k at its `end`: (k2, its end there)"""
            n = pieces[k]["nodes"][end]
            if n in breaks:
                return None
            o = [x for x in at[n] if x != (k, end)]
            return o[0] if len(o) == 1 else None
        for k0 in range(len(pieces)):
            if k0 in used:
                continue
            chain = [(k0, False)]
            used.add(k0)
            for fwd in (True, False):
                while True:
                    k, rev = chain[-1] if fwd else chain[0]
                    end = (0 if rev else 1) if fwd else (1 if rev else 0)
                    o = nxt(k, end)
                    if not o or o[0] in used:
                        break
                    k2, e2 = o
                    rev2 = (e2 == 1) if fwd else (e2 == 0)
                    if key(pieces[k2], rev2) != key(pieces[k], rev):
                        break
                    used.add(k2)
                    chain.insert(len(chain) if fwd else 0, (k2, rev2))
            pts, spans = [], []
            for k, rev in chain:
                q = pieces[k]["pts"][::-1] if rev else pieces[k]["pts"]
                if pts and math.dist(pts[-1], q[0]) < 4:   # shifted neighbours: meet halfway
                    m = ((pts[-1][0] + q[0][0]) / 2, (pts[-1][1] + q[0][1]) / 2)
                    pts[-1] = m
                    q = [m, *q[1:]]
                    pts += q[1:]
                else:
                    pts += q
                spans.append((LineString(q).length, pieces[k]["r"], rev))
            (kf, rf), (kl, rl) = chain[0], chain[-1]
            segs.append({"a": pieces[kf]["nodes"][1 if rf else 0], "b": pieces[kl]["nodes"][0 if rl else 1], "pts": pts, "spans": spans,
                         "key": key(pieces[kf], rf)})
        # clip to the map
        self.segs = []
        edge = 0
        for s in segs:
            line = LineString(s["pts"])
            for g in cut_line(line, clip):
                c = list(g.coords)
                a = s["a"] if math.dist(c[0], s["pts"][0]) < 0.05 else ("edge", edge := edge + 1)
                b = s["b"] if math.dist(c[-1], s["pts"][-1]) < 0.05 else ("edge", edge := edge + 1)
                s0 = line.project(Point(c[0]))
                self.segs.append(self.make_seg(a, b, c, s, s0))
        self.split_crosswalks()
        self.cluster()

    def make_seg(self, a, b, pts, s, s0):
        P, t = resample(pts, STEP)
        P = gauss(P, 2.5) if len(P) > 6 else P
        q = Seg()
        q.a, q.b, q.P = a, b, P
        q.lb, q.lf, q.bus_b, q.bus_f = s["key"]
        # the road way under each station (width, class)
        ends, acc = [], 0
        for L, r, rev in s["spans"]:
            acc += L
            ends.append(acc)
        def way(x):
            return s["spans"][min(int(np.searchsorted(ends, x)), len(ends) - 1)]
        q.bits = [way(s0 + x) for x in t]
        q.hw = max((r["hw"] for _, r, _ in s["spans"]), key=lambda h: RANK[h])
        q.name = next((r["name"] for _, r, _ in s["spans"] if r["name"]), "")
        q.trim_a = q.trim_b = 0.0
        return q

    def split_crosswalks(self):
        """A marked crosswalk away from the junctions becomes a joint of its own (a junction with straight turns only)."""
        out = []
        for q in self.segs:
            line = LineString(q.P)
            cuts = []
            for c in self.crosswalks:
                cl = LineString([c["a"], c["b"]])
                g = line.intersection(cl)
                if g.is_empty or g.geom_type != "Point":
                    continue
                s = line.project(g)
                lo = 24 if not isinstance(q.a, tuple) and self.deg.get(q.a, 0) >= 3 else 14
                hi = 24 if not isinstance(q.b, tuple) and self.deg.get(q.b, 0) >= 3 else 14
                if s > lo and line.length - s > hi:
                    cuts.append(s)
            cuts.sort()
            keep = []
            for s in cuts:
                if not keep or s - keep[-1][-1] > 20:
                    keep.append([s])
                else:
                    keep[-1].append(s)
            cuts = [float(np.mean(k)) for k in keep]
            if not cuts:
                out.append(q)
                continue
            idx = [0] + [int(round(s / line.length * (len(q.P) - 1))) for s in cuts] + [len(q.P) - 1]
            names = [q.a] + [("cw", round(q.P[i][0], 1), round(q.P[i][1], 1)) for i in idx[1:-1]] + [q.b]
            for k in range(len(idx) - 1):
                n = Seg()
                for f in ("lf", "lb", "bus_b", "bus_f", "hw", "name"):
                    setattr(n, f, getattr(q, f))
                n.a, n.b, n.P, n.bits = names[k], names[k + 1], q.P[idx[k]:idx[k + 1] + 1], q.bits[idx[k]:idx[k + 1] + 1]
                n.trim_a = n.trim_b = 0.0
                out.append(n)
        self.segs = out

    def node_segs(self):
        at = defaultdict(list)
        for k, q in enumerate(self.segs):
            at[q.a].append((k, 0))
            at[q.b].append((k, 1))
        return at

    def road_poly(self, q):
        w = max(r["prof"]["width"] for _, r, _ in q.bits)
        return LineString(q.P).buffer(w / 2, cap_style="flat")

    def width_at(self, q, end):
        return q.bits[0 if end == 0 else -1][1]["prof"]["width"]

    def arm_trim(self, k, end, at):
        """How far from the junction lane geometry of this arm starts: clear of the other arms, the kerb corner and any
        crosswalk (with its stop bar). Returns (incoming trim, outgoing trim)."""
        q = self.segs[k]
        n = q.a if end == 0 else q.b
        arms = [x for x in at[n] if x != (k, end)]
        P = q.P if end == 0 else q.P[::-1]
        L = LineString(P).length
        if isinstance(n, tuple) and n[0] == "edge" or not arms:
            return 0.0, 0.0
        base = 0.0
        if len(arms) == 1:
            base = 1.0 if isinstance(n, tuple) else JOIN
        else:
            hw = self.width_at(q, end) / 2
            u0 = P[min(6, len(P) - 1)] - P[0]
            others = []
            turn = 0.0
            for k2, e2 in arms:
                Q = self.segs[k2].P if e2 == 0 else self.segs[k2].P[::-1]
                u1 = Q[min(6, len(Q) - 1)] - Q[0]
                ang = abs(math.atan2(u0[0] * u1[1] - u0[1] * u1[0], u0 @ u1))
                if ang < math.radians(165):   # room to turn between this arm and that one at TURN_R
                    leg = min(math.radians(180) - ang, math.radians(125))
                    turn = max(turn, TURN_R * math.tan(leg / 2) + (0.9 if ang > math.radians(60) else 2.0))
                if ang > math.radians(150):
                    continue   # straight on: does not cut this arm
                others.append(LineString(Q[:40]).buffer(self.width_at(self.segs[k2], e2) / 2, cap_style="flat"))
            u = unary_union(others) if others else Polygon()
            N = normals(P)
            for i in range(min(len(P), 45)):
                bar = LineString([P[i] - N[i] * hw * 0.92, P[i] + N[i] * hw * 0.92])
                if u.intersects(bar):
                    base = i * STEP + 1.5
            base = max(base, 3.0, min(turn + 1.0, 17.0))
        tin = tout = base
        line = LineString(P)
        for c in self.crosswalks:
            g = line.intersection(LineString([c["a"], c["b"]]))
            if g.is_empty or g.geom_type != "Point":
                continue
            s = line.project(g)
            if s < base + 11 and s < L * 0.7:
                # a skewed crosswalk needs its whole width clear
                d = unit(c["b"][0] - c["a"][0], c["b"][1] - c["a"][1])
                i = min(int(s / STEP), len(P) - 2)
                r = unit(*(P[i + 1] - P[i]))
                sin = max(abs(d[0] * r[1] - d[1] * r[0]), 0.5)
                skew = abs(d[0] * r[0] + d[1] * r[1]) / sin * self.width_at(q, end) / 2
                half = c["width"] / 2 / sin
                tin, tout = max(tin, s + half + 1.75), max(tout, s + half + 0.4 + skew * 0.6)
        return min(tin, L * 0.6), min(tout, L * 0.6)

    def cluster(self):
        """Junctions too close together for a lane between them become one."""
        parent = {}
        def find(x):
            while parent.get(x, x) != x:
                x = parent[x]
            return x
        self.internal = set()
        at = self.node_segs()
        self.trims = {}
        for k, q in enumerate(self.segs):
            for e in (0, 1):
                self.trims[(k, e)] = self.arm_trim(k, e, at)
        for k, q in enumerate(self.segs):
            L = LineString(q.P).length
            ta, tb = self.trims[(k, 0)], self.trims[(k, 1)]
            if L - max(ta[1] + tb[0], ta[0] + tb[1]) < MIN_SEG and not (isinstance(q.a, tuple) and q.a[0] == "edge") and not (isinstance(q.b, tuple) and q.b[0] == "edge") \
                    and len(at[q.a]) > 1 and len(at[q.b]) > 1:
                parent[find(q.a)] = find(q.b)
                self.internal.add(k)
        self.find = find


# ---------------------------------------------------------------------------------------------- lane geometry
def lane_offsets(q, net):
    """Offsets (m right of the segment's centre line) of its lanes at every station: array [lanes][stations];
    lanes 0 .. lb-1 run against the segment (0 = the outermost, by the left kerb), then lf along it."""
    n, N = len(q.P), normals(q.P)
    total = q.lb + q.lf
    nom, wid = np.zeros((total, n)), np.zeros((total, n))
    for i in range(n):
        _, r, rev = q.bits[i]
        pf = r["prof"]
        e = road_paint.section(pf)[1]     # the travel lanes' edges, as painted
        l, rt = e[0], e[-1]
        if rev:
            l, rt = -rt, -l
        lw = (rt - l) / max(total, 1)
        nom[:, i] = l + (np.arange(total) + 0.5) * lw
        if lw > 5 and pf["lb"] and pf["lf"]:     # a very wide road: by its centre line
            nom[:, i] = (np.arange(total) - total / 2 + 0.5) * 3.8
            lw = 3.8
        wid[:, i] = lw
    # lines really beside each station
    half = 13.0
    bars = [LineString([q.P[i] - N[i] * half, q.P[i] + N[i] * half]) for i in range(n)]
    bi, li = net.ptree.query(np.array(bars), predicate="intersects")
    hits = [[] for _ in range(n)]
    for a, b in zip(bi, li):
        line, kind = net.paint[b]
        g = bars[a].intersection(line)
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Point":
                continue
            s = line.project(p)
            c0, c1 = line.interpolate(max(s - 0.4, 0)), line.interpolate(min(s + 0.4, line.length))
            d = unit(c1.x - c0.x, c1.y - c0.y)
            if abs(d[0] * N[a][0] + d[1] * N[a][1]) > 0.42:   # not along the road
                continue
            hits[a].append(((p.x - q.P[a][0]) * N[a][0] + (p.y - q.P[a][1]) * N[a][1], kind))
    off = nom.copy()
    ok = np.zeros((total, n), bool)
    for i in range(n):
        us = sorted(hits[i])
        by_median = {}      # {lane: offset} from the painted centre line or median outwards, where there is one
        pf = q.bits[i][1]["prof"]
        ys = [u for u, kind in us if kind == "yellow" and abs(u) < pf["width"] / 2 - 2.2]
        if ys and q.lb and q.lf:
            for d, inner, count in ((1, max(ys), q.lf), (-1, min(ys), q.lb)):
                cells, a = [], inner
                for u in sorted((u for u, kind in us if kind != "yellow" and (u - inner) * d > 0.8), key=lambda u: u * d):
                    if (u - a) * d >= 2.4:
                        cells.append((a, u))
                    a = u
                if len(cells) >= count:
                    for j, (a, b) in enumerate(cells[:count]):
                        c = (a + b) / 2 if abs(b - a) <= 5.2 else a + 1.85 * d
                        by_median[q.lb + j if d > 0 else q.lb - 1 - j] = c
        for k in range(total):
            if k in by_median:
                off[k, i], ok[k, i] = by_median[k], True
                continue
            c, w = nom[k, i], wid[k, i]
            lefts = [h for h in us if c - 1.15 * w - 0.8 < h[0] < c - 0.22 * w]
            rights = [h for h in us if c + 0.22 * w < h[0] < c + 1.15 * w + 0.8]
            if not lefts or not rights:
                continue
            (a, ka), (b, kb) = max(lefts), min(rights)
            if 2.5 <= b - a <= 5.2:
                off[k, i], ok[k, i] = (a + b) / 2, True
            elif b - a > 5.2 and "yellow" in (ka, kb):      # an unmarked parking strip or shoulder: keep by the centre line
                off[k, i], ok[k, i] = (a + 1.85 if ka == "yellow" else b - 1.85), True
    for k in range(total):
        # where a station has no lines of its own (junction mouths, gaps in the paint) the shift is carried along
        d = off[k] - nom[k]
        if ok[k].sum() >= 4:
            x = np.arange(n)
            d = np.interp(x, x[ok[k]], d[ok[k]])
            m = 5
            pad = np.pad(d, m, mode="edge")
            d = np.array([np.median(pad[i:i + 2 * m + 1]) for i in range(n)])
        else:
            d = np.zeros(n)
        off[k] = nom[k] + d
        if n > 8:
            off[k] = gauss(off[k], 4.0, ends=False)
    # never closer than this to each other
    for i in range(n):
        for k in range(1, total):
            gap = off[k, i] - off[k - 1, i]
            if gap < 2.75:
                off[k, i] += (2.75 - gap) / 2
                off[k - 1, i] -= (2.75 - gap) / 2
    # kerbside parked cars: move over, no further than needed
    road = LineString(q.P)
    for c in net.parked:
        if road.distance(c) > 9:
            continue
        for x, y in list(c.exterior.coords)[:-1] + [(c.centroid.x, c.centroid.y)]:
            s = road.project(Point(x, y))
            i = int(round(s / road.length * (n - 1)))
            if i <= 0 or i >= n - 1:
                continue
            u = (x - q.P[i][0]) * N[i][0] + (y - q.P[i][1]) * N[i][1]
            for k in (0, total - 1):
                need = CAR_HALF + 0.25
                if abs(off[k, i] - u) < need or (k == total - 1 and u < off[k, i] and u > nom[k, i] - 1) or (k == 0 and u > off[k, i] and u < nom[k, i] + 1):
                    lo, hi = max(i - 6, 0), min(i + 7, n)
                    if u > nom[k].mean() or (total == 1 and u > 0):
                        off[k, lo:hi] = np.minimum(off[k, lo:hi], u - need)
                    else:
                        off[k, lo:hi] = np.maximum(off[k, lo:hi], u + need)
    for k in range(total):
        if n > 8:
            off[k] = gauss(off[k], 3.0, ends=False)
    return off, wid


def ease(P, rmin=7.5):
    """Round off bends tighter than a car takes, only where they are."""
    P = np.asarray(P, float)
    if len(P) < 9:
        return P
    for _ in range(12):
        d = np.diff(P, axis=0)
        h = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        k = np.zeros(len(P))
        k[1:-1] = np.abs(np.diff(h)) / np.maximum(np.hypot(d[1:, 0], d[1:, 1]), 0.2)
        k = np.convolve(k, np.ones(3) / 3, "same")
        if k.max() < 1 / rmin:
            break
        w = np.convolve((k > 0.8 / rmin).astype(float), np.ones(9), "same").clip(0, 1)
        w = np.convolve(w, np.ones(5) / 5, "same")
        w[0] = w[-1] = 0
        P = P + (gauss(P, 2.0) - P) * w[:, None]
    return P


def bezier(p0, d0, p1, d1, a, b, n):
    t = np.linspace(0, 1, n)[:, None]
    q0, q1 = p0 + d0 * a, p1 - d1 * b
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * q0 + 3 * (1 - t) * t ** 2 * q1 + t ** 3 * p1


TURN_CLEAR = 1.35     # a turn's middle line keeps this far from the kerbs where it can: half a car and a hand's breadth (m)


def turn_curve(p0, d0, p1, d1, kerbs=None):
    """The smoothest cubic from (p0, d0) to (p1, d1): the handle lengths with the largest smallest radius. Where that comes
    too near a kerb (kerbs: an STRtree of kerb lines), the turn first runs on straight, or straightens up earlier."""
    p0, d0, p1, d1 = (np.asarray(v, float) for v in (p0, d0, p1, d1))
    s0, c = _turn_curve(p0, d0, p1, d1)
    if kerbs is None or len(kerbs.geometries) == 0:
        return c
    def tight(P):
        """how far the curve (its ends, given by the lanes, left out) comes short of TURN_CLEAR; over a kerb counts double"""
        g = LineString(P[2:-2])
        near = kerbs.query(g.buffer(TURN_CLEAR))
        if not len(near):
            return 0.0
        q = kerbs.geometries[near]
        return max(TURN_CLEAR - float(shapely.distance(q, g).min()), 0.0) + (TURN_CLEAR if shapely.intersects(q, g).any() else 0.0)
    t0 = tight(c)
    if t0 <= 0:
        return c
    D = np.hypot(*(p1 - p0))
    best = (4 * t0 + s0, c)
    for a in np.arange(0, 0.55, 0.1) * D:
        for b in np.arange(0, 0.55, 0.1) * D:
            q0, q1 = p0 + d0 * a, p1 - d1 * b
            if a + b == 0 or (q1 - q0) @ d0 <= 0 or (q1 - q0) @ d1 <= 0:
                continue
            s, m = _turn_curve(q0, d0, q1, d1)
            C = np.concatenate([p0[None] if a else np.zeros((0, 2)), m, p1[None] if b else np.zeros((0, 2))])
            score = 4 * tight(C) + s + (10 if min_radius(C) < 4.2 else 0)
            if score < best[0]:
                best = (score, C)
    return best[1]


def _turn_curve(p0, d0, p1, d1, back=False):
    """(back: the end may lie a little behind the start, as with a square turn whose lane ends late)"""
    D = np.hypot(*(p1 - p0))
    best = None
    for fa in (0.28, 0.36, 0.44, 0.52, 0.62, 0.74):
        for fb in (0.28, 0.36, 0.44, 0.52, 0.62, 0.74):
            c = bezier(p0, d0, p1, d1, fa * D, fb * D, 33)
            v = np.diff(c, axis=0)
            if not back and (v @ d0 < -1e-6).any() and d0 @ d1 > 0:
                continue
            h = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
            ds = np.hypot(v[:, 0], v[:, 1])
            k = np.abs(np.diff(h)) / np.maximum((ds[1:] + ds[:-1]) / 2, 1e-6)
            score = k.max() + 0.002 * ds.sum() + 0.15 * np.abs(np.diff(k)).max()
            if best is None or score < best[0]:
                best = (score, c)
    if best is None and not back and d0 @ d1 < 0.5:
        return _turn_curve(p0, d0, p1, d1, True)
    return best if best else (1e9, np.array([p0, p1]))


def heading(P, end):
    v = P[-1] - P[-3 if len(P) > 2 else -2] if end else P[2 if len(P) > 2 else 1] - P[0]
    return np.array(unit(*v))


def parse_turn_lanes(q, end, count):
    """[set of moves] left to right for the lanes arriving at this end of the segment, from OSM turn:lanes, or None"""
    _, r, rev = q.bits[0 if end == 0 else -1]
    along = (end == 1) != rev     # the arriving lanes run along the way's own direction
    t = r["tags"]
    v = t.get("turn:lanes:forward" if along else "turn:lanes:backward") or (t.get("turn:lanes") if along and r["prof"]["oneway"] else None)
    if r["prof"]["oneway"] is False and v is None:
        v = None
    if not v:
        return None
    lanes = [set(x.replace("slight_", "").replace("through", "straight").split(";")) - {"", "none", "merge_to_left", "merge_to_right"} for x in v.split("|")]
    return lanes if len(lanes) == count else None


def build(osm, streets, landscape, bridges, parked, log=print, service=()):
    net = Net(osm, streets, landscape, bridges, parked, service)
    at = net.node_segs()
    lanes, arms = [], defaultdict(list)     # arms: cluster -> [arm]
    stops = [osm.xy(n["id"]) for n in osm.nodes.values() if n.get("tags", {}).get("highway") == "bus_stop" or n.get("tags", {}).get("public_transport") == "platform"]
    stops = [p for p in stops if p]
    clip_edge = lambda n: isinstance(n, tuple) and n[0] == "edge"
    for k, q in enumerate(net.segs):
        if k in net.internal:
            continue
        off, wid = lane_offsets(q, net)
        N = normals(q.P)
        L = LineString(q.P).length
        (ain, aout), (bin_, bout) = net.trims[(k, 0)], net.trims[(k, 1)]
        total = q.lb + q.lf
        ids_f, ids_b = [], []
        for j in range(total):
            fwd = j >= q.lb
            C = q.P + N * off[j][:, None]
            C = gauss(C, 2.0) if len(C) > 6 else C
            t0, t1 = (aout, bin_) if fwd else (ain, bout)
            st = np.linspace(0, L, len(q.P))
            keep = np.arange(t0, L - t1 + 1e-6, STEP)
            keep = np.append(keep[:-1], L - t1) if len(keep) > 1 else np.array([t0, max(L - t1, t0 + 1)])
            C = np.stack([np.interp(keep, st, C[:, 0]), np.interp(keep, st, C[:, 1])], 1)
            if not fwd:
                C = C[::-1]
            speed = SPEED[q.hw]
            bus = (j < q.bus_b) if not fwd else (j >= total - q.bus_f)   # by the kerb
            start, end = (q.a, q.b) if fwd else (q.b, q.a)
            lane = {"id": len(lanes), "road": q.name or q.hw, "pts": C, "speed": speed, "width": round(float(np.median(wid[j])), 2),
                    "start": start, "end": end, "seg": k, "bus": bus, "hw": q.hw}
            lane["edgeIn"] = clip_edge(start) or len(at[start]) == 1
            lane["edgeOut"] = clip_edge(end) or len(at[end]) == 1
            lane["pts"] = ease(C)
            lanes.append(lane)
            (ids_f if fwd else ids_b).append(lane["id"])
        ids_b = ids_b[::-1]   # left to right as seen by its drivers (lane 0 is the kerbside one)
        for e in (0, 1):
            n = q.a if e == 0 else q.b
            if clip_edge(n) or len(at[n]) == 1:
                continue
            P = q.P if e == 0 else q.P[::-1]
            d = heading(P, 0)   # pointing away from the junction
            i = min(int(net.trims[(k, e)][0]) + 1, len(P) - 2)
            d = np.array(unit(*(P[min(i + 4, len(P) - 1)] - P[max(i - 4, 0)])))
            arms[net.find(n)].append({"seg": k, "end": e, "node": n, "d": d, "in": ids_f if e == 1 else ids_b, "out": ids_b if e == 1 else ids_f,
                                      "rank": RANK[q.hw], "name": q.name, "turn": parse_turn_lanes(q, e, len(ids_f if e == 1 else ids_b))})
    # internal links: which nodes of a cluster lead to which
    junctions, turns = [], []

    def turn(J, a, s, t, kind, bus=False):
        p0, p1 = np.asarray(lanes[s]["pts"]), np.asarray(lanes[t]["pts"])
        C = turn_curve(p0[-1], heading(p0, 1), p1[0], heading(p1, 0), net.kerbs)
        T = {"id": len(turns), "from": s, "to": t, "pts": C, "kind": kind, "junction": J["id"], "arm": a, "bus": bus or lanes[s]["bus"] or lanes[t]["bus"]}
        turns.append(T)
        J["turns"].append(T["id"])

    sig_nodes = [osm.xy(n["id"]) for n in osm.nodes.values() if n.get("tags", {}).get("highway") == "traffic_signals" and osm.xy(n["id"])]
    sig_nodes += [(o["x"], o["y"]) for o in landscape["objects"] if o["type"] == "traffic_signal"]
    ped_sig = [(o["x"], o["y"]) for o in landscape["objects"] if o["type"] == "ped_signal"]
    stop_nodes = [(n["id"], osm.xy(n["id"]), n["tags"].get("direction")) for n in osm.nodes.values() if n.get("tags", {}).get("highway") == "stop" and osm.xy(n["id"])]
    stop_objs = [(o["x"], o["y"], o["heading"]) for o in landscape["objects"] if o["type"] == "stop_sign"]
    for cl, A in arms.items():
        nodes = {a["node"] for a in A}
        hop = defaultdict(set)
        for k in net.internal:
            q = net.segs[k]
            if net.find(q.a) == cl:
                nodes |= {q.a, q.b}
                if q.lf:
                    hop[q.a].add(q.b)
                if q.lb:
                    hop[q.b].add(q.a)
        def reach(n):
            seen, st = {n}, [n]
            while st:
                for m in hop[st.pop()]:
                    if m not in seen:
                        seen.add(m)
                        st.append(m)
            return seen
        ends = np.array([np.asarray(lanes[i]["pts"][-1]) for a in A for i in a["in"]] + [np.asarray(lanes[i]["pts"][0]) for a in A for i in a["out"]])
        c = ends.mean(0)
        J = {"id": len(junctions), "at": c, "arms": A, "nodes": nodes, "real": len(A) > 2}
        junctions.append(J)
        for a in A:
            for i in a["in"]:
                lanes[i]["junction"] = J["id"]
        J["turns"] = []
        through = []      # (arm, its lanes that go straight on, the lanes ahead)
        for a in A:
            car_in = [i for i in a["in"] if not lanes[i]["bus"]]
            bus_in = [i for i in a["in"] if lanes[i]["bus"]]
            if not a["in"]:
                continue
            ok_nodes = reach(a["node"])
            moves = []
            for b in A:
                if b is a or not b["out"] or b["node"] not in ok_nodes:
                    continue
                din = -a["d"]
                ang = math.degrees(math.atan2(din[0] * b["d"][1] - din[1] * b["d"][0], din @ b["d"]))   # + = left
                moves.append((ang, b))
            if not moves:
                if car_in or bus_in:
                    log(f"  no way out of junction {J['id']} at {c.round()} from {a['name']}")
                continue
            straight = min(moves, key=lambda m: abs(m[0]))
            kinds = []
            for ang, b in moves:
                kind = "straight" if b is straight[1] and abs(ang) < 50 else ("left" if ang > 0 else "right")
                if abs(ang) > 160 and kind != "straight":
                    kind = "u"
                if kind == "straight" and len(A) > 2 and abs(ang) > 38 and len(moves) > 1 and any(abs(m[0]) < 60 and m[1] is not b for m in moves):
                    kind = "left" if ang > 0 else "right"
                kinds.append((kind, ang, b))
            have = {k for k, _, _ in kinds}
            n = len(car_in)
            allow = a["turn"] if a["turn"] and n == len(a["turn"]) else None
            if allow:   # a move no tagged lane serves goes to the lane on its side; tags for moves that don't exist are dropped
                allow = [set(x) & have for x in allow]
                for m, i in (("left", 0), ("right", n - 1), ("straight", n - 1)):
                    if m in have and not any(m in x for x in allow):
                        allow[i].add(m)
                for i, x in enumerate(allow):
                    if not x:
                        x.add("straight" if "straight" in have else next(iter(have)))
            elif n:
                allow = []
                for i in range(n):
                    x = set()
                    if "straight" in have:
                        x.add("straight")
                    if i == 0 and "left" in have:
                        x.add("left")
                        if n >= 3 or (n == 2 and len(straight[1]["out"]) < 2 and "straight" in have):
                            x.discard("straight")
                    if i == n - 1 and "right" in have:
                        x.add("right")
                    if not x:
                        x |= {"left"} if i < n / 2 and "left" in have else ({"right"} if "right" in have else have)
                    allow.append(x)
            pairs = []
            for kind, ang, b in kinds:
                if kind == "u":
                    continue
                outs = [i for i in b["out"] if not lanes[i]["bus"]]
                bouts = [i for i in b["out"] if lanes[i]["bus"]]
                srcs = [car_in[i] for i in range(n) if kind in allow[i]] if n else []
                if srcs and outs:
                    m, o = len(srcs), len(outs)
                    if kind == "left":
                        pr = [(srcs[i], outs[min(i, o - 1)]) for i in range(m)]
                    elif kind == "right":
                        pr = [(srcs[m - 1 - i], outs[max(o - 1 - i, 0)]) for i in range(m)]
                    else:
                        pr = straight_pairs(srcs, outs, lanes, len(A) == 2)
                    pairs += [(s, t, kind) for s, t in pr]
                if bouts:      # into the bus lane: from the bus lane, else from the lane nearest it
                    src = bus_in or (srcs[-1:] if kind != "left" else srcs[:1])
                    pairs += [(src[min(i, len(src) - 1)], t, kind) for i, t in enumerate(bouts)] if src else []
                elif bus_in and outs:
                    pairs += [(i, outs[-1] if kind != "left" else outs[0], kind) for i in bus_in]
            for s, t, kind in dict.fromkeys(pairs):
                turn(J, a, s, t, kind)
            ahead = straight[1]["out"] if "straight" in have else []
            if n and ahead and "straight" in set().union(*allow):
                through.append((a, [car_in[i] for i in range(n) if "straight" in allow[i]], ahead))
            # a bus stop beside a lane that only turns right: buses go straight on from it
            if n and ahead and "straight" not in allow[-1] and bus_stop_beside(lanes[car_in[-1]]["pts"], stops):
                turn(J, a, car_in[-1], ahead[-1], "straight", bus=True)
        # every lane ahead is fed: one left without a way in would be pruned, and with it perhaps the only way on
        fed = {turns[i]["to"] for i in J["turns"]}
        for a, srcs, outs in through:
            for t in outs:
                if t not in fed and not lanes[t]["bus"]:
                    p = np.asarray(lanes[t]["pts"][0])
                    d = heading(np.asarray(lanes[srcs[0]]["pts"]), 1)
                    side = lambda i: abs(float((np.asarray(lanes[i]["pts"][-1]) - p) @ np.array([d[1], -d[0]])))
                    turn(J, a, min(srcs, key=side), t, "straight")
                    fed.add(t)
        control(J, A, lanes, turns, sig_nodes, ped_sig, stop_nodes, stop_objs, net, osm)
    return net, lanes, turns, junctions


def bus_stop_beside(P, stops):
    """Whether a bus stop stands to the right of the lane P, on its last 60 m or just past its end."""
    g, d = LineString(P), heading(np.asarray(P), 1)
    e = np.asarray(P[-1], float)
    for p in stops:
        v = np.asarray(p) - e
        if v @ d > 0:
            if v @ d < 14 and 1 < v[0] * d[1] - v[1] * d[0] < 8:
                return True
            continue
        s = g.project(Point(p))
        if s < g.length - 60 or not 1 < g.distance(Point(p)) < 8:
            continue
        a, b = g.interpolate(max(s - 1, 0)), g.interpolate(min(s + 1, g.length))
        if (p[0] - a.x) * (b.y - a.y) - (p[1] - a.y) * (b.x - a.x) > 0:
            return True
    return False


def straight_pairs(srcs, outs, lanes, joint):
    """Lane i on this side carries on into the lane best in line with it; every lane beyond a joint is fed by one."""
    m, o = len(srcs), len(outs)
    end = [np.asarray(lanes[i]["pts"][-1]) for i in srcs]
    d = heading(np.asarray(lanes[srcs[0]]["pts"]), 1)
    r = np.array([d[1], -d[0]])
    us = [float(p @ r) for p in end]
    # straight-line projection of the out lanes back to here
    uo = [float(np.asarray(lanes[i]["pts"][0]) @ r) for i in outs]
    if m >= o:
        best = min(range(m - o + 1), key=lambda k: sum(abs(us[k + j] - uo[j]) for j in range(o)))
        pr = [(srcs[best + j], outs[j]) for j in range(o)]
        pr += [(srcs[i], outs[0]) for i in range(best)] + [(srcs[i], outs[-1]) for i in range(best + o, m)]
    else:
        best = min(range(o - m + 1), key=lambda k: sum(abs(us[j] - uo[k + j]) for j in range(m)))
        pr = [(srcs[j], outs[best + j]) for j in range(m)]
        if joint:   # new lanes open up beyond the joint: reached from the nearest lane
            pr += [(srcs[0], outs[i]) for i in range(best)] + [(srcs[-1], outs[i]) for i in range(best + m, o)]
    return pr


def control(J, A, lanes, turns, sig_nodes, ped_sig, stop_nodes, stop_objs, net, osm):
    c = J["at"]
    ins = [i for a in A for i in a["in"]]
    reach = max([np.hypot(*(np.asarray(lanes[i]["pts"][-1]) - c)) for i in ins] + [8.0])
    near = [p for p in sig_nodes if math.dist(p, c) < reach + 6]
    J["control"], J["stop"], J["yield"] = "none", [], []
    if len(A) == 2:
        cw = any(isinstance(n, tuple) and n[0] == "cw" for n in J["nodes"])
        if near and cw:
            J["control"] = "signal"
        elif cw:
            J["control"] = "yield"
        return
    if near:
        J["control"] = "signal"
        return
    # stop signs: on the arm whose incoming lanes pass them
    for a in A:
        q = net.segs[a["seg"]]
        P = q.P if a["end"] == 0 else q.P[::-1]
        line = LineString(P[:40])
        found = False
        for nid, xy, direction in stop_nodes:
            if line.distance(Point(xy)) < 2.5 and line.project(Point(xy)) < 38 and math.dist(xy, c) < reach + 14:
                found = True
        for x, y, h in stop_objs:   # a sign faces the traffic it stops: its heading points out along the arm
            hx, hy = math.sin(math.radians(h)), math.cos(math.radians(h))
            if line.distance(Point(x, y)) < 9 and math.dist((x, y), c) < reach + 9 and hx * a["d"][0] + hy * a["d"][1] > 0.7:
                found = True
        if found and a["in"]:
            J["stop"] += a["in"]
    if J["stop"]:
        J["control"] = "stop"
        return
    # no signs: the arm that ends here (a T), else the smaller roads, gives way
    minor = []
    for a in A:
        opp = [b for b in A if b is not a and a["d"] @ b["d"] < -0.75]
        if not opp and len(A) == 3:
            minor.append(a)
    if not minor:
        top = max(a["rank"] for a in A)
        minor = [a for a in A if a["rank"] < top]
    J["yield"] = [i for a in minor for i in a["in"]]
    J["control"] = "yield"


def finish(net, lanes, turns, junctions, crosswalk_edges):
    """Conflicts, crosswalks, priorities, phases. crosswalk_edges: [(edge id, LineString, width)]."""
    T_line = [LineString(t["pts"]) for t in turns]
    cwp = [(e, l.buffer(w / 2, cap_style="flat")) for e, l, w in crosswalk_edges]
    ctree = shapely.STRtree([p for _, p in cwp]) if cwp else None
    lane_cw = defaultdict(list)
    for t, l in zip(turns, T_line):
        t["crosswalks"] = sorted({cwp[k][0] for k in ctree.query(l, predicate="intersects")}) if cwp else []
    for ln in lanes:
        l = LineString(ln["pts"])
        for k in (ctree.query(l, predicate="intersects") if cwp else []):
            lane_cw[cwp[k][0]].append(ln["id"])
    for J in junctions:
        ids = J["turns"]
        for i in ids:
            turns[i].setdefault("conflicts", [])
            turns[i].setdefault("yieldTo", [])
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                a, b = turns[ids[x]], turns[ids[y]]
                if a["from"] == b["from"]:
                    continue
                hit = a["to"] == b["to"]
                if not hit:
                    la, lb = T_line[a["id"]], T_line[b["id"]]
                    hit = la.distance(lb) < 1.9
                    if hit and a["arm"] is b["arm"]:   # side by side out of the same road: only if they really close in
                        hit = la.crosses(lb)
                if hit:
                    a["conflicts"].append(b["id"])
                    b["conflicts"].append(a["id"])
        stop, yld = set(J["stop"]), set(J["yield"])
        allway = J["control"] == "stop" and all(i in stop for a in J["arms"] for i in a["in"])
        def level(t):
            if J["control"] == "signal" or allway:
                return 0
            return 1 if t["from"] in stop or t["from"] in yld else 0
        for i in ids:
            t = turns[i]
            for o in t["conflicts"]:
                u = turns[o]
                if t["arm"] is u["arm"]:
                    continue
                lt, lu = level(t), level(u)
                kt = {"straight": 0, "right": 1, "left": 2, "u": 3}[t["kind"]]
                ku = {"straight": 0, "right": 1, "left": 2, "u": 3}[u["kind"]]
                if lt > lu or (lt == lu and (kt > ku or (kt == ku and not opposite(t, u) and right_of(t, u)))):
                    t["yieldTo"].append(o)
        phases(J, lanes, turns, crosswalk_edges)
    return lane_cw


def opposite(t, u):
    return t["arm"]["d"] @ u["arm"]["d"] < -0.6


def right_of(t, u):
    """u comes from t's right"""
    d, e = -t["arm"]["d"], u["arm"]["d"]
    return d[0] * e[1] - d[1] * e[0] < 0


def phases(J, lanes, turns, crosswalk_edges):
    J["phases"], J["walk"], J["green"] = [], [], []
    if J["control"] != "signal":
        return
    mine = sorted({e for i in J["turns"] for e in turns[i]["crosswalks"]})
    length = {e: l.length for e, l, _ in crosswalk_edges}
    A = [a for a in J["arms"] if a["in"]]
    if len(J["arms"]) == 2:
        J["phases"] = [[i for a in A for i in a["in"]], []]
        J["walk"] = [[], mine]
        J["green"] = [34, 12]
        return
    left = list(range(len(A)))
    groups = []
    while left:
        i = left.pop(0)
        g = [i]
        for j in left:
            if A[i]["d"] @ A[j]["d"] < -0.7:
                g.append(j)
                left.remove(j)
                break
        groups.append(g)
    groups.sort(key=lambda g: -max(A[i]["rank"] for i in g) * 10 - len(g))
    arm_cw = {}     # crosswalk -> the arms it crosses: the arm whose lanes meet a turn on it
    for e in mine:
        s = set()
        for a_i, a in enumerate(J["arms"]):
            q = net_line(a, lanes)
            line = next(l for x, l, _ in crosswalk_edges if x == e)
            if q is not None and line.distance(q) < 0.5:
                s.add(id(a))
        arm_cw[e] = s
    for g in groups:
        green = {id(A[i]) for i in g}
        J["phases"].append([l for i in g for l in A[i]["in"]])
        walk = []
        for e in mine:
            if arm_cw[e] & green:
                continue
            # a straight movement of this phase over the crosswalk forbids it too
            if any(e in turns[t]["crosswalks"] and turns[t]["kind"] == "straight" and id(turns[t]["arm"]) in green for t in J["turns"]):
                continue
            walk.append(e)
        J["walk"].append(walk)
        rank = max(A[i]["rank"] for i in g)
        need = max([length[e] / 1.2 + 6 for e in walk] + [0])
        J["green"].append(round(max({6: 30, 5: 30, 4: 22, 3: 18, 2: 14, 0: 10}[rank], need)))
    # a crosswalk no phase lets walk gets a phase of its own
    rest = [e for e in mine if not any(e in w for w in J["walk"])]
    if rest:
        J["phases"].append([])
        J["walk"].append(rest)
        J["green"].append(round(max(length[e] / 1.2 + 6 for e in rest)))


def net_line(a, lanes):
    """The arm's axis from the junction centre side out to where its lanes start (covers its crosswalk)."""
    ids = a["in"] + a["out"]
    if not ids:
        return None
    pts = [np.asarray(lanes[i]["pts"][-1 if i in a["in"] else 0]) for i in ids]
    m = np.mean(pts, 0)
    return LineString([m + a["d"] * 1.0, m - a["d"] * 7.0])
