"""Activity spots for the NPCs (called by build_npc_nav.py; docs/NPC.md): doors, seats, bus stops, lawns, courts, places to
stand and chat, and the ends of the walks at the edge of the map. Seat positions repeat the geometry of
src/landscape/objects.ts (bench, chair, cafe_set, picnic_table, bus_shelter); one spot per seat, `ref` = the object.
"""
import math
from collections import defaultdict

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon

from npc_lanes import CLIP, resample, unit
from npc_walks import RES, ij, xy

SEAT = 0.46            # bench and chair seats (m over the ground)
# where people stay outdoors on the grass: campus and the parks around it, not the front lawns of houses
LAWNS = [(-170, -430, 420, 90), (-730, -260, -440, 160), (-560, -330, -420, -250), (-150, -560, 260, -440), (-60, -700, 420, -560)]


def parked_boxes(p):
    f = {n: i for i, n in enumerate(p["fields"])}
    out = []
    for s in p["stalls"]:
        if s[f["z"]] is not None and s[f["z"]] > 100 or s[f["type"]] is None or s[f["x"]] is None:
            continue
        t = p["types"][s[f["type"]]] if s[f["type"]] < len(p["types"]) else None
        if not t:
            continue
        x, y, h = s[f["x"]], s[f["y"]], math.radians(s[f["heading"]])
        fx, fy, rx, ry = math.sin(h), math.cos(h), math.cos(h), -math.sin(h)
        a, b = t["length"] / 2, t["width"] / 2
        out.append(Polygon([(x + fx * i * a + rx * j * b, y + fy * i * a + ry * j * b) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]))
    return out


def local(o, right, fwd):
    h = math.radians(o.get("heading", 0))
    return o["x"] + right * math.cos(h) + fwd * math.sin(h), o["y"] - right * math.sin(h) + fwd * math.cos(h)


def head(deg):
    return math.radians(deg) % (2 * math.pi)


def hash01(*a):
    h = 2166136261
    for v in a:
        for b in str(v).encode():
            h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 2246822519) & 0xFFFFFFFF
    return ((h ^ (h >> 13)) & 0xFFFFFFFF) / 4294967296


