"""Audit the built pedestrian network: how crosswalks, kerbs, sidewalks, campus walks and carriageways join up.

Reads the built outputs only (public/data/ground.json, streets.json, landscape.json), composes the final ground the
way the renderer does (OSM ground cover in list order, then the landscape surfaces on top, then the spec steps and
ramps), and classifies the problems it finds, with coordinates:

  cw_end_unpaved      a crosswalk end with no pedestrian paving within CW_BACK m behind the kerb (what is there instead
                      is in `on`: grass, base ground, road, parking ...)
  cw_end_no_kerb      a crosswalk end with no kerb run near it (the carriageway ends without a curb there)
  cw_end_no_drop      a crosswalk end whose kerb is not dropped (no crosswalk drop over the crosswalk's width)
  cw_end_no_tactile   a dropped crosswalk kerb with no tactile warning pad behind it
  cw_overlap          two crosswalks painted over each other
  cw_skew             a crosswalk more than CW_SKEW degrees off square to the road it crosses
  curb_across_cw      a kerb (generated or a spec `curb` line) crossing a crosswalk's paint with no drop
  walk_end_short      a walk or sidewalk end that stops END_MIN..END_MAX m short of other pedestrian paving
                      (across grass or bare ground)
  walk_end_driveway   a sidewalk end that stops at a driveway / minor road with sidewalk again within DRIVE_MAX m
                      on the far side (the sidewalk should run on across the apron)
  walk_end_road       a walk end that runs into the major carriageway with no crosswalk there (listed, not counted
                      as a fault: many are real, e.g. a path to a bus stop or a mid-block desire line)
  walk_on_road        pedestrian paving painted inside the major carriageway (kerb to kerb)
  road_gap            ground inside the kerbs that is not painted as road (base ground or grass showing through)
  road_sliver         a sliver or notch of non-road ground between carriageway pieces (junction slivers)
  tree_on_walk        a tree trunk (public/data/trees.json x, y) on pedestrian paving (pipeline/tree_trunks.py WALK)
  tree_on_road        a tree trunk on the carriageway (painted road, the kerbed carriageway, a crosswalk) or parking
  tree_on_steps       a tree trunk on a stair or ramp
  tree_at_door        a tree trunk within tree_trunks.DOOR_CLEAR m of an OSM entrance
                      (tree_trunks.py moves these in build_landscape.py; what is left is listed, with `trunk` / `added`)

  uv run python audit_streets.py                 # summary table; JSON list -> data/landscape/_context/audit_streets.json
  uv run python audit_streets.py --json <path>   # write the list elsewhere
  uv run python audit_streets.py --near x y r    # only list items within r m of (x, y)
  uv run python audit_streets.py --list cat,cat  # print those categories' items (or "all")
  uv run python audit_streets.py --data <dir>    # audit another build (e.g. an older public/data)
"""
import argparse
import json
import math
from collections import Counter

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from config import OUT, ROOT, aoi_rect

PED = {"sidewalk", "path", "asphalt", "aggregate", "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "granite",
       "stone", "cobble", "gravel", "dirt", "wood_deck", "steps", "tactile", "paved_area", "concrete", "_steps"}
ROADLIKE = {"road", "parking"}
NATURAL = {"grass", "forest", "scrub", "pitch", "lawn", "planting", "mulch", "flower_bed", "groundcover", "meadow", "turf",
           "rain_garden"}

CW_BACK = 0.9       # paving must be there within this far behind the kerb, at the crosswalk's landing
CW_SKEW = 30.0      # degrees off square to the road
KERB_REACH = 1.5    # a kerb run this close to a crosswalk end belongs to that end
END_MIN, END_MAX = 0.2, 6.0
DRIVE_MAX = 16.0
CAP_MIN, CAP_MAX = 0.8, 6.0
SLIVER_MAX = 8.0    # a non-road notch between carriageway pieces up to this big is a junction sliver (m²)   # a walk end: a boundary edge this long, square to its neighbours


def _unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def _poly(rings):
    try:
        p = Polygon(rings[0], rings[1:])
        return p if p.is_valid else p.buffer(0)
    except Exception:
        return Polygon()


