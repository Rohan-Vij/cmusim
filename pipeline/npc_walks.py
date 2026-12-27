"""The NPC walking graph (called by build_npc_nav.py; docs/NPC.md).

The paved ground people walk on is painted into a 0.25 m raster from the same data the sim draws (ground.json, then the
landscape surfaces, steps and ramps on top), minus everything solid: building parts, the heroes' own collision meshes
(what a player bumps into between knee and head height), walls, fences, hedges, planters, water, planting. Its centre lines
(thinned to one pixel, short spurs dropped) are the graph, so every path keeps to the middle of the paving with a
measured width and cannot cross a wall. Crosswalks, footbridges and the sidewalks on road decks are added as their own
edges, gaps across driveways and parking are bridged where nothing stands in the way, and small objects (posts, trees,
benches) push the paths aside.
"""
import json
import heapq
import math
from collections import defaultdict

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon

import rasters
from audit_streets import PED
from npc_lanes import CLIP, gauss, normals, resample, unit

RES = 0.25
NX, NY = int((CLIP[2] - CLIP[0]) / RES), int((CLIP[3] - CLIP[1]) / RES)
WALK = PED | {"rubber", "setts"}
CLOSED = {"planting", "mulch", "flower_bed", "groundcover", "rain_garden", "water", "scrub", "hedge"}   # no walking through
KERBED = 5.0     # a kerb line this close to a service way's centre line is that drive's kerb (m)
LOW = {"curb", "lawn_edge"}
# radius (m) of the objects paths keep clear of
OBJECT_R = {"bench": 0.75, "bench_backless": 0.7, "cafe_set": 1.0, "planter": 0.6, "planter_round": 0.6, "bike_rack": 0.7, "picnic_table": 1.0,
            "chair": 0.35, "trash_recycling": 0.5, "trash": 0.35, "recycling": 0.35, "light_post_tall": 0.2, "lamp": 0.18, "lamp_globe": 0.18,
            "lamp_double": 0.18, "utility_pole": 0.25, "traffic_signal": 0.25, "ped_signal": 0.15, "bus_stop_pole": 0.1, "fire_hydrant": 0.25,
            "mailbox": 0.4, "bollard": 0.12, "bollard_light": 0.12, "boulder": 0.6, "flagpole": 0.2, "sign": 0.15, "stop_sign": 0.1,
            "street_sign": 0.1, "parking_meter": 0.12, "emergency_phone": 0.25, "electrical_box": 0.6, "dumpster": 1.2, "newspaper_box": 0.4,
            "info_board": 0.6, "statue": 0.8, "column": 0.4, "fountain": 1.5, "shrub": 0.5, "umbrella": 0.2, "pay_station": 0.4, "flex_post": 0.1,
            "field_light": 0.4, "bike_repair_station": 0.4}


def ij(x, y):
    return np.floor((np.asarray(x) - CLIP[0]) / RES).astype(int), np.floor((CLIP[3] - np.asarray(y)) / RES).astype(int)


def xy(i, j):
    return CLIP[0] + (np.asarray(i) + 0.5) * RES, CLIP[3] - (np.asarray(j) + 0.5) * RES


class Paint:
    """One-byte raster painted with polygons."""

    def __init__(self):
        self.img = Image.new("L", (NX, NY), 0)
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def px(p):
        return ((p[0] - CLIP[0]) / RES - 0.5, (CLIP[3] - p[1]) / RES - 0.5)

    def rings(self, rings, v):
        if len(rings) == 1:
            if len(rings[0]) > 2:
                self.d.polygon([self.px(p) for p in rings[0]], fill=v)
            return
        P = np.array([self.px(p) for p in rings[0]])
        x0, y0 = np.floor(P.min(0)).astype(int) - 1
        x1, y1 = np.ceil(P.max(0)).astype(int) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, NX), min(y1, NY)
        if x1 <= x0 or y1 <= y0:
            return
        m = Image.new("1", (x1 - x0, y1 - y0))
        d = ImageDraw.Draw(m)
        for k, r in enumerate(rings):
            if len(r) > 2:
                d.polygon([(a - x0, b - y0) for a, b in map(self.px, r)], fill=1 if k == 0 else 0)
        self.img.paste(v, (x0, y0, x1, y1), m)

    def geom(self, g, v):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and not p.is_empty:
                self.rings([list(p.exterior.coords)] + [list(h.coords) for h in p.interiors], v)

    def array(self):
        return np.array(self.img)


def disc(a, x, y, r):
    i0, j0 = ij(x - r, y + r)
    i1, j1 = ij(x + r, y - r)
    ii, jj = np.meshgrid(np.arange(max(i0, 0), min(i1 + 1, NX)), np.arange(max(j0, 0), min(j1 + 1, NY)))
    X, Y = xy(ii, jj)
    m = (X - x) ** 2 + (Y - y) ** 2 <= (r + RES * 0.35) ** 2
    a[jj[m], ii[m]] = True