def build(W, osm, data, parts, lanes, terrain, net):
    want = []      # spots with the point the walker goes to: {kind, at, heading, z, capacity, ref, from (where to join the graph)}
    L = data["landscape"]
    def seat(kind, o, p, heading, ref, z=SEAT, front=0.75):
        h = heading % (2 * math.pi)
        want.append({"kind": kind, "at": p, "heading": h, "z": z, "capacity": 1, "ref": ref, "from": (p[0] + math.sin(h) * front, p[1] + math.cos(h) * front)})
    covered = {o["id"] for o in L["objects"]}
    for o in L["objects"]:
        t, H = o["type"], math.radians(o.get("heading", 0))
        if t in ("bench", "bench_backless"):
            for r in (-0.45, 0.45):
                seat("bench", o, local(o, r, 0.03), H, o["id"])
        elif t == "chair":
            seat("cafe", o, local(o, 0, 0.0), H, o["id"], front=0.6)
        elif t == "cafe_set":
            n = round(o.get("count", 4))
            for i in range(n):
                a = i / n * 2 * math.pi
                p = local(o, math.sin(a) * 0.72, -math.cos(a) * 0.72)
                h = H - a
                want.append({"kind": "cafe", "at": p, "heading": h % (2 * math.pi), "z": SEAT, "capacity": 1, "ref": o["id"],
                             "from": (p[0] - math.sin(h) * 0.7, p[1] - math.cos(h) * 0.7)})   # behind the chair
        elif t == "picnic_table":
            for s in (-1, 1):
                for r in (-0.45, 0.45):
                    p = local(o, r, -s * 0.62)
                    h = H if s > 0 else H + math.pi
                    want.append({"kind": "cafe", "at": p, "heading": h % (2 * math.pi), "z": 0.47, "capacity": 1, "ref": o["id"],
                                 "from": (p[0] - math.sin(h) * 0.7, p[1] - math.cos(h) * 0.7)})
        elif t == "bus_shelter":
            w, d = (o.get("size") or [3.6, 1.6, 2.5])[:2]
            for r in (-0.2 - w * 0.17, -0.2 + w * 0.17):
                seat("busstop", o, local(o, r, -(d / 2 - 0.25)), H, o["id"], z=0.49, front=1.1)
            want.append({"kind": "busstop", "at": local(o, 0, d / 2 + 0.5), "heading": H, "capacity": 5, "ref": o["id"], "from": None})
        elif t == "bus_stop_pole":
            want.append({"kind": "busstop", "at": None, "pole": (o["x"], o["y"]), "heading": 0.0, "capacity": 5, "ref": o["id"], "from": None})
    stops(W, want, lanes, osm, data)
    doors(W, want, osm, data, parts, terrain)
    courts(W, want, L)
    lawns(W, want, terrain, L)
    stands(W, want)
    # onto the graph
    for s in want:
        s["from"] = s["from"] or s["at"]
    soft = W.open & ~W.small
    at = W.attach([s["from"] for s in want], 26.0, soft)
    miss = [k for k, n in enumerate(at) if n is None]
    if miss:
        for k, n in zip(miss, W.attach([want[k]["from"] for k in miss], 26.0, W.open)):
            at[k] = n
    lost = defaultdict(list)
    spots = []
    for p, d, n in W.deck_doors:
        spots.append({"kind": "door", "at": [round(p[0], 2), round(p[1], 2)], "heading": round(math.atan2(d[0], d[1]) % (2 * math.pi), 3), "node": n,
                      "capacity": 3})
    for s, n in zip(want, at):
        if n is None:
            lost[s["kind"]].append(tuple(round(v, 1) for v in s["at"]))
            continue
        far = math.dist(W.g.nodes[n], s["at"])
        if far > 5 and s["kind"] in ("bench", "cafe", "door", "busstop"):   # its own little path, so walkers route to it
            m = W.g.node(s["from"])
            W.link(m, n, kind="path", width=1.2, fixed=True)
            n = m
        W.g.keep.add(n)
        o = {"kind": s["kind"], "at": [round(s["at"][0], 2), round(s["at"][1], 2)], "heading": round(s["heading"] % (2 * math.pi), 3), "node": n,
             "capacity": s["capacity"]}
        if s.get("z") is not None:
            o["z"] = s["z"]
        if s.get("ref"):
            o["ref"] = s["ref"]
        spots.append(o)
    d = W.g.degree()
    for n, ks in d.items():
        x, y = W.g.nodes[n]
        if len(ks) == 1 and min(x - CLIP[0], CLIP[2] - x, y - CLIP[1], CLIP[3] - y) < 4:
            dx, dy = min((x - CLIP[0], (1, 0)), (CLIP[2] - x, (-1, 0)), (y - CLIP[1], (0, 1)), (CLIP[3] - y, (0, -1)))[1]
            spots.append({"kind": "edge", "at": [round(x, 2), round(y, 2)], "heading": round(math.atan2(dx, dy) % (2 * math.pi), 3), "node": n, "capacity": 4})
            W.g.keep.add(n)
    count = defaultdict(int)
    for s in spots:
        count[s["kind"]] += 1
    W.log(f"  spots {dict(count)}")
    for k, v in lost.items():
        W.log(f"  no way to {len(v)} {k} spots: {v[:14]}")
    return spots


