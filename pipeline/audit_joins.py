"""Audit how walks meet each other and their crossings, end to end: what audit_streets.py (kerbs, tactile pads, gaps) does
not see. Reads the built files only and takes about a minute.

  offset       a walk that goes on sideways of where it stopped: the paving beyond its square end is a strip of its own
               whose middle lies OFFSET m or more to one side
  half_end     a square end with paving beyond only part of it (HALF of the end's width or less)
  dead_end     a square end on open ground with other paving in reach (REACH m) ahead of it or beside it
  cw_short     a painted crosswalk that stops in the roadway: road or parking beyond its end, no walk within CW_GAP m
  cw_beside    a crosswalk whose end meets paving over less than CW_COVER of its width: it lands beside the walk
  cw_soft      crosswalk paint over lawn, planting or bare ground (more than CW_SOFT of it)
  cw_long      a crosswalk painted on over the walk (or past the kerb of a driveway) by CW_OVER m or more
  curb_across  a spec's `curb` line drawn across a walk (paving on both sides of it)

  uv run python audit_joins.py                      the counts
  uv run python audit_joins.py --list offset,...    those items too ("all" for everything), the worst first
  uv run python audit_joins.py --near x y r         only within r m
  uv run python audit_joins.py --core               only x -330..600, y -560..280 (campus and the streets round it)
  uv run python audit_joins.py --data <dir>         another build
  uv run python audit_joins.py --json <path>        write the items
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

import audit_streets as au
from config import OUT, aoi_rect

WALK = au.PED - {"asphalt", "dirt"}     # asphalt is a drive in some specs and a walk in others: never the walk under test
OFFSET, HALF, REACH = 0.5, 0.7, 4.0
CAP_MIN, CAP_MAX = 1.0, 5.0
CW_GAP, CW_COVER = 1.0, 0.7
CW_SOFT, CW_OVER = 0.03, 1.5
CORE = (-330, -560, 600, 280)
KINDS = ["offset", "half_end", "dead_end", "cw_short", "cw_beside", "cw_soft", "cw_long", "curb_across"]


def caps(poly):
    """The square ends of a strip: (middle, along the edge, outward, width)."""
    poly = orient(poly.simplify(0.05), 1.0)
    c = list(poly.exterior.coords)[:-1]
    n = len(c)
    for i in range(n if n >= 4 else 0):
        p0, p1, p2, p3 = (np.array(c[(i + k) % n]) for k in (-1, 0, 1, 2))
        e, a, b = p2 - p1, p1 - p0, p3 - p2
        w, la, lb = (float(np.hypot(*v)) for v in (e, a, b))
        if not CAP_MIN <= w <= CAP_MAX or min(la, lb) < 1.2:
            continue
        u, a, b = e / w, a / la, b / lb
        if a @ b > -0.9 or abs(a @ u) > 0.5 or abs(b @ u) > 0.5 or a[0] * u[1] - a[1] * u[0] <= 0:
            continue
        yield (p1 + p2) / 2, u, np.array([u[1], -u[0]]), w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(OUT))
    ap.add_argument("--near", nargs=3, type=float)
    ap.add_argument("--core", action="store_true")
    ap.add_argument("--list", default="")
    ap.add_argument("--json")
    args = ap.parse_args()
    G, S, L, B = (json.loads((Path(args.data) / f"{n}.json").read_text(encoding="utf-8"))
                  for n in ("ground", "streets", "landscape", "buildings"))
    ground = au.Ground(G, L)
    walk = lambda pts: np.array([t[0] in WALK for t in ground.top(pts)])
    houses = unary_union([Polygon(p["outer"]).buffer(0) for b in B["buildings"] for p in b["parts"]]).buffer(0.4)
    kerbed = au.major_carriage(S)
    cws = [(c["a"], c["b"], c["width"], "streets") for c in S["crosswalks"]] + \
          [(c["a"], c["b"], c.get("width", 3.0), c.get("area")) for c in L["crosswalks"]]
    paint = unary_union([LineString([a, b]).buffer(w / 2 + 0.6) for a, b, w, _ in cws])
    walls = unary_union([LineString(l["path"]).buffer(0.3) for l in L["lines"] if l["type"] not in ("curb", "lawn_edge")])
    for g in (houses, kerbed, paint, walls):
        shapely.prepare(g)
    clip = box(*aoi_rect(0)).buffer(-5)
    shapely.prepare(clip)
    items = []

    def add(kind, p, size, **kw):
        items.append({"kind": kind, "x": round(float(p[0]), 1), "y": round(float(p[1]), 1), "size": round(float(size), 2), **kw})

    # one shape per author of the paving (the street sidewalks, the campus walks, each spec): a bend or a hub inside one of
    # them is no end
    groups = {}
    for geom, cls, src in zip(ground.geoms, ground.cls, ground.src):
        if cls in WALK and cls not in ("tactile", "_steps") and src not in ("walk_scraps", "kerb_ramps", "tree_pits"):
            groups.setdefault((src, cls if cls == "sidewalk" else "walk"), []).append(geom)
    seen = []
    for (src, cls), geoms in groups.items():
        whole = unary_union([g.buffer(0.04, join_style="mitre") for g in geoms]).buffer(-0.04, join_style="mitre")
        for part in getattr(whole, "geoms", [whole]):
            if part.geom_type != "Polygon" or part.area < 1.5:
                continue
            for m, u, o, w in caps(part):
                ahead = Point(m + o * 0.5)
                if not clip.contains(ahead) or any(np.hypot(*(m - q)) < 0.5 for q in seen):
                    continue
                if houses.contains(ahead) or paint.contains(ahead) or kerbed.contains(ahead) or walls.contains(ahead):
                    continue
                t = np.linspace(-0.45, 0.45, 10) * w
                if walk([m - o * 0.4 + u * k for k in t]).mean() < 0.9:
                    continue      # another surface is drawn over this end
                on = walk([m + o * 0.5 + u * k for k in t])
                meta = {"cls": cls, "src": src, "w": round(w, 1)}
                if on.any():
                    # how wide the paving beyond is, and where its middle lies
                    k = np.arange(-w * 1.5, w * 1.5 + 0.01, 0.1)
                    far = walk([m + o * 1.5 + u * v for v in k])
                    runs, i = [], 0
                    while i < len(k):
                        j = i
                        while j < len(k) and far[j]:
                            j += 1
                        if j > i:
                            runs.append((k[i], k[j - 1]))
                        i = j + 1
                    runs = [r for r in runs if r[1] > -w / 2 and r[0] < w / 2]
                    strip = max(runs, key=lambda r: min(r[1], w / 2) - max(r[0], -w / 2), default=None)
                    mid = sum(strip) / 2 if strip else 0
                    if strip and 0.8 < strip[1] - strip[0] < 1.8 * w and abs(mid) >= OFFSET and walk([m + o * 3 + u * mid])[0]:
                        add("offset", m, abs(mid), beyond=round(float(strip[1] - strip[0]), 1), **meta)
                        seen.append(m)
                    elif on.mean() <= HALF:
                        add("half_end", m, 1 - on.mean(), **meta)
                        seen.append(m)
                    continue
                if any(c[0] not in au.NATURAL | {"base"} for c in ground.top([m + o * 0.5])):
                    continue
                fan = [(d, m + o * 0.3 + (o * math.cos(a) + u * math.sin(a)) * d)
                       for a in np.radians(np.arange(-80, 81, 10)) for d in np.arange(0.4, REACH, 0.2)]
                hit = [d for (d, _), ok in zip(fan, walk([p for _, p in fan])) if ok]
                if hit:
                    add("dead_end", m, min(hit), **meta)
                    seen.append(m)

    for a, b, w, src in cws:
        a, b = np.array(a, float), np.array(b, float)
        for end, other in ((a, b), (b, a)):
            if not clip.contains(Point(end)):
                continue
            o = (end - other) / (np.hypot(*(end - other)) or 1)
            u = np.array([-o[1], o[0]])
            t = np.linspace(-0.42, 0.42, 9) * w
            cover = max((walk([end + o * d + u * k for k in t]).mean() for d in (0.4, 0.7, CW_GAP)))
            on = ground.top([end + o * 0.7])[0][0]
            if cover == 0 and on in au.ROADLIKE | {"asphalt"}:
                gap = next((d for d in np.arange(1.0, 12.0, 0.25) if walk([end + o * d])[0]), 12.0)
                add("cw_short", end, gap, on=on, src=src)
            elif cover < CW_COVER:
                add("cw_beside", end, 1 - cover, on=on, src=src)
        n = np.hypot(*(b - a)) or 1
        o = (b - a) / n
        u = np.array([-o[1], o[0]])
        s = np.arange(0.25, n, 0.25)
        soft = [np.mean([c[0] in au.NATURAL | {"base"} for c in ground.top([a + o * d + u * k * w for d in s])]) for k in (-0.45, -0.2, 0, 0.2, 0.45)]
        if clip.contains(Point((a + b) / 2)) and len(s):
            if np.mean(soft) > CW_SOFT:
                add("cw_soft", (a + b) / 2, np.mean(soft), src=src)
            on = walk([a + o * d for d in s])
            over = 0.25 * max(int(np.argmin(on)) if not on.all() else 0, int(np.argmin(on[::-1])) if not on.all() else 0)
            if over >= CW_OVER:
                add("cw_long", (a + b) / 2, over, src=src)
    for l in L["lines"]:
        if l["type"] != "curb" or len(l["path"]) < 2:
            continue
        line = LineString(l["path"])
        ss = np.arange(0.2, line.length, 0.2)
        if not len(ss):
            continue
        p = np.array([line.interpolate(s).coords[0] for s in ss])
        q = np.array([line.interpolate(s + 0.05).coords[0] for s in ss])
        d = q - p
        d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        n = np.stack([d[:, 1], -d[:, 0]], 1) * 0.7
        both = walk(p + n) & walk(p - n)
        i = 0
        while i < len(ss):
            j = i
            while j < len(ss) and both[j]:
                j += 1
            if 1.0 <= (j - i) * 0.2 <= 6.0:
                add("curb_across", p[(i + j) // 2], (j - i) * 0.2, id=l.get("id"), src=l.get("area"))
            i = j + 1

    if args.near:
        items = [i for i in items if math.hypot(i["x"] - args.near[0], i["y"] - args.near[1]) <= args.near[2]]
    if args.core:
        items = [i for i in items if CORE[0] <= i["x"] <= CORE[2] and CORE[1] <= i["y"] <= CORE[3]]
    n = Counter(i["kind"] for i in items)
    for k in KINDS:
        print(f"{k:12s} {n[k]:4d}")
    want = args.list.split(",")
    for k in KINDS:
        if k in want or "all" in want:
            for i in sorted((i for i in items if i["kind"] == k), key=lambda i: -i["size"]):
                print(json.dumps(i))
    if args.json:
        Path(args.json).write_text(json.dumps(items), encoding="utf-8")


if __name__ == "__main__":
    main()