class Terrain:
    def __init__(self, meta, path):
        t = meta["terrain"]
        self.h = np.fromfile(path, np.float32).reshape(t["ny"], t["nx"])
        self.x0, self.y0, self.c = t["x0"], t["y0"], t["cell"]

    def at(self, x, y):
        fx, fy = (np.asarray(x, float) - self.x0) / self.c, (np.asarray(y, float) - self.y0) / self.c
        h = ndimage.map_coordinates(self.h, [np.atleast_1d(fy), np.atleast_1d(fx)], order=1, mode="nearest")
        return h if np.ndim(x) else float(h[0])


def triangles_mask(T, terrain, lo, hi):
    """Cells covered by the part of the triangles (n x 3 x 3) between lo and hi m above the ground."""
    out = np.zeros((NY, NX), bool)
    if not len(T):
        return out
    x, y = T[:, :, 0], T[:, :, 1]
    g = terrain.at(np.column_stack([x, x.mean(1)]), np.column_stack([y, y.mean(1)]))
    keep = (T[:, :, 2].max(1) > g.min(1) + lo - 0.3) & (T[:, :, 2].min(1) < g.max(1) + hi + 0.3)
    T, g = T[keep], g[keep]
    def put(P):
        i, j = ij(P[:, 0], P[:, 1])
        ok = (i >= 0) & (i < NX) & (j >= 0) & (j < NY)
        P, i, j = P[ok], i[ok], j[ok]
        z = P[:, 2] - terrain.at(P[:, 0], P[:, 1])
        b = (z > lo) & (z < hi)
        out[j[b], i[b]] = True
    # upright triangles: cut by level planes every 0.35 m, the cuts drawn as lines
    tall = np.ptp(T[:, :, 2], axis=1) > 0.35
    U, gu = T[tall], g[tall]
    z0, z1 = np.maximum(U[:, :, 2].min(1), gu.min(1) + lo - 0.35), np.minimum(U[:, :, 2].max(1), gu.max(1) + hi + 0.35)
    k0, k1 = np.ceil(z0 / 0.35).astype(int), np.floor(z1 / 0.35).astype(int)
    cnt = np.maximum(k1 - k0 + 1, 0)
    who = np.repeat(np.arange(len(U)), cnt)
    first = np.repeat(np.cumsum(cnt) - cnt, cnt)
    level = (k0[who] + np.arange(len(who)) - first) * 0.35
    Q = U[who]
    ends = np.full((len(who), 2, 3), np.nan)
    have = np.zeros(len(who), int)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        za, zb = Q[:, a, 2] - level, Q[:, b, 2] - level
        hit = (za < 0) != (zb < 0)
        t = np.where(hit, za / np.where(hit, za - zb, 1), 0)[:, None]
        p = Q[:, a] + (Q[:, b] - Q[:, a]) * t
        r = np.flatnonzero(hit & (have < 2))
        ends[r, have[r]] = p[r]
        have[r] += 1
    ends = ends[have == 2]
    n = np.ceil(np.hypot(*(ends[:, 1] - ends[:, 0])[:, :2].T) / 0.2).astype(int) + 1
    for s in range(0, len(ends), 20000):
        e, m = ends[s:s + 20000], n[s:s + 20000]
        w = np.repeat(np.arange(len(e)), m + 1)
        t = (np.arange(len(w)) - np.repeat(np.cumsum(m + 1) - (m + 1), m + 1)) / np.repeat(m, m + 1)
        put(e[w, 0] + (e[w, 1] - e[w, 0]) * t[:, None])
    T = T[~tall]
    # sample each triangle densely enough to touch every cell it crosses
    e = np.maximum.reduce([np.hypot(*(T[:, a] - T[:, b])[:, :2].T) for a, b in ((0, 1), (1, 2), (2, 0))])
    ez = np.maximum.reduce([np.abs((T[:, a] - T[:, b])[:, 2]) for a, b in ((0, 1), (1, 2), (2, 0))])
    n = np.clip(np.ceil(np.maximum(e / 0.2, ez / 0.45)), 1, 400).astype(int)
    for k in np.unique(np.minimum(np.ceil(np.log2(n)).astype(int), 9)):
        S = T[np.minimum(np.ceil(np.log2(n)).astype(int), 9) == k]
        m = 2 ** k
        u, v = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
        q = (u + v <= m)
        u, v = u[q] / m, v[q] / m
        w = np.stack([1 - u - v, u, v], 1)
        for s in range(0, len(S), max(1, 400000 // len(w))):
            P = np.einsum("kv,tvc->tkc", w, S[s:s + max(1, 400000 // len(w))]).reshape(-1, 3)
            put(P)
    return out


# ---------------------------------------------------------------------------------------------- thinning
def _lut():
    a = np.zeros(256, bool)
    b = np.zeros(256, bool)
    for c in range(256):
        p = [(c >> k) & 1 for k in range(8)]      # p2 (n), p3 (ne), p4 (e), p5, p6 (s), p7, p8 (w), p9 (nw)
        B = sum(p)
        A = sum(1 for k in range(8) if p[k] == 0 and p[(k + 1) % 8] == 1)
        base = 2 <= B <= 6 and A == 1
        a[c] = base and p[0] * p[2] * p[4] == 0 and p[2] * p[4] * p[6] == 0
        b[c] = base and p[0] * p[2] * p[6] == 0 and p[0] * p[4] * p[6] == 0
    return a, b


def thin(mask):
    """Zhang-Suen thinning, visiting only the border each pass."""
    m = np.pad(mask, 1).astype(np.uint8)
    W = m.shape[1]
    f = m.ravel()
    off = np.array([-W, -W + 1, 1, W + 1, W, W - 1, -1, -W - 1])
    la, lb = _lut()
    front = np.flatnonzero(f)
    front = front[(f[front - 1] & f[front + 1] & f[front - W] & f[front + W]) == 0]
    def code(ix):
        c = np.zeros(len(ix), np.uint8)
        for k, o in enumerate(off):
            c |= f[ix + o] << np.uint8(k)
        return c
    while len(front):
        gone = []
        for lut in (la, lb):
            front = front[f[front] == 1]
            d = front[lut[code(front)]]
            f[d] = 0
            gone.append(d)
        d = np.concatenate(gone)
        if not len(d):
            break
        nb = np.unique((d[:, None] + off[None]).ravel())
        front = np.union1d(nb[f[nb] == 1], front[f[front] == 1])
        # border pixels that did not change stay in the front only while a neighbour changed
        front = nb[f[nb] == 1]
    # one last pass leaves two-pixel staircases: drop corner pixels
    for lut in (la, lb):
        ix = np.flatnonzero(f)
        for i in ix[lut[code(ix)]]:
            c = 0
            for k, o in enumerate(off):
                c |= int(f[i + o]) << k
            if lut[c]:
                f[i] = 0
    return m[1:-1, 1:-1].astype(bool)


# ---------------------------------------------------------------------------------------------- the graph
class Graph:
    def __init__(self):
        self.nodes, self.edges = [], {}
        self.next = 0

    def node(self, p):
        self.nodes.append((float(p[0]), float(p[1])))
        return len(self.nodes) - 1

    def edge(self, a, b, path, **kw):
        P = np.asarray(path, float).copy()
        P[0], P[-1] = self.nodes[a], self.nodes[b]
        self.edges[self.next] = {"a": a, "b": b, "P": P, **kw}
        self.next += 1
        return self.next - 1

    def degree(self):
        d = defaultdict(list)
        for k, e in self.edges.items():
            d[e["a"]].append(k)
            d[e["b"]].append(k)
        return d

    def samples(self, step=0.75):
        P, E, S = [], [], []
        for k, e in self.edges.items():
            if e.get("kind") == "crosswalk":
                continue
            Q, t = resample(e["P"], step)
            P.append(Q)
            E.append(np.full(len(Q), k))
            S.append(t)
        return np.concatenate(P), np.concatenate(E), np.concatenate(S)

    def split(self, cuts):
        """cuts: {edge: [arc length]} -> {(edge, s): node}. A cut near an end is that end."""
        out = {}
        for k, ss in cuts.items():
            e = self.edges[k]
            P = e["P"]
            L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
            total = L[-1]
            marks = []
            for s in sorted(set(ss)):
                if s < 0.9:
                    out[(k, s)] = e["a"]
                elif s > total - 0.9:
                    out[(k, s)] = e["b"]
                elif marks and s - marks[-1][0] < 0.9:
                    out[(k, s)] = marks[-1][1]
                else:
                    p = (np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1]))
                    marks.append((s, self.node(p)))
                    out[(k, s)] = marks[-1][1]
            if not marks:
                continue
            del self.edges[k]
            attr = {a: v for a, v in e.items() if a not in ("a", "b", "P")}
            stops = [(0.0, e["a"])] + marks + [(total, e["b"])]
            for (s0, a), (s1, b) in zip(stops, stops[1:]):
                mid = P[(L > s0 + 1e-6) & (L < s1 - 1e-6)]
                self.edge(a, b, np.concatenate([[self.nodes[a]], mid, [self.nodes[b]]]), **attr)
        return out

    def components(self):
        parent = list(range(len(self.nodes)))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for e in self.edges.values():
            parent[find(e["a"])] = find(e["b"])
        return find

    def compact(self):
        """Merge through nodes that join just two alike edges, then drop unused nodes."""
        while True:
            d = self.degree()
            done = True
            for n, ks in d.items():
                if len(ks) != 2 or ks[0] == ks[1] or n in self.keep:
                    continue
                e, f = self.edges.get(ks[0]), self.edges.get(ks[1])
                if e is None or f is None or e["kind"] != f["kind"] or e["kind"] == "crosswalk" or e.get("z") is not None or f.get("z") is not None \
                        or abs(e["width"] - f["width"]) > 1.2:
                    continue
                P = e["P"] if e["b"] == n else e["P"][::-1]
                Q = f["P"] if f["a"] == n else f["P"][::-1]
                a, b = (e["a"] if e["b"] == n else e["b"]), (f["b"] if f["a"] == n else f["a"])
                if a == b:
                    continue
                le, lf = LineString(e["P"]).length, LineString(f["P"]).length
                if le + lf > 90:
                    continue
                del self.edges[ks[0]], self.edges[ks[1]]
                self.edge(a, b, np.concatenate([P, Q[1:]]), kind=e["kind"], width=(e["width"] * le + f["width"] * lf) / (le + lf))
                done = False
            if done:
                break

    def finish(self):
        used = sorted({n for e in self.edges.values() for n in (e["a"], e["b"])})
        m = {n: i for i, n in enumerate(used)}
        self.nodes = [self.nodes[n] for n in used]
        ids = {}
        for i, (k, e) in enumerate(list(self.edges.items())):
            e["a"], e["b"] = m[e["a"]], m[e["b"]]
            ids[k] = i
        self.edges = {i: e for i, e in enumerate(self.edges.values())}
        return m, ids


class Walks:
    def __init__(self, data, net, terrain, hero, log=print):
        self.data, self.net, self.terrain, self.log = data, net, terrain, log
        self.masks(hero)

    def masks(self, hero):
        G, L, B = self.data["ground"], self.data["landscape"], self.data["buildings"]
        classes = sorted({f["cls"] for f in G["features"]} | {s["type"] for s in L["surfaces"]})
        code = {c: i + 1 for i, c in enumerate(classes)}
        top = Paint()
        for f in G["features"]:
            top.rings(f["rings"], code[f["cls"]])
        for s in L["surfaces"]:
            top.rings(s["rings"], code[s["type"]])
        cls = top.array()
        lut = lambda names: np.isin(cls, [code[c] for c in names if c in code])
        st = Paint()
        for s in L["steps"] + L["ramps"]:
            st.rings([s["bottom"] + s["top"][::-1]], 1)
        self.steps = st.array() > 0
        self.sidewalk = lut({"sidewalk", "tactile"})
        walk = lut(WALK) | self.steps
        mj = Paint()
        mj.geom(self.net.major, 1)
        for r in self.net.roads:
            if r["bridge"] is None and r["hw"] == "service":
                continue
        self.major = mj.array() > 0
        # a service drive between kerbs that a landscape spec paves in asphalt is a drive too: people keep to the walk beside it
        curbs = shapely.union_all([LineString(l["path"]) for l in L["lines"] if l["type"] == "curb"])
        shapely.prepare(curbs)
        kerbed = Paint()
        for w in self.net.osm.ways.values():
            tags = w.get("tags", {})
            line = self.net.osm.way_line(w) if tags.get("highway") == "service" and "bridge" not in tags and "tunnel" not in tags else None
            if line is not None:
                pts = shapely.line_interpolate_point(line, np.arange(0, line.length, 1.0))
                near = pts[shapely.distance(curbs, pts) < KERBED]
                if len(near):
                    kerbed.geom(shapely.union_all(shapely.buffer(near, KERBED)), 1)
        kerbed = (kerbed.array() > 0) & lut({"asphalt"})
        walk &= ~kerbed
        self.service = (lut({"road", "parking"}) | kerbed) & ~self.major
        # solid things
        solid = Paint()
        heroes = {b["id"] for b in B if b.get("model")}
        for b in B:
            for p in b["parts"]:
                if b["id"] in heroes:
                    continue
                if p["bottom"] > b["groundMin"] + 2.6:
                    continue
                solid.rings([p["outer"], *p["holes"]], 1)
        for l in L["lines"]:
            if l["type"] in LOW or l.get("height", 1) < 0.16:
                continue
            g = LineString(l["path"] + ([l["path"][0]] if l.get("closed") else []))
            solid.geom(g.buffer(max(l.get("width", 0.2) / 2, 0.22), cap_style="flat"), 1)
        for g in self.data["parked"]:            # nobody walks through a parked car, nor through a stall that may hold one
            solid.geom(g, 1)
        building = solid.array() > 0
        building |= triangles_mask(hero, self.terrain, 0.45, 1.9)
        # the inside of a hero is not ground either: fill its footprint, less what is open to a walker all the way out
        inside = Paint()
        for b in B:
            if b["id"] in heroes:
                for p in b["parts"]:
                    if p["bottom"] <= b["groundMin"] + 2.6:
                        inside.rings([p["outer"], *p["holes"]], 1)
        self.footprint = inside.array() > 0
        closed = lut(CLOSED)
        self.solid = building
        walk &= ~self.major & ~building
        # enclosed rooms: walkable pockets inside a footprint not reachable from outside it
        free = ~building & ~closed
        lab, n = ndimage.label(free)
        outside = np.bincount(lab[~self.footprint].ravel(), minlength=n + 1) > 60 / RES ** 2
        outside[0] = False
        free &= outside[lab]
        walk &= outside[lab]
        self.open = free & ~self.major           # anything a person could step on away from the traffic
        self.lawn = lut({"grass", "lawn", "turf", "meadow", "pitch", "sports", "track"}) & self.open
        self.walk = walk
        self.cls, self.code = cls, code
        small = np.zeros_like(walk)
        for o in L["objects"]:
            r = OBJECT_R.get(o["type"])
            if r:
                disc(small, o["x"], o["y"], r)
        for t in self.data["trees"]:
            disc(small, t["x"], t["y"], 0.3)
        self.small = small
        self.full = ndimage.distance_transform_edt(self.open & ~small) * RES     # to anything one could bump into
        self.paved = ndimage.distance_transform_edt(walk & ~small) * RES

    def look(self, a, x, y):
        i, j = ij(x, y)
        return a[np.clip(j, 0, NY - 1), np.clip(i, 0, NX - 1)]

    def los(self, p, q, mask, margin=0.0):
        n = max(int(math.dist(p, q) / 0.15), 2)
        t = np.linspace(margin, 1, n) if margin else np.linspace(0, 1, n)
        return bool(self.look(mask, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t).all())

    def refine(self, P):
        """A pixel path -> a smooth one that keeps clear of posts, trees and benches."""
        P = np.asarray(P, float)
        if len(P) > 6:
            P = gauss(P, min(4.0, len(P) / 6))
        P, _ = resample(P, 0.5)
        if len(P) < 4:
            return P
        for _ in range(24):
            d = self.look(self.full, P[:, 0], P[:, 1])
            bad = d < 0.55
            bad[0] = bad[-1] = False
            if not bad.any():
                break
            h = 0.3
            gx = self.look(self.full, P[:, 0] + h, P[:, 1]) - self.look(self.full, P[:, 0] - h, P[:, 1])
            gy = self.look(self.full, P[:, 0], P[:, 1] + h) - self.look(self.full, P[:, 0], P[:, 1] - h)
            g = np.hypot(gx, gy)
            m = bad & (g > 1e-6)
            w = np.convolve(m.astype(float), [0.25, 0.6, 1, 0.6, 0.25], "same").clip(0, 1)
            w[0] = w[-1] = 0
            mv = np.zeros_like(P)
            mv[m] = np.stack([gx[m] / g[m], gy[m] / g[m]], 1) * np.minimum(0.6 - d[m], 0.2)[:, None]
            mv = gauss(mv, 1.2, ends=False) * 1.6
            mv[0] = mv[-1] = 0
            Q = P + mv
            keep = self.look(self.open, Q[:, 0], Q[:, 1])
            P[keep] = Q[keep]
        S = gauss(P, 1.0)
        if self.look(self.full, S[:, 0], S[:, 1]).min() >= min(0.45, self.look(self.full, P[:, 0], P[:, 1]).min()):
            P = S
        # simplify, but never into something
        for tol in (0.12, 0.06, 0.02):
            q = np.array(LineString(P).simplify(tol).coords)
            r, _ = resample(q, 0.25)
            if self.look(self.open & ~self.small, r[:, 0], r[:, 1]).all():
                return q
        return np.array(LineString(P).simplify(0.02).coords)

    def width(self, P):
        r, _ = resample(P, 0.5)
        d = self.look(self.paved, r[:, 0], r[:, 1])
        return float(np.clip(2 * np.percentile(d, 30), 0.8, 9.0))

    def skeleton(self):
        g = Graph()
        g.keep = set()
        dist = ndimage.distance_transform_edt(self.walk) * RES
        core = dist >= 0.42
        # fill pinholes, so a speck in the paving is not a loop
        holes, n = ndimage.label(~core)
        size = np.bincount(holes.ravel(), minlength=n + 1)
        core |= (size < 40)[holes] & self.open
        sk = thin(core)
        J, I = np.nonzero(sk)
        idx = {(i, j): k for k, (i, j) in enumerate(zip(I.tolist(), J.tolist()))}
        nb = [[idx[q] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)) if (q := (i + dx, j + dy)) in idx]
              for i, j in zip(I.tolist(), J.tolist())]
        X, Y = xy(I, J)
        special = {k for k, v in enumerate(nb) if len(v) != 2}
        # junction pixels touching each other are one node
        node_of = {}
        for k in special:
            if k in node_of:
                continue
            st, group = [k], [k]
            node_of[k] = -1
            while st:
                for m in nb[st.pop()]:
                    if m in special and m not in node_of and len(nb[m]) > 2 and len(nb[k]) > 2:
                        node_of[m] = -1
                        st.append(m)
                        group.append(m)
            c = np.array([X[group].mean(), Y[group].mean()])
            best = min(group, key=lambda m: (X[m] - c[0]) ** 2 + (Y[m] - c[1]) ** 2)
            n = g.node((X[best], Y[best]))
            for m in group:
                node_of[m] = n
        seen = set()
        def trace(k, m):
            path = [k, m]
            while path[-1] not in node_of:
                a, b = nb[path[-1]]
                path.append(b if a == path[-2] else a)
                if len(path) > 200000:
                    break
            return path
        for k in list(node_of):
            for m in nb[k]:
                if node_of.get(m) == node_of[k] or (k, m) in seen:
                    continue
                p = trace(k, m)
                seen.add((k, m))
                seen.add((p[-1], p[-2]))
                a, b = node_of[p[0]], node_of[p[-1]]
                if a == b and len(p) < 24:
                    continue
                g.edge(a, b, np.stack([X[p], Y[p]], 1), kind="path", width=0.0)
        for k in range(len(X)):    # pure rings
            pass
        # spurs: the skeleton's branches into corners
        while True:
            d = g.degree()
            drop = []
            for k, e in g.edges.items():
                da, db = len(d[e["a"]]), len(d[e["b"]])
                if min(da, db) != 1:
                    continue
                L = LineString(e["P"]).length
                if da == db == 1:
                    if L < 6:
                        drop.append(k)
                    continue
                hub = e["b"] if da == 1 else e["a"]
                tip = e["a"] if da == 1 else e["b"]
                x, y = g.nodes[tip]
                if min(x - CLIP[0], CLIP[2] - x, y - CLIP[1], CLIP[3] - y) < 3:
                    continue
                r = float(self.look(dist, *g.nodes[hub]))
                if L < max(2.2, 1.5 * r + 0.8):
                    drop.append(k)
            if not drop:
                break
            for k in drop:
                del g.edges[k]
            g.compact()
        g.compact()
        for e in g.edges.values():
            a, b = g.nodes[e["a"]], g.nodes[e["b"]]
            e["P"] = self.refine(e["P"])
            e["P"][0], e["P"][-1] = a, b
        self.g = g
        return g

    def clearance(self, P):
        r, _ = resample(P, 0.25)
        return float(self.look(self.full, r[:, 0], r[:, 1]).min())

    def clear(self, used=(), least=0.25):
        """Walks that brush past something: moved over, else dropped where there is another way round or where they lead to
        nothing (no spot: `used` are the spots' nodes)."""
        g = self.g
        moved, dropped, kept = 0, 0, []
        def other_way(k):
            e = g.edges[k]
            L = LineString(e["P"]).length
            far = max(60.0, 6 * L)
            d = g.degree()
            best, st = {e["a"]: 0.0}, [(0.0, e["a"])]
            while st:
                c, n = heapq.heappop(st)
                if n == e["b"]:
                    return True
                if c > best[n]:
                    continue
                for q in d[n]:
                    if q == k:
                        continue
                    f = g.edges[q]
                    m = f["b"] if f["a"] == n else f["a"]
                    v = c + LineString(f["P"]).length
                    if v < far and v < best.get(m, 1e9):
                        best[m] = v
                        heapq.heappush(st, (v, m))
            return False
        def scrap(k):
            """the edges cut off without k, when they are a short dead end"""
            e, d = g.edges[k], g.degree()
            for start, stays in ((e["a"], e["b"]), (e["b"], e["a"])):
                seen, st, L = {k}, [start], 0.0
                while st and L < 40:
                    for q in d[st.pop()]:
                        if q not in seen:
                            seen.add(q)
                            L += LineString(g.edges[q]["P"]).length
                            st += [g.edges[q]["a"], g.edges[q]["b"]]
                if L < 40 and not any({g.edges[q]["a"], g.edges[q]["b"]} & used - {stays} or g.edges[q]["kind"] == "crosswalk" or g.edges[q].get("z") is not None for q in seen):
                    return seen
            return set()
        for k, e in list(g.edges.items()):
            if k not in g.edges or e["kind"] == "crosswalk" or e.get("z") is not None:
                continue
            c = self.clearance(e["P"])
            if c >= least:
                continue
            Q = self.refine(resample(e["P"], 0.5)[0])
            Q = np.concatenate([[g.nodes[e["a"]]], Q[1:-1], [g.nodes[e["b"]]]]) if len(Q) > 2 else e["P"]
            if self.clearance(Q) > c + 0.02:
                e["P"], c = Q, self.clearance(Q)
                moved += 1
            if c < least:
                if other_way(k):
                    del g.edges[k]
                    dropped += 1
                elif scrap(k):
                    gone = scrap(k)
                    dropped += len(gone)
                    for q in gone:
                        del g.edges[q]
                else:
                    kept.append((round(c, 2),) + tuple(int(v) for v in e["P"][len(e["P"]) // 2]))
        self.log(f"  walks brushing something: {moved} moved over, {dropped} dropped, {len(kept)} kept as the only way {kept[:12]}")

    def classify(self):
        """Steps get their own edges; the rest is sidewalk, path or plaza by what it runs on."""
        g = self.g
        cuts = {}
        for k, e in g.edges.items():
            if e["kind"] != "path" or e.get("fixed"):
                continue
            P, t = resample(e["P"], 0.25)
            on = self.look(self.steps, P[:, 0], P[:, 1]).astype(int)
            ch = np.flatnonzero(np.diff(on))
            if len(ch):
                cuts[k] = [float((t[i] + t[i + 1]) / 2) for i in ch]
        g.split(cuts)
        for e in g.edges.values():
            if e["kind"] != "path" or e.get("fixed"):
                continue
            P, _ = resample(e["P"], 0.25)
            e["width"] = self.width(e["P"])
            if self.look(self.steps, P[:, 0], P[:, 1]).mean() > 0.6:
                e["kind"] = "steps"
            elif self.look(self.sidewalk, P[:, 0], P[:, 1]).mean() > 0.55:
                e["kind"] = "sidewalk"
            elif e["width"] > 6:
                e["kind"] = "plaza"

    def attach(self, pts, reach, mask):
        """For each point the graph node to join it to (splitting an edge where needed), or None: the nearest place on a
        path in straight reach over `mask`."""
        g = self.g
        P, E, S = g.samples()
        tree = cKDTree(P)
        found, cuts = [], defaultdict(list)
        for p in pts:
            near = tree.query_ball_point(p, reach)
            near.sort(key=lambda i: (P[i][0] - p[0]) ** 2 + (P[i][1] - p[1]) ** 2)
            hit = None
            for i in near[:24] + near[24::max(1, len(near) // 60)]:
                if math.dist(P[i], p) < 0.3 or self.los(p, P[i], mask):
                    hit = (int(E[i]), float(S[i]))
                    cuts[hit[0]].append(hit[1])
                    break
            found.append(hit)
        m = g.split(cuts)
        return [None if h is None else m[h] for h in found]

    def link(self, a, b, **kw):
        """A straight connector between two nodes."""
        g = self.g
        if a == b:
            return None
        p, q = g.nodes[a], g.nodes[b]
        if math.dist(p, q) < 0.05:
            return None
        return g.edge(a, b, [p, q], **{"kind": "path", "width": 1.6, **kw})

    def crosswalks(self, cws):
        """Every painted crosswalk, kerb to kerb, joined to the paving at both ends."""
        g = self.g
        rows, pts = [], []
        for c in cws:
            a, b = np.array(c["a"], float), np.array(c["b"], float)
            m = (a + b) / 2
            if not (CLIP[0] + 2 < m[0] < CLIP[2] - 2 and CLIP[1] + 2 < m[1] < CLIP[3] - 2):
                continue
            u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            # back to just off the carriageway
            p, q = a - u * 0.45, b + u * 0.45
            for s in range(12):
                if self.look(self.major, *p):
                    p = p - u * 0.25
                if self.look(self.major, *q):
                    q = q + u * 0.25
            t = np.linspace(0, 1, 40)[:, None]
            m = p + (q - p) * t
            if self.look(self.solid, m[:, 0], m[:, 1]).mean() > 0.05:
                self.log(f"  crosswalk through something solid at {a.round(1)}: skipped")
                continue
            rows.append((p, q, c["width"]))
            pts += [p, q]
        mask = self.open
        at = self.attach(pts, 9.0, mask)
        miss = [k for k, n in enumerate(at) if n is None]
        if miss:     # over a planted strip or a parking apron, if that is all there is
            for k, n in zip(miss, self.attach([pts[k] for k in miss], 12.0, ~self.solid & ~self.major)):
                at[k] = n
        out = []
        for k, (p, q, w) in enumerate(rows):
            na, nb = at[2 * k], at[2 * k + 1]
            if na is None and nb is None:
                self.log(f"  crosswalk with no paving at either end at {p.round(1)}: skipped")
                continue
            A, B = g.node(p), g.node(q)
            for n, m in ((A, na), (B, nb)):
                g.keep.add(n)
                if m is not None:
                    self.link(n, m, kind="sidewalk", width=1.8, fixed=True)
            out.append(g.edge(A, B, [p, q], kind="crosswalk", width=w))
        self.cw = out
        return out

    def decks(self, bridges):
        """Footbridges and the sidewalks on road decks."""
        g = self.g
        self.deck_doors = []
        for b in bridges:
            P = np.array([p[:3] for p in b["path"]], float)
            lines = []
            half = b["width"] / 2
            N = normals(P[:, :2])
            if b["kind"] in ("footway", "steps"):
                lines.append((P, min(b["width"], 9)))
            elif b.get("walks"):
                for sg, w in ((-1, b["walks"][0]), (1, b["walks"][1])):
                    if min(w) > 1.0:
                        o = half + np.mean(w) / 2
                        lines.append((np.column_stack([P[:, :2] + N * sg * o, P[:, 2]]), float(np.mean(w))))
            for Q, w in lines:
                s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q[:, :2], axis=0).T))])
                # stand on the deck only where it is above the ground; its ends meet the paving
                ends = b.get("ends") or [{}, {}]
                lo, hi = max(ends[0].get("land", 0) - 0.5, 0.0), s[-1] - max(ends[1].get("land", 0) - 0.5, 0.0)
                if any(e.get("closed") for e in ends):
                    self.log(f"  deck {b['id']}: a closed end")
                t = np.linspace(lo, hi, max(int((hi - lo) / 2), 2))
                Q = np.stack([np.interp(t, s, Q[:, c]) for c in range(3)], 1)
                inside = (Q[:, 0] > CLIP[0] + 1) & (Q[:, 0] < CLIP[2] - 1) & (Q[:, 1] > CLIP[1] + 1) & (Q[:, 1] < CLIP[3] - 1)
                Q = Q[inside]
                if len(Q) < 2:
                    continue
                n = self.attach([Q[0, :2], Q[-1, :2]], 9.0, ~self.solid)
                A, B = g.node(Q[0, :2]), g.node(Q[-1, :2])
                g.keep |= {A, B}
                g.edge(A, B, Q[:, :2], kind="path", width=w, z=Q[:, 2].tolist(), fixed=True)
                for a, m, e, q in ((A, n[0], ends[0], Q[1]), (B, n[1], ends[1], Q[-2])):
                    if e.get("kind") == "building":      # it lands on a building: a door there
                        p = g.nodes[a]
                        self.deck_doors.append((p, unit(q[0] - p[0], q[1] - p[1]), a))
                    elif m is not None and not e.get("closed"):
                        self.link(a, m, kind="path", width=min(w, 2.0), fixed=True)
                    else:
                        self.log(f"  deck {b['id']} {b['name']}: no paving at {np.round(g.nodes[a], 1)}")

    def bridge_gaps(self, junction_pts):
        """Join what is still apart: across driveways, aprons and short gaps in the paving; then unmarked crossings at the
        corners of small streets; then drop scraps."""
        g = self.g
        soft = (self.open | self.service) & ~self.solid & ~self.major
        for reach, mask, kind in ((9.0, soft, "path"), (17.0, soft, "path"), (17.0, ~self.solid & self.look_all(), "crosswalk")):
            for _ in range(6):
                P, E, S = g.samples(1.0)
                find = g.components()
                comp = np.array([find(g.edges[k]["a"]) for k in E])
                size = defaultdict(float)
                for c in comp:
                    size[c] += 1
                tree = cKDTree(P)
                pairs = tree.query_pairs(reach, output_type="ndarray")
                pairs = pairs[comp[pairs[:, 0]] != comp[pairs[:, 1]]]
                if not len(pairs):
                    break
                d = np.hypot(*(P[pairs[:, 0]] - P[pairs[:, 1]]).T)
                best = {}
                for o in np.argsort(d):
                    i, j = pairs[o]
                    key = tuple(sorted((comp[i], comp[j])))
                    c = best.setdefault(key, [0, None])
                    if c[1] is not None or c[0] > 250:
                        continue
                    c[0] += 1
                    if kind == "crosswalk":
                        m = (P[i] + P[j]) / 2
                        if min(size[key[0]], size[key[1]]) < 40 or np.hypot(*(junction_pts - m).T).min() > 22 or not self.square(P[i], P[j]):
                            continue
                    if self.los(P[i], P[j], mask):
                        c[1] = (i, j)
                made = 0
                parent = {}
                def f(x):
                    while parent.get(x, x) != x:
                        x = parent[x]
                    return x
                cuts, joins = defaultdict(list), []
                for (ca, cb), (_, hit) in best.items():
                    if hit is None or f(ca) == f(cb):
                        continue
                    parent[f(ca)] = f(cb)
                    i, j = hit
                    ki, kj = (int(E[i]), float(S[i])), (int(E[j]), float(S[j]))
                    cuts[ki[0]].append(ki[1])
                    cuts[kj[0]].append(kj[1])
                    joins.append((ki, kj))
                at = g.split(cuts)
                for ki, kj in joins:
                    a, b = at[ki], at[kj]
                    if a == b:
                        continue
                    if kind == "crosswalk":
                        k = self.link(a, b, kind="crosswalk", width=2.4)
                        if k is not None:
                            self.cw.append(k)
                            g.keep |= {a, b}
                    else:
                        self.link(a, b, kind="path", width=1.8, fixed=True)
                    made += 1
                if not made:
                    break
            if kind == "path":
                self.dead_ends(soft)
        find = g.components()
        size = defaultdict(float)
        for e in g.edges.values():
            size[find(e["a"])] += LineString(e["P"]).length
        big = max(size.values())
        gone = [k for k, e in g.edges.items() if size[find(e["a"])] < min(120, big)]
        lost = sum(LineString(g.edges[k]["P"]).length for k in gone)
        for k in gone:
            del g.edges[k]
        self.cw = [k for k in self.cw if k in g.edges]
        self.log(f"  dropped {len(gone)} scraps of path ({lost:.0f} m); components left: "
                 f"{sorted((round(v) for v in size.values() if v >= min(120, big)), reverse=True)}")

    def look_all(self):
        return np.ones((NY, NX), bool)

    def square(self, p, q):
        """An unmarked crossing goes straight over the road, not along it."""
        m = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        r = min(self.net.roads, key=lambda r: r["line"].distance(m))
        s = r["line"].project(m)
        a, b = r["line"].interpolate(max(s - 1, 0)), r["line"].interpolate(min(s + 1, r["line"].length))
        d, e = unit(b.x - a.x, b.y - a.y), unit(q[0] - p[0], q[1] - p[1])
        return abs(d[0] * e[0] + d[1] * e[1]) < 0.35

    def dead_ends(self, mask):
        """A walk that stops at a driveway carries on to the walk straight ahead."""
        g = self.g
        P, E, S = g.samples()
        tree = cKDTree(P)
        d = g.degree()
        cuts, joins = defaultdict(list), []
        for n, ks in d.items():
            if len(ks) != 1 or g.edges[ks[0]]["kind"] == "crosswalk":
                continue
            e = g.edges[ks[0]]
            Q = e["P"] if e["b"] == n else e["P"][::-1]
            if LineString(Q).length < 3:
                continue
            R, _ = resample(Q, 0.5)
            u = unit(*(R[-1] - R[max(len(R) - 6, 0)]))
            p = R[-1]
            best = None
            for i in tree.query_ball_point(p, 14):
                if E[i] == ks[0]:
                    continue
                v = P[i] - p
                L = math.hypot(*v)
                if L < 0.6 or (v[0] * u[0] + v[1] * u[1]) / L < 0.82:
                    continue
                if best is None or L < best[0]:
                    if self.los(p, P[i], mask):
                        best = (L, i)
            if best:
                i = best[1]
                k = (int(E[i]), float(S[i]))
                cuts[k[0]].append(k[1])
                joins.append((n, k))
        at = g.split(cuts)
        for n, k in joins:
            self.link(n, at[k], kind="path", width=1.8, fixed=True)
        self.log(f"  {len(joins)} walks carried on over driveways and gaps")