def stops(W, want, lanes, osm, data):
    """Bus stops: where the bus stops on its lane, and where people wait: on the paving beside the pole, facing the road."""
    lines = [(l, LineString(l["pts"])) for l in lanes]
    mine = route_stops(W, want, lines, data.get("buses"))
    poles = [(s, s["pole"]) for s in want if s.get("pole")] + [(s, s["at"]) for s in want if s["kind"] == "busstop" and s["at"] and s["capacity"] > 1 and s not in mine]
    have = [p for _, p in poles] + [s["at"] for s in mine]
    for n in osm.nodes.values():
        t = n.get("tags", {})
        p = osm.xy(n["id"])
        if (t.get("highway") == "bus_stop" or t.get("public_transport") == "platform") and p and all(math.dist(p, q) > 25 for q in have) \
                and CLIP[0] < p[0] < CLIP[2] and CLIP[1] < p[1] < CLIP[3]:
            s = {"kind": "busstop", "at": None, "pole": p, "heading": 0.0, "capacity": 4, "ref": f"node/{n['id']}", "from": None}
            want.append(s)
            poles.append((s, p))
            have.append(p)
    for s, p in poles:
        P = Point(p)
        best = None
        for l, g in lines:
            d = g.distance(P)
            if d > 11:
                continue
            u = g.project(P)
            a, b = g.interpolate(max(u - 1, 0)), g.interpolate(min(u + 1, g.length))
            dx, dy = unit(b.x - a.x, b.y - a.y)
            q = g.interpolate(u)
            if (p[0] - q.x) * dy - (p[1] - q.y) * dx < 0.5:      # the stop is on its right
                continue
            if best is None or d < best[0]:
                best = (d, l, u, (q.x, q.y), g.length)
        if best is None:
            if s["at"] is None:
                s["drop"] = True
            continue
        _, l, u, q, length = best
        l.setdefault("stops", [])
        u = min(max(u, 6.0), length - 2.0)
        if all(abs(u - v) > 20 for v in l["stops"]):
            l["stops"].append(u)
        out = unit(p[0] - q[0], p[1] - q[1])
        s["heading"] = math.atan2(-out[0], -out[1])
        if s["at"] is None:
            for back in (0.9, 0.5, 1.4, 0.2, 2.0):
                w = (p[0] + out[0] * back - out[1] * 0.9, p[1] + out[1] * back + out[0] * 0.9)
                if W.look(W.open & ~W.small, *w):
                    s["at"] = w
                    break
            else:
                s["at"] = p
    want[:] = [s for s in want if not s.get("drop")]


BUS, DOOR = 12.2, 1.24     # length of a route's bus, middle of its front door behind the front bumper (src/npc/cars/places.ts)


def route_stops(W, want, lines, buses):
    """Where people wait for the buses of public/data/bus_routes.json: in a loose line along the kerb, from where the front
    door comes to stand (as src/npc/cars/busPlan.ts puts it) back along the bus, off the middle of the walk, facing the
    street. It takes the place of the standing room at any pole or shelter of the same stop; the shelter's seats stay."""
    out = []
    for q in (buses or {}).get("stops", []):
        roads = {r for p in buses["paths"].values() if q["id"] in p["stops"] for r in p["streets"]}
        best = None
        for behind in (14, 26):          # the second time round: a pole in front of a street's first metres at the map's corner
            for l, g in lines if best is None else ():
                if l["road"] not in roads:
                    continue
                u = g.project(Point(q["at"]))
                a, b, c = g.interpolate(max(u - 1, 0)), g.interpolate(min(u + 1, g.length)), g.interpolate(u)
                dx, dy = unit(b.x - a.x, b.y - a.y)
                ex, ey = q["at"][0] - c.x, q["at"][1] - c.y
                right, ahead = ex * dy - ey * dx, ex * dx + ey * dy
                if 1 <= right < 15 and -behind < ahead < 26 and (best is None or right < best[0]):
                    best = (right, l, g, u, c)
        if best is None:
            continue
        _, l, g, u, _ = best
        front = min(g.length - 1.5, max(min(BUS + 1.5, g.length - 1.5), u + 2))
        place = None
        for back in (0.75, 1.0, 1.3, 1.7, 2.2):          # behind the kerb: as near as there is room for a line
            row = []
            for k in range(6):
                s = max(front - DOOR - 0.85 * k, 0.0)
                a, b, c = g.interpolate(max(s - 0.5, 0)), g.interpolate(min(s + 0.5, g.length)), g.interpolate(s)
                dx, dy = unit(b.x - a.x, b.y - a.y)
                kerb = next((o for o in np.arange(1.3, 9.0, 0.1) if W.look(W.open, c.x + dy * o, c.y - dx * o) and W.look(W.open, c.x + dy * (o + 0.3), c.y - dx * (o + 0.3))), None)
                p = None if kerb is None else (c.x + dy * (kerb + back), c.y - dx * (kerb + back))
                if p is None or not W.look(W.open & ~W.small, *p) or W.look(W.full, *p) < 0.3:
                    break
                row.append((p, math.atan2(-dy, dx)))
            if place is None or len(row) > len(place):
                place = row
            if len(row) >= 5:
                break
        if not place:
            W.log(f"  no room to wait at stop {q['id']} {q['name']}")
            continue
        at, h = place[0]
        want[:] = [s for s in want if not (s["kind"] == "busstop" and s["capacity"] > 1 and math.dist(s.get("pole") or s["at"], at) < 30 and side(s.get("pole") or s["at"], at, h))]
        s = {"kind": "busstop", "at": at, "heading": h, "capacity": len(place), "ref": f"stop/{q['id']}", "from": None}
        want.append(s)
        out.append(s)
        l.setdefault("stops", [])
        if all(abs(front - v) > 20 for v in l["stops"]):
            l["stops"].append(front)
    W.log(f"  waiting places at {len(out)} of {len((buses or {}).get('stops', []))} route stops")
    return out