class Ground:
    """The final ground map: the top-most class at any point."""

    def __init__(self, G, L):
        self.geoms, self.cls, self.src = [], [], []
        for f in G["features"]:
            self.geoms.append(_poly(f["rings"]))
            self.cls.append(f["cls"])
            self.src.append("ground")
        for s in L["surfaces"]:
            self.geoms.append(_poly(s["rings"]))
            self.cls.append(s["type"])
            self.src.append(s.get("area", "landscape"))
        for st in L.get("steps", []) + L.get("ramps", []):
            try:
                self.geoms.append(Polygon(st["bottom"] + st["top"][::-1]).buffer(0))
                self.cls.append("_steps")
                self.src.append(st.get("area", "landscape"))
            except Exception:
                pass
        self.tree = shapely.STRtree(self.geoms)

    def top(self, pts):
        """[(cls, index) | ("base", -1)] per point."""
        pts = list(pts)
        if not pts:
            return []
        P = shapely.points(np.array(pts, dtype=float))
        pi, gi = self.tree.query(P, predicate="intersects")
        best = np.full(len(pts), -1)
        for a, b in zip(pi, gi):
            if b > best[a]:
                best[a] = b
        return [(self.cls[b], int(b)) if b >= 0 else ("base", -1) for b in best]

    def layer(self, pred):
        """Union of where the final top class satisfies pred (classes painted in order, later on top)."""
        acc = Polygon()
        run, cur = [], None
        def flush():
            nonlocal acc
            if not run:
                return
            u = unary_union(run)
            acc = acc.union(u) if cur else acc.difference(u)
        for g, c in zip(self.geoms, self.cls):
            if g.is_empty:
                continue
            p = bool(pred(c))
            if p != cur and run:
                flush()
                run = []
            cur = p
            run.append(g)
        flush()
        return shapely.make_valid(acc)