def side(p, at, h):
    """on the same pavement: no further than 9 m off the line of people"""
    return abs((p[0] - at[0]) * math.sin(h) + (p[1] - at[1]) * math.cos(h)) < 9


def door_clusters(T, terrain, gap=0.35):
    """Door-sized groups of near-vertical triangles that reach down to the ground: [(centre, width, height, outward normal)]"""
    c = T.mean(1)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    a = np.linalg.norm(n, axis=1)
    ok = (a > 1e-6)
    g = terrain.at(c[:, 0], c[:, 1])
    ok &= (T[:, :, 2].min(1) < g + 3.2) & (T[:, :, 2].max(1) > g - 1.5)
    T, n, a = T[ok], n[ok], a[ok]
    if not len(T):
        return []
    V = T.reshape(-1, 3)
    tree = cKDTree(np.column_stack([V[:, :2], V[:, 2] * 0.3]))
    parent = list(range(len(T)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, j in tree.query_pairs(gap, output_type="ndarray"):
        parent[find(i // 3)] = find(j // 3)
    groups = defaultdict(list)
    for k in range(len(T)):
        groups[find(k)].append(k)
    out = []
    for ks in groups.values():
        Q = T[ks].reshape(-1, 3)
        lo, hi = Q.min(0), Q.max(0)
        h = hi[2] - lo[2]
        horiz = np.abs(n[ks][:, 2]) < 0.3 * a[ks]
        if not horiz.any():
            continue
        P = Q[:, :2]
        m = P.mean(0)
        u, s, vt = np.linalg.svd(P - m, full_matrices=False)
        ax = vt[0]
        pr = (P - m) @ ax
        w = pr.max() - pr.min()
        out.append((m + ax * (pr.max() + pr.min()) / 2, w, h, lo[2], np.array([ax[1], -ax[0]])))
    return out


def out_of(W, p, n, reach=6.0):
    """From a point on a wall, the first standing place along +n or -n: (point, direction, how far), or None"""
    best = None
    full = W.full
    for sg in (1, -1):
        for d in np.arange(0.2, reach, 0.2):
            q = (p[0] + n[0] * sg * d, p[1] + n[1] * sg * d)
            if not (CLIP[0] < q[0] < CLIP[2] and CLIP[1] < q[1] < CLIP[3]):
                break
            if W.look(W.open, *q) and W.look(full, *q) > 0.4 and not W.look(W.footprint, *q):
                if best is None or d < best[2]:
                    best = (q, (n[0] * sg, n[1] * sg), d)
                break
            if W.look(W.open, *q) and W.look(full, *q) > 0.4 and best is None and d > 0.8:
                best = (q, (n[0] * sg, n[1] * sg), d + 3)      # under an arcade or a canopy
                break
    return best


def doors(W, want, osm, data, parts, terrain):
    """Real entrances: OSM entrance nodes, the heroes' modelled doors, and where the walks end at a wall."""
    got = []          # (x, y, building)
    B = data["buildings"]
    polys = []
    for b in B:
        for p in b["parts"]:
            if len(p["outer"]) > 2:
                polys.append((b, Polygon(p["outer"]).buffer(0)))
    import shapely
    tree = shapely.STRtree([g for _, g in polys])
    def building(p, reach):
        ks = tree.query(Point(p).buffer(reach), predicate="intersects")
        if not len(ks):
            return None
        return polys[min(ks, key=lambda k: polys[k][1].distance(Point(p)))][0]
    def add(q, d, b, cap, gap=5.0):
        if any(math.dist(q, g[:2]) < gap for g in got):
            return False
        got.append((q[0], q[1], b["id"] if b else ""))
        want.append({"kind": "door", "at": q, "heading": math.atan2(d[0], d[1]), "capacity": cap, "ref": b["id"] if b else None, "from": None})
        return True
    n_osm = n_model = n_glass = n_walk = 0
    for n in osm.nodes.values():
        t = n.get("tags", {})
        e = t.get("entrance")
        p = osm.xy(n["id"])
        if e in (None, "no", "service", "emergency", "staircase") or not p or not (CLIP[0] < p[0] < CLIP[2] and CLIP[1] < p[1] < CLIP[3]):
            continue
        b = building(p, 4.0)
        best = None
        for k in range(16):    # the clearest way out
            a = k * math.pi / 8
            r = out_of(W, p, (math.sin(a), math.cos(a)), 5.0)
            if r and (best is None or r[2] < best[2] - 0.05):
                best = r
        if best:
            n_osm += add(best[0], best[1], b, 6 if e == "main" else 3)
        else:
            W.log(f"  OSM entrance {n['id']} at {p[0]:.0f}, {p[1]:.0f}: no ground in front of it")
    heroes = {b["id"]: b for b in B if b.get("model")}
    glass = defaultdict(list)
    for slug, oid, kind, T in parts:
        b = heroes[oid]
        for c, w, h, z, nrm in door_clusters(T, terrain):
            if kind == "door" and 0.6 < w < 5 and h > 1.6:
                r = out_of(W, c, nrm, 4.0)
                if r and abs(float(terrain.at(*r[0])) - z) < 1.2:
                    n_model += add(r[0], r[1], b, 3)
            elif kind == "glass" and 0.8 < w < 7 and h > 1.9:
                r = out_of(W, c, nrm, 3.0)
                if r and abs(float(terrain.at(*r[0])) - z) < 0.5:
                    glass[oid].append((r, w, b))
    # the walks lead to doors
    d = W.g.degree()
    for n, ks in d.items():
        if len(ks) != 1 or W.g.edges[ks[0]]["kind"] == "crosswalk":
            continue
        p = W.g.nodes[n]
        b = building(p, 3.0)
        if b is None or min(p[0] - CLIP[0], CLIP[2] - p[0], p[1] - CLIP[1], CLIP[3] - p[1]) < 3:
            continue
        e = W.g.edges[ks[0]]
        Q = e["P"] if e["a"] == n else e["P"][::-1]
        v = unit(*(np.asarray(Q[min(1, len(Q) - 1)]) - np.asarray(p)))
        n_walk += add(p, v, b, 3, 7.0)
    # a hero nobody can enter yet: the ground-floor glazing nearest the paths
    Gp, _, _ = W.g.samples(2.0)
    kd = cKDTree(Gp)
    entered = {g[2] for g in got}
    for oid, c in glass.items():
        if oid in entered:
            continue
        c.sort(key=lambda r: kd.query(r[0][0])[0] - min(r[1], 3))
        for r, w, b in c[:2]:
            n_glass += add(r[0], r[1], b, 3, 9.0)
    W.log(f"  doors: {n_osm} from OSM, {n_model} modelled, {n_walk} where walks end, {n_glass} by ground-floor glass; "
          f"{len(set(heroes) - {g[2] for g in got})} heroes without one: {sorted(heroes[i].get('hero', {}).get('slug', i) for i in set(heroes) - {g[2] for g in got})}")


def courts(W, want, L):
    for l in L["lines"]:
        if l["type"] != "tennis_net":
            continue
        (x0, y0), (x1, y1) = l["path"][0], l["path"][-1]
        d = unit(x1 - x0, y1 - y0)
        n = (-d[1], d[0])
        m = ((x0 + x1) / 2, (y0 + y1) / 2)
        for sg in (1, -1):
            p = (m[0] + n[0] * sg * 11.2, m[1] + n[1] * sg * 11.2)
            want.append({"kind": "court", "at": p, "heading": math.atan2(-n[0] * sg, -n[1] * sg), "capacity": 2, "ref": l["id"], "from": None})
    for s in L["surfaces"]:
        if s["type"] == "turf" and len(s["rings"][0]) > 2:
            P = Polygon(s["rings"][0])
            if P.area < 3000:
                continue
            x0, y0, x1, y1 = P.bounds
            for i, x in enumerate(np.arange(x0 + 6, x1, 13)):
                for j, y in enumerate(np.arange(y0 + 6, y1, 13)):
                    q = (x + 5 * (hash01(i, j, "x") - 0.5), y + 5 * (hash01(i, j, "y") - 0.5))
                    if P.buffer(-4).contains(Point(q)):
                        want.append({"kind": "court", "at": q, "heading": hash01(i, j) * 2 * math.pi, "capacity": 2, "ref": s["id"], "from": None})


def lawns(W, want, terrain, L):
    clear = ndimage.distance_transform_edt(W.lawn & ~W.small) * RES
    taken = [s["at"] for s in want if s["at"]]
    n = 0
    for k, (x0, y0, x1, y1) in enumerate(LAWNS):
        for i, x in enumerate(np.arange(x0 + 4, x1, 9.0)):
            for j, y in enumerate(np.arange(y0 + 4, y1, 9.0)):
                p = (x + 6 * (hash01(k, i, j, "x") - 0.5), y + 6 * (hash01(k, i, j, "y") - 0.5))
                if W.look(clear, *p) < 2.0 or W.look(W.footprint, *p) or W.cls[ij(*p)[1], ij(*p)[0]] in [W.code.get(c, -1) for c in ("turf", "sports", "track", "pitch")]:
                    continue
                z = terrain.at([p[0] - 1.5, p[0] + 1.5, p[0], p[0]], [p[1], p[1], p[1] - 1.5, p[1] + 1.5])
                slope = math.hypot(z[1] - z[0], z[3] - z[2]) / 3
                if slope > 0.22:
                    continue
                h = math.atan2(-(z[1] - z[0]), -(z[3] - z[2])) if slope > 0.05 else hash01(k, i, j) * 2 * math.pi   # look down the hill
                want.append({"kind": "lawn", "at": p, "heading": h, "capacity": 3, "from": None})
                n += 1


def stands(W, want):
    """Beside wide walks and plazas, out of the way of those walking: a small group facing each other."""
    taken = []
    for k, e in sorted(W.g.edges.items()):
        if e["kind"] == "crosswalk" or e.get("z") is not None:
            continue
        P, t = resample(e["P"], 1.0)
        for i in range(3, len(P) - 3, 9):
            d = float(W.look(W.paved, *P[i]))
            if d < 1.7:
                continue
            u = unit(*(P[i + 1] - P[i - 1]))
            sg = 1 if hash01(k, i) < 0.5 else -1
            o = d - 0.75
            p = (P[i][0] + u[1] * sg * o, P[i][1] - u[0] * sg * o)
            if W.look(W.paved, *p) < 0.55 or W.look(W.steps, *p) or any(math.dist(p, q) < 11 for q in taken):
                continue
            taken.append(p)
            want.append({"kind": "stand", "at": p, "heading": math.atan2(-u[1] * sg, u[0] * sg) % (2 * math.pi), "capacity": 3 if o < 2 else 4, "from": None})