def major_carriage(S):
    polys = [LineString(r["path"]).buffer(r["width"] / 2, cap_style="flat", join_style="round") for r in S["roads"]]
    u = unary_union(polys)
    return u.buffer(3.0, join_style="round").buffer(-3.0, join_style="round")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "data" / "landscape" / "_context" / "audit_streets.json"))
    ap.add_argument("--near", nargs=3, type=float)
    ap.add_argument("--list", default="", help="comma-separated categories to print item by item")
    ap.add_argument("--data", default=str(OUT), help="directory holding ground.json, streets.json, landscape.json")
    args = ap.parse_args()

    import pathlib
    data = pathlib.Path(args.data)
    G = json.loads((data / "ground.json").read_text())
    S = json.loads((data / "streets.json").read_text())
    L = json.loads((data / "landscape.json").read_text())
    clip = box(*aoi_rect(0)).buffer(-3.0)
    try:
        B = json.loads((data / "buildings.json").read_text())["buildings"]
    except FileNotFoundError:
        B = []
    foot = []
    for b in B:
        for part in b.get("parts", []):
            try:
                foot.append(Polygon(part["outer"]).buffer(0))
            except Exception:
                pass
    buildings = unary_union(foot) if foot else Polygon()
    shapely.prepare(buildings)
    spec_areas = [(a["area"], Polygon(a["boundary"]).buffer(0)) for a in L.get("areas", []) if len(a.get("boundary") or []) >= 3]
    ground = Ground(G, L)
    kerbed = major_carriage(S)
    shapely.prepare(kerbed)
    items = []

    def add(cat, x, y, **kw):
        items.append({"cat": cat, "x": round(x, 1), "y": round(y, 1), **kw})

    curbs = []
    for c in S["curbs"]:
        ln = LineString(c["path"])
        curbs.append((ln, c.get("drops", [])))
    curb_tree = shapely.STRtree([c[0] for c in curbs])
    spec_curbs = [LineString(l["path"]) for l in L["lines"] if l["type"] == "curb"]
    spec_curb_area = [l.get("area") for l in L["lines"] if l["type"] == "curb"]

    cws = [{"a": c["a"], "b": c["b"], "w": c["width"], "src": "streets"} for c in S["crosswalks"]]
    cws += [{"a": c["a"], "b": c["b"], "w": c.get("width", 3.0), "src": c.get("area", "landscape")} for c in L["crosswalks"]]
    road_lines = [LineString(r["path"]) for r in S["roads"]]
    road_tree = shapely.STRtree(road_lines)

    # ---- crosswalks
    for k, c in enumerate(cws):
        A, B = np.array(c["a"], float), np.array(c["b"], float)
        line = LineString([A, B])
        c["line"] = line
        c["poly"] = line.buffer(c["w"] / 2, cap_style="flat")
        if not clip.contains(line.centroid):
            continue
        # a crossing of a driveway / service road only (no major carriageway under it): the walk runs on across the
        # apron, with no kerb of its own to drop
        c["minor"] = line.intersection(kerbed).length < 1.0
        for end, other in ((A, B), (B, A)):
            ux, uy = _unit(*(end - other))
            px, py = -uy, ux
            probe = LineString([(end[0] - ux * 4, end[1] - uy * 4), (end[0] + ux * KERB_REACH, end[1] + uy * KERB_REACH)])
            hits = []
            for j in curb_tree.query(probe.buffer(c["w"] / 2)):
                cl, drops = curbs[j]
                x = probe.intersection(cl)
                for g in getattr(x, "geoms", [x]):
                    if g.geom_type == "Point":
                        hits.append((probe.project(g), j, g))
            meta = {"cw": k, "src": c["src"], "end": [round(end[0], 2), round(end[1], 2)]}
            if hits:
                hits.sort(key=lambda h: -h[0])      # the outermost kerb crossing (the one at the sidewalk)
                _, j, g = hits[0]
                kx, ky = g.x, g.y
            else:
                kx, ky = end[0] - ux * 0.3, end[1] - uy * 0.3
            # landing: pedestrian paving behind the kerb over the middle of the crosswalk's width
            samples = [(kx + ux * d + px * o, ky + uy * d + py * o) for d in (0.35, CW_BACK) for o in (-c["w"] / 4, 0, c["w"] / 4)]
            tops = ground.top(samples)
            ok = sum(t[0] in PED for t in tops)
            if ok < 3:
                on = Counter(t[0] for t in tops if t[0] not in PED).most_common(1)[0][0]
                add("cw_end_unpaved", end[0], end[1], on=on, **meta)
            if not hits:
                if not c["minor"]:
                    add("cw_end_no_kerb", end[0], end[1], **meta)
                continue
            cl, drops = curbs[j]
            s = cl.project(g)
            # the crosswalk's footprint along the kerb
            span = cl.intersection(c["poly"].buffer(0.05))
            s_lo, s_hi = s, s
            for seg in getattr(span, "geoms", [span]):
                if seg.geom_type == "LineString" and seg.distance(g) < 0.5:
                    ss = [cl.project(Point(p)) for p in seg.coords]
                    s_lo, s_hi = min(ss), max(ss)
            dr = [d for d in drops if d[0] - 0.3 <= s <= d[1] + 0.3]
            if not dr:
                add("cw_end_no_drop", end[0], end[1], kerb=[round(kx, 2), round(ky, 2)], **meta)
                continue
            if dr[0][2] != "crosswalk":
                add("cw_end_no_drop", end[0], end[1], kerb=[round(kx, 2), round(ky, 2)], kind=dr[0][2], **meta)
                continue
            # the pad behind the drop (looked for all round the kerb point: a crosswalk can land on a corner obliquely)
            back = [(kx + i * 0.35, ky + j * 0.35) for i in range(-4, 5) for j in range(-4, 5) if i * i + j * j <= 16]
            if not any(t[0] == "tactile" for t in ground.top(back)):
                add("cw_end_no_tactile", end[0], end[1], kerb=[round(kx, 2), round(ky, 2)], **meta)
        # skew to the road it crosses
        mid = line.interpolate(0.5, normalized=True)
        best = None
        for j in road_tree.query(mid.buffer(15)):
            d = road_lines[j].distance(mid)
            if d < S["roads"][j]["width"] / 2 + 0.5 and (best is None or d < best[0]):
                best = (d, j)
        if best is not None and not c["minor"]:
            rl = road_lines[best[1]]
            s = rl.project(mid)
            p, q = rl.interpolate(max(s - 2, 0)), rl.interpolate(min(s + 2, rl.length))
            rx, ry = _unit(q.x - p.x, q.y - p.y)
            ux, uy = _unit(*(B - A))
            skew = math.degrees(math.asin(min(1.0, abs(rx * ux + ry * uy))))
            if skew > CW_SKEW:
                add("cw_skew", mid.x, mid.y, cw=k, src=c["src"], skew=round(skew, 1), road=S["roads"][best[1]]["name"])
    cw_live = [c for c in cws if "poly" in c]
    cwt = shapely.STRtree([c["poly"] for c in cw_live])
    for i, c in enumerate(cw_live):
        for j in cwt.query(c["poly"]):
            if j <= i:
                continue
            a = c["poly"].intersection(cw_live[j]["poly"]).area
            if a > 1.0:
                m = c["poly"].intersection(cw_live[j]["poly"]).centroid
                add("cw_overlap", m.x, m.y, area=round(a, 1), cws=[i, int(j)])
    # kerbs across crosswalk paint without a drop (between the two ends: median islands, spec curbs)
    for k, c in enumerate(cw_live):
        inner = c["line"]
        if inner.length < 2:
            continue
        core = shapely.ops.substring(inner, 0.6, inner.length - 0.6).buffer(c["w"] / 2 - 0.2, cap_style="flat")
        for j in curb_tree.query(core):
            cl, drops = curbs[j]
            x = cl.intersection(core)
            for seg in getattr(x, "geoms", [x]):
                if seg.is_empty or seg.length < 0.3:
                    continue
                s = cl.project(seg.interpolate(0.5, normalized=True))
                if not any(d[0] <= s <= d[1] for d in drops):
                    m = seg.interpolate(0.5, normalized=True)
                    add("curb_across_cw", m.x, m.y, cw=k, src="streets", length=round(seg.length, 1))
        for sc, area in zip(spec_curbs, spec_curb_area):
            x = sc.intersection(core)
            if not x.is_empty and x.length > 0.3:
                m = x.centroid
                add("curb_across_cw", m.x, m.y, cw=k, src=area, length=round(x.length, 1))

    # ---- walk ends
    ped = ground.layer(lambda c: c in PED)
    road = ground.layer(lambda c: c in ROADLIKE)
    cw_union = unary_union([c["poly"] for c in cw_live]).buffer(0.5)
    shapely.prepare(ped)
    for poly in getattr(ped, "geoms", [ped]):
        if poly.geom_type != "Polygon" or poly.area < 1.0:
            continue
        poly = orient(poly.simplify(0.05), 1.0)
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)[:-1]
            n = len(c)
            if n < 4:
                continue
            for i in range(n):
                p0, p1, p2, p3 = c[i - 1], c[i], c[(i + 1) % n], c[(i + 2) % n]
                ex, ey = p2[0] - p1[0], p2[1] - p1[1]
                el = math.hypot(ex, ey)
                if not CAP_MIN <= el <= CAP_MAX:
                    continue
                ax, ay = p1[0] - p0[0], p1[1] - p0[1]
                bx, by = p3[0] - p2[0], p3[1] - p2[1]
                la, lb = math.hypot(ax, ay), math.hypot(bx, by)
                if la < 1.2 or lb < 1.2 or (ax * bx + ay * by) / (la * lb) > -0.9:
                    continue   # a strip's end: two long, parallel sides running back from it
                ux, uy = ex / el, ey / el
                # square, convex corners at both ends (interior on the left of a CCW-oriented ring)
                ca = (ax * ux + ay * uy) / math.hypot(ax, ay)
                cb = (bx * ux + by * uy) / math.hypot(bx, by)
                left_a = ax * uy - ay * ux   # cross(a, e) > 0 -> left turn
                left_b = ux * by - uy * bx
                if abs(ca) > 0.45 or abs(cb) > 0.45 or left_a <= 0 or left_b <= 0:
                    continue
                ox, oy = uy, -ux   # outward (right of the edge)
                mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
                if not clip.contains(Point(mx, my)):
                    continue
                if cw_union.contains(Point(mx + ox * 0.3, my + oy * 0.3)):
                    continue   # a walk that ends at a crosswalk's landing is joined
                if kerbed.distance(Point(mx + ox * 0.3, my + oy * 0.3)) < 0.5:
                    add("walk_end_road", mx, my, edge=round(el, 1))   # runs into the carriageway, no crosswalk
                    continue
                rays = [(mx + ux * o + ox * 0.02, my + uy * o + oy * 0.02) for o in (-el / 3, 0, el / 3)]
                hits = []
                for rx, ry in rays:
                    ray = LineString([(rx, ry), (rx + ox * DRIVE_MAX, ry + oy * DRIVE_MAX)])
                    hit = ray.intersection(ped)
                    hits.append(None if hit.is_empty else min(Point(rx, ry).distance(g) for g in getattr(hit, "geoms", [hit])))
                found = [h for h in hits if h is not None]
                if not found or min(found) < END_MIN:
                    continue   # open ground ahead, or already touching paving over part of the end
                d = min(found)
                if buildings.intersects(LineString([(mx, my), (mx + ox * (d + 0.1), my + oy * (d + 0.1))])):
                    continue   # it ends at a building (a door), with paving round the other side
                # what lies between
                ts = [mx + ox * (0.1 + t * max(d - 0.2, 0)) for t in (0.1, 0.3, 0.5, 0.7, 0.9)]
                tys = [my + oy * (0.1 + t * max(d - 0.2, 0)) for t in (0.1, 0.3, 0.5, 0.7, 0.9)]
                between = [t[0] for t in ground.top(zip(ts, tys))]
                on_major = any(kerbed.contains(Point(x, y)) for x, y in zip(ts, tys))
                meta = {"gap": round(d, 2), "between": sorted(set(between)), "edge": round(el, 1)}
                owner = [a for a, g in spec_areas if g.contains(Point(mx, my))]
                if owner:
                    meta["spec"] = owner[0]   # inside a hand-landscaped area: its spec owns the paving there
                if d < END_MIN:
                    continue
                if on_major:
                    continue   # paving across the street
                if any(b in ROADLIKE for b in between):
                    if d <= DRIVE_MAX:
                        add("walk_end_driveway", mx, my, **meta)
                    continue
                if d <= END_MAX:
                    add("walk_end_short", mx, my, **meta)

    # ---- paving on the carriageway, and gaps in it
    inner = kerbed.buffer(-0.25).intersection(clip)
    over = ped.intersection(inner)
    for g in getattr(over, "geoms", [over]):
        if g.geom_type != "Polygon" or g.area < 0.5:
            continue
        g2 = g.buffer(-0.15)
        if g2.is_empty:
            continue
        rp = g.representative_point()
        cls, idx = ground.top([(rp.x, rp.y)])[0]
        if cls == "asphalt" and ground.src[idx] != "ground":
            continue   # a spec's asphalt in the roadway (a bus bay, a patch): road, not a walk
        add("walk_on_road", rp.x, rp.y, area=round(g.area, 1), cls=cls, src=ground.src[idx] if idx >= 0 else "")
    cw_paint = unary_union([c["poly"] for c in cw_live])
    hole = inner.difference(road).difference(cw_paint).difference(ped)
    for g in getattr(hole, "geoms", [hole]):
        if g.geom_type != "Polygon" or g.area < 0.5 or g.buffer(-0.2).is_empty:
            continue
        rp = g.representative_point()
        cls, idx = ground.top([(rp.x, rp.y)])[0]
        add("road_gap", rp.x, rp.y, area=round(g.area, 1), on=cls, src=ground.src[idx] if idx >= 0 else "")
    carriageway = ground.layer(lambda c: c == "road")
    notch = carriageway.buffer(1.0, join_style="mitre").buffer(-1.0, join_style="mitre").difference(road).difference(ped)
    notch = notch.difference(kerbed.buffer(-0.25)).intersection(clip)   # inside the kerbs counted above
    for g in getattr(notch, "geoms", [notch]):
        if g.geom_type != "Polygon" or not 0.3 <= g.area <= SLIVER_MAX or g.buffer(-0.1).is_empty:
            continue   # (bigger ones are islands and medians)
        rp = g.representative_point()
        cls, idx = ground.top([(rp.x, rp.y)])[0]
        if cls in PED:
            continue
        add("road_sliver", rp.x, rp.y, area=round(g.area, 1), on=cls)

    # ---- tree trunks in the way
    import tree_trunks
    try:
        trees = json.loads((data / "trees.json").read_text())["trees"]
    except FileNotFoundError:
        trees = []
    site = tree_trunks.Site(G, L, S, buildings)
    for t, c in zip(trees, site.top([(t["x"], t["y"]) for t in trees])):
        why = site.blocked(t["x"], t["y"], c)
        if why and t.get("trunk") != "grate" and clip.contains(Point(t["x"], t["y"])):
            meta = {"id": t["id"], "on": c}
            for k in ("added", "edited", "trunk"):
                if t.get(k):
                    meta[k] = t[k]
            add(f"tree_{'at' if why == 'door' else 'on'}_{why}", t["x"], t["y"], **meta)

    if args.near:
        x0, y0, r = args.near
        items = [it for it in items if math.hypot(it["x"] - x0, it["y"] - y0) <= r]
    counts = Counter(it["cat"] for it in items)
    order = ["cw_end_unpaved", "cw_end_no_kerb", "cw_end_no_drop", "cw_end_no_tactile", "cw_overlap", "cw_skew",
             "curb_across_cw", "walk_end_short", "walk_end_driveway", "walk_end_road", "walk_on_road", "road_gap", "road_sliver",
             "tree_on_walk", "tree_on_road", "tree_on_steps", "tree_at_door"]
    print(f"{'category':22s} count")
    for k in order:
        print(f"{k:22s} {counts.get(k, 0):5d}")
    in_spec = Counter(it["cat"] for it in items if it.get("spec"))
    if in_spec:
        print("  of which inside hand-landscaped areas: " + ", ".join(f"{k} {v}" for k, v in sorted(in_spec.items())))
    print(f"crosswalks audited: {len(cw_live)} ({sum(c['src'] == 'streets' for c in cw_live)} generated)")
    want = [w for w in args.list.split(",") if w]
    for it in items:
        if it["cat"] in want or "all" in want:
            print(json.dumps(it))
    out = args.json
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out).write_text(json.dumps(items, indent=1))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
