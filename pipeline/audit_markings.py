"""Audit the road paint: lane, centre, edge and bike lines, stop bars, arrows, crosswalks and their fit to the roads,
to each other, to OSM's lane tags and to the NPC lanes. Reads built files only (public/data/*.json and the OSM extract).

A street line is a `solid | dashed | double | double_dashed | dotted` marking lying mostly on a public carriageway
(streets.json `roads`, road decks of bridges.json); court lines, parking lots and symbols are left out. Classes:

  off_road       a line running over ground that is not road (`on`: sidewalk, grass, ...), OFF_MIN m or more
  over_kerb      a line across a kerb (generated curb or spec `curb` line)
  in_junction    a line running on through a junction: over the carriageway of a street that crosses or joins it
  on_crosswalk   a lane line painted through a crosswalk
  crossing       two street lines that cross each other
  doubled        two street lines on (nearly) the same place, side by side for DOUBLE_LEN m or more
  step           a line that goes on sideways of where the last piece ended (a change of road width / shift / lanes)
  gap            a line that stops and goes on again with no junction, crosswalk or deck between
  kink           a bend of KINK degrees or more in one line
  dash           a dashed lane line whose pattern is not about 3 m on, 9 m off (dotted extension lines excepted)
  line_width     a lane or centre line outside 0.10-0.15 m (each line of a double one)
  lane_width     a travel lane narrower than LANE_MIN or wider than LANE_MAX between its lines / kerbs
  lane_count     a street whose painted lanes differ in number from its lane data; a one-way street with a yellow
                 centre line; a two-way one with lines but no yellow
  invented       lines on a street that has none (OSM lane_markings=no, no correction in a spec)
  bar_exit       a stop bar on the side where traffic leaves the junction
  bar_missing    an approach to a signal or a stop sign on a painted street without a stop bar
  bar_overlap    a stop bar on a crosswalk, on another bar, or inside a junction
  bar_side       a stop bar across the centre line, or over the kerb
  arrow_missing  an approach whose turn lanes (OSM turn:lanes) have no arrows painted
  cw_junction    a crosswalk painted across the middle of a junction
  cw_line        crosswalk ends short of, or beyond, both kerbs (more than CW_END m)
  deck_step      a deck's lines that miss the approach's lines at the abutment
  npc_line       an NPC lane that runs over a painted line (between the junctions)
  npc_kerb       an NPC lane or turn whose middle line crosses a kerb or comes within NPC_KERB m of one
  npc_centre     an NPC lane more than NPC_OFF m from the middle of its painted lane
  npc_lost       a street with fewer NPC lanes than its lane data, or whose cars cannot go straight on along it at a junction

  uv run python audit_markings.py                       # table; items -> data/landscape/_context/audit_markings.json
  uv run python audit_markings.py --list step,gap       # print those items (or "all")
  uv run python audit_markings.py --near x y r          # only within r m
  uv run python audit_markings.py --core                # only campus, Forbes, Fifth, Morewood, Craig
  uv run python audit_markings.py --data <dir>          # another build
  uv run python audit_markings.py --bare                # also list the streets that really have no lines
"""
import argparse
import json
import math
import pathlib
from collections import Counter, defaultdict

import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from audit_streets import Ground
from npc_lanes import LANES
from config import OUT, ROOT, aoi_rect
from osm import OsmData

LINES = {"solid", "dashed", "double", "double_dashed", "dotted"}
OFF_MIN, DOUBLE_LEN, KINK = 0.6, 1.5, 18.0
LANE_MIN, LANE_MAX = 2.65, 4.7
CW_END, NPC_OFF, NPC_KERB = 1.2, 0.7, 0.9
ON_ROAD = {"road", "parking", "asphalt", "tactile"}
CORE_NAMES = {"Forbes Avenue", "Fifth Avenue", "Morewood Avenue", "South Craig Street", "North Craig Street",
              "Margaret Morrison Street", "Tech Street", "Frew Street"}
CORE_BOX = box(-300, -560, 600, 280)
ORDER = ["off_road", "over_kerb", "in_junction", "on_crosswalk", "crossing", "doubled", "step", "gap", "kink", "dash", "line_width",
         "lane_width", "lane_count", "invented", "bar_exit", "bar_missing", "bar_overlap", "bar_side", "arrow_missing",
         "cw_junction", "cw_line", "deck_step", "npc_line", "npc_kerb", "npc_centre", "npc_lost"]


def parts(g, kind="LineString"):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == kind and not p.is_empty]


def unit(dx, dy):
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def tangent(line, s, h=0.6):
    a, b = line.interpolate(max(s - h, 0)), line.interpolate(min(s + h, line.length))
    return unit(b.x - a.x, b.y - a.y)


def angle(u, v):
    """acute angle between two directions, degrees"""
    return math.degrees(math.acos(min(1.0, abs(u[0] * v[0] + u[1] * v[1]))))


class Audit:
    def __init__(self, data):
        load = lambda n: json.loads((data / n).read_text(encoding="utf-8"))
        self.S, self.L, self.G = load("streets.json"), load("landscape.json"), load("ground.json")
        self.decks = [b for b in load("bridges.json")["bridges"] if b["kind"] == "road"]
        self.nav = load("npc_nav.json")
        self.osm = OsmData()
        self.clip = box(*aoi_rect(0)).buffer(-3.0)
        self.items = []
        self.roads = [{**r, "line": LineString(r["path"])} for r in self.S["roads"]]
        for r in self.roads:
            r["poly"] = r["line"].buffer(r["width"] / 2, cap_style="flat", join_style="round")
        self.tree = shapely.STRtree([r["line"] for r in self.roads])
        self.kerbed = unary_union([r["poly"] for r in self.roads]).buffer(3).buffer(-3)
        shapely.prepare(self.kerbed)
        self.deck_poly = unary_union([LineString([p[:2] for p in d["path"]]).buffer(d["width"] / 2 + 0.5, cap_style="flat")
                                      for d in self.decks])
        self.ground = Ground(self.G, self.L)
        self.cws = [{"line": LineString([c["a"], c["b"]]), "width": c["width"], "src": c.get("area", "streets"), "style": c["style"]}
                    for c in self.S["crosswalks"] + self.L["crosswalks"]]
        for c in self.cws:
            c["poly"] = c["line"].buffer(c["width"] / 2, cap_style="flat")
        self.cw_union = unary_union([c["poly"] for c in self.cws])
        self.lines, self.bars, self.arrows = [], [], []
        self.collect()
        self.junctions()

    # ------------------------------------------------------------------ input
    def collect(self):
        for src, m in [("streets", m) for m in self.S["markings"]] + [(m.get("area", "spec"), m) for m in self.L["markings"]]:
            if src == "parking_lots":
                continue
            if m["style"] == "arrow":
                self.arrows.append(m)
            if m["style"] not in LINES or len(m["path"]) < 2:
                continue
            g = LineString(m["path"])
            if g.length < 0.3 or not self.clip.intersects(g):
                continue
            r = self.road_at(g.interpolate(0.5, normalized=True), 1.0)
            if r is None:
                continue
            t = tangent(g, g.length / 2)
            across = angle(t, tangent(r["line"], r["line"].project(g.interpolate(0.5, normalized=True)), 2))
            e = {"g": g, "m": m, "src": src, "id": m.get("id", ""), "road": r, "across": across}
            if m["width"] >= 0.3 and across > 45 and m["colour"] == "white" and m["style"] == "solid":
                self.bars.append(e)
            elif m["width"] <= 0.25 and across < 30 and g.length >= 2.0:
                self.lines.append(e)
        self.ltree = shapely.STRtree([e["g"] for e in self.lines])

    def road_at(self, p, reach=0.0):
        """the road whose carriageway holds p (the nearest centre line, relative to its width)"""
        best = None
        for j in self.tree.query(p.buffer(12)):
            r = self.roads[j]
            d = r["line"].distance(p)
            if d <= r["width"] / 2 + reach and (best is None or d < best[0]):
                best = (d, r)
        return best[1] if best else None

    def junctions(self):
        """Where carriageways of streets that cross or join overlap: {node: (point, arms, core)}. An arm is (road, direction
        away from the junction). The core is the overlap of arms that are not each other's straight continuation."""
        at = defaultdict(list)
        ways = self.osm.ways
        for r in self.roads:
            wid = r["id"] if r["id"] > 0 else -r["id"] // 10
            ns = [n for n in ways[wid]["nodes"] if self.osm.xy(n) is not None]
            for n in ns:
                p = Point(self.osm.xy(n))
                s = r["line"].project(p)
                if r["line"].distance(p) > 6:
                    continue
                L = r["line"].length
                if s > 2.0:
                    a, b = r["line"].interpolate(max(s - 1, 0)), r["line"].interpolate(max(s - 9, 0))
                    at[n].append((r, unit(b.x - a.x, b.y - a.y), -1))
                if s < L - 2.0:
                    a, b = r["line"].interpolate(min(s + 1, L)), r["line"].interpolate(min(s + 9, L))
                    at[n].append((r, unit(b.x - a.x, b.y - a.y), 1))
        self.nodes = {}
        for n, arms in at.items():
            if len(arms) < 3:
                continue
            p = Point(self.osm.xy(n))
            core = []
            for i, (r, u, sg) in enumerate(arms):
                for q, v, sh in arms[i + 1:]:
                    dot = u[0] * v[0] + u[1] * v[1]
                    if dot < -0.86 or dot > 0.95:
                        continue
                    A, B = self.stub(r, p, sg), self.stub(q, p, sh)
                    core.append(A.intersection(B))
            c = unary_union(core).buffer(-0.35)
            self.nodes[n] = {"p": p, "arms": arms, "core": c}
        cores = [v["core"] for v in self.nodes.values() if not v["core"].is_empty]
        self.core = unary_union(cores)
        shapely.prepare(self.core)
        # what a line may break for: junctions, crosswalks, decks, spec-suppressed ground
        self.breaks = unary_union([self.core.buffer(5.0), self.cw_union.buffer(4.0), self.deck_poly.buffer(3.0)])
        shapely.prepare(self.breaks)

    @staticmethod
    def stub(r, p, sg, L=25.0):
        s = r["line"].project(p)
        a, b = (s, min(s + L, r["line"].length)) if sg > 0 else (max(s - L, 0), s)
        g = substring(r["line"], a, b)
        if g.length < 0.1:
            return Polygon()
        # the arm reaches to the far kerb of the street it joins only as far as its own centre line does
        return g.buffer(r["width"] / 2, cap_style="flat")

    def add(self, cat, p, e=None, **kw):
        x, y = (p.x, p.y) if hasattr(p, "x") else p
        if not self.clip.contains(Point(x, y)):
            return
        it = {"cat": cat, "x": round(x, 1), "y": round(y, 1)}
        r = kw.pop("road", None) or (e["road"] if e else self.road_at(Point(x, y), 2))
        it["street"] = r["name"] or r["cls"] if r else ""
        if e:
            it["src"], it["id"], it["style"] = e["src"], e["id"], f"{e['m']['style']} {e['m']['colour']}"
        it["core"] = bool(r and r["name"] in CORE_NAMES) or CORE_BOX.contains(Point(x, y))
        self.items.append({**it, **kw})

    # ------------------------------------------------------------------ line by line
    def check_lines(self):
        curbs = [LineString(c["path"]) for c in self.S["curbs"]]
        curbs += [LineString(l["path"]) for l in self.L["lines"] if l["type"] == "curb"]
        ctree = shapely.STRtree(curbs)
        for e in self.lines:
            g, m = e["g"], e["m"]
            n = max(int(g.length / 0.5), 2)
            pts = [g.interpolate((i + 0.5) / n, normalized=True) for i in range(n)]
            tops = self.ground.top([(p.x, p.y) for p in pts])
            run, on = [], Counter()
            for p, (cls, _) in list(zip(pts, tops)) + [(None, ("road", 0))]:
                if p is not None and cls not in ON_ROAD and not self.deck_poly.contains(p):
                    run.append(p)
                    on[cls] += 1
                elif run:
                    if len(run) * g.length / n >= OFF_MIN:
                        self.add("off_road", run[len(run) // 2], e, len=round(len(run) * g.length / n, 1), on=on.most_common(1)[0][0])
                    run, on = [], Counter()
            for j in ctree.query(g, predicate="intersects"):
                for q in parts(g.intersection(curbs[j]), "Point"):
                    if not self.deck_poly.contains(q):
                        self.add("over_kerb", q, e)
            for q in parts(g.intersection(self.core)):
                if q.length > 1.0:
                    self.add("in_junction", q.interpolate(0.5, normalized=True), e, len=round(q.length, 1))
            for q in parts(g.intersection(self.cw_union)):
                if q.length > 0.4:
                    self.add("on_crosswalk", q.interpolate(0.5, normalized=True), e, len=round(q.length, 1))
            c = np.array(g.coords)
            d = np.diff(c, axis=0)
            h = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))
            for i, a in enumerate(np.abs(np.diff(h))):
                if a >= KINK:
                    self.add("kink", tuple(c[i + 1]), e, deg=round(float(a)))
            if m["style"] in ("dashed", "double_dashed"):
                on_, off = m.get("dash") or [3.0, 9.0]
                if m["colour"] == "white" and on_ > 1.5 and not (2.4 <= on_ <= 3.7 and 6 <= off <= 11):
                    self.add("dash", pts[n // 2], e, dash=[on_, off])
            if not 0.095 <= m["width"] <= 0.205:
                self.add("line_width", pts[n // 2], e, width=m["width"])

    def check_pairs(self):
        yellow = lambda e: e["m"]["colour"] == "yellow"
        for i, e in enumerate(self.lines):
            a = e["g"]
            for j in self.ltree.query(a.buffer(0.45), predicate="intersects"):
                if j <= i:
                    continue
                f = self.lines[j]
                b = f["g"]
                near = [p for p in parts(a.intersection(b.buffer(0.3, cap_style="flat"))) if p.length >= DOUBLE_LEN]
                side = [p for p in near if angle(tangent(a, a.project(p.interpolate(0.5, normalized=True))),
                                                 tangent(b, b.project(p.interpolate(0.5, normalized=True)))) < 6]
                for p in side:
                    self.add("doubled", p.interpolate(0.5, normalized=True), e, len=round(p.length, 1), other=f["id"] or f["src"],
                             same=yellow(e) == yellow(f))
                if side:
                    continue
                for q in parts(a.intersection(b), "Point"):
                    # lines that meet at an end (a bay opening, a median's tip) are joined, not crossed
                    ends = min(q.distance(Point(z)) for z in (a.coords[0], a.coords[-1], b.coords[0], b.coords[-1]))
                    if ends > 0.6:
                        self.add("crossing", q, e, other=f["id"] or f["src"])

    def check_joins(self):
        """Each end of a line: does it go on, straight, in another line?"""
        ends = []
        for i, e in enumerate(self.lines):
            g = e["g"]
            for k in (0, -1):
                p = Point(g.coords[k])
                t = tangent(g, 0 if k == 0 else g.length)
                ends.append({"p": p, "out": (-t[0], -t[1]) if k == 0 else t, "i": i, "e": e})
        et = shapely.STRtree([x["p"] for x in ends])
        done = set()
        for k, a in enumerate(ends):
            if not self.clip.contains(a["p"]):
                continue
            best = None
            for j in et.query(a["p"].buffer(25)):
                b = ends[j]
                if b["i"] == a["i"] or b["e"]["m"]["colour"] != a["e"]["m"]["colour"] or b["out"][0] * a["out"][0] + b["out"][1] * a["out"][1] > -0.9:
                    continue
                dx, dy = b["p"].x - a["p"].x, b["p"].y - a["p"].y
                f = dx * a["out"][0] + dy * a["out"][1]
                s = -dx * a["out"][1] + dy * a["out"][0]
                if f < -1.0 or abs(s) > 1.7 + 0.06 * max(f, 0):
                    continue
                cost = max(f, 0) + 3 * abs(s)
                if best is None or cost < best[0]:
                    best = (cost, int(j), f, s)
            if best is None or (best[1], k) in done or (k, best[1]) in done:
                continue
            _, j, f, s = best
            done.add((k, j))
            b = ends[j]
            way = LineString([a["p"], b["p"]]) if f > 0.05 else a["p"]
            broken = self.breaks.intersects(way)
            t = b["out"]
            # sideways of the other line's own direction too, so that a bend is not a step
            s2 = abs((a["p"].x - b["p"].x) * -t[1] + (a["p"].y - b["p"].y) * t[0])
            off = min(abs(s), s2)
            if f < 3.5 and off > 0.15:
                self.add("step", a["p"], a["e"], off=round(off, 2), gap=round(f, 1), other=b["e"]["id"] or b["e"]["src"])
            elif f > 0.6 and not broken and not (f < 9.5 and "dashed" in a["e"]["m"]["style"]):
                self.add("gap", way.interpolate(0.5, normalized=True) if f > 0.05 else a["p"], a["e"], gap=round(f, 1), other=b["e"]["id"] or b["e"]["src"])

    # ------------------------------------------------------------------ lanes against the data
    def section(self, p, t, half=14.0):
        """[(offset right of p, colour | "kerb")] of the lines along the street across it at p"""
        n = (t[1], -t[0])
        bar = LineString([(p.x - n[0] * half, p.y - n[1] * half), (p.x + n[0] * half, p.y + n[1] * half)])
        out = []
        for j in self.ltree.query(bar, predicate="intersects"):
            e = self.lines[j]
            for q in parts(e["g"].intersection(bar), "Point"):
                if angle(tangent(e["g"], e["g"].project(q)), t) < 20:
                    out.append(((q.x - p.x) * n[0] + (q.y - p.y) * n[1], e["m"]["colour"], e))
        return sorted(out, key=lambda x: x[0])

    def check_roads(self):
        lanes_at = defaultdict(int)
        for r in self.roads:
            wid = r["id"] if r["id"] > 0 else -r["id"] // 10
            t = self.osm.ways[wid]["tags"]
            line = r["line"].intersection(self.clip)
            free = [p for p in parts(line.difference(unary_union([self.core.buffer(4), self.cw_union.buffer(2.5)]))) if p.length > 8]
            if not free:
                continue
            st = [p.interpolate(s) for p in free for s in np.arange(3, p.length - 2, 6)]
            secs = [(p, self.section(p, tangent(r["line"], r["line"].project(p), 1.5), r["width"] / 2 + 1.0)) for p in st]
            if not secs:
                continue
            painted = [x for x in secs if x[1]]
            mid = secs[len(secs) // 2][0]
            lb, lf = r["lanes"]
            if not painted:
                lanes_at["bare"] += 1
                r["bare"] = True
                if lb + lf >= 2 and t.get("lane_markings") != "no" and (r["cls"] in ("trunk", "primary", "secondary", "tertiary") or t.get("lane_markings") == "yes"):
                    self.add("lane_count", mid, road=r, why="no lines at all", lanes=[lb, lf], len=round(line.length))
                continue
            if t.get("lane_markings") == "no" and "override" not in r and all(e["src"] == "streets" for _, s in painted for _, _, e in s):
                self.add("invented", mid, road=r)
            # (not a bikeway's own centre line)
            yel = sum(any(c == "yellow" and e["m"].get("dash") != [1.0, 2.0] for _, c, e in s) for _, s in painted) / len(secs)
            if lb == 0 and yel > 0.3:
                self.add("lane_count", mid, road=r, why="one way with a yellow centre line")
            if lb > 0 and lf > 0 and yel < 0.5 and len(painted) > len(secs) / 2 and r["width"] > 7:
                self.add("lane_count", mid, road=r, why="two way without a yellow centre line")

    def check_lanes(self):
        """The painted lane each NPC lane runs in, every 4 m: its width, and how far off its middle the cars drive."""
        curbs = [LineString(c["path"]) for c in self.S["curbs"]] + [LineString(l["path"]) for l in self.L["lines"] if l["type"] == "curb"]
        ctree = shapely.STRtree(curbs)
        near = unary_union([self.core.buffer(2.0), self.cw_union.buffer(1.0)])
        shapely.prepare(near)
        for kind in ("lanes", "turns"):
            for l in self.nav[kind]:
                g = LineString(l["path"])
                g = substring(g, 2.5 if l.get("edgeIn") else 0, g.length - (2.5 if l.get("edgeOut") else 0))   # not where a street ends
                worst = min(((g.distance(curbs[j]), int(j)) for j in ctree.query(g.buffer(NPC_KERB))), default=(9, 0))
                if worst[0] < NPC_KERB and not self.deck_poly.intersects(g):
                    p = shapely.ops.nearest_points(g, curbs[worst[1]])[0]
                    self.add("npc_kerb", p, npc=f"{kind[:-1]} {l['id']}", dist=round(worst[0], 2))
        for l in self.nav["lanes"]:
            g = LineString(l["path"])
            for j in self.ltree.query(g, predicate="intersects"):
                for q in parts(g.intersection(self.lines[j]["g"]), "Point"):
                    self.add("npc_line", q, self.lines[j], lane=l["id"])
            runs = {"w": [], "c": []}
            def flush(k):
                run = runs[k]
                if len(run) >= 3:
                    p, v = run[len(run) // 2][0], sorted(x[1] for x in run)[len(run) // 2]
                    if k == "w":
                        self.add("lane_width", p, lane=l["id"], width=round(v, 2), len=4 * len(run))
                    else:
                        self.add("npc_centre", p, lane=l["id"], off=round(v, 2), len=4 * len(run))
                runs[k] = []
            for s in np.arange(1, g.length, 4.0):
                p, t = g.interpolate(s), tangent(g, s, 1.5)
                if near.contains(p) or not self.clip.contains(p) or self.deck_poly.contains(p):
                    flush("w"), flush("c")
                    continue
                sec = [(u, c) for u, c, _ in self.section(p, t, 6.5)]
                n = (t[1], -t[0])
                for sg in (-1, 1):
                    ray = LineString([p, (p.x + sg * n[0] * 6.5, p.y + sg * n[1] * 6.5)])
                    for j in ctree.query(ray, predicate="intersects"):
                        for q in parts(ray.intersection(curbs[j]), "Point"):
                            sec.append((sg * p.distance(q), "kerb"))
                a, b = [x for x in sec if x[0] <= 0], [x for x in sec if x[0] > 0]
                if not a or not b:
                    flush("w"), flush("c")
                    continue
                lo, hi = max(a), min(b)
                w = hi[0] - lo[0]
                painted = "kerb" not in (lo[1], hi[1])
                kerbs = lo[1] == hi[1] == "kerb"
                if not kerbs and (w < LANE_MIN or (painted and w > LANE_MAX)):
                    runs["w"].append((p, w))
                else:
                    flush("w")
                if painted and w < 5.2 and abs(hi[0] + lo[0]) / 2 > NPC_OFF:
                    runs["c"].append((p, abs(hi[0] + lo[0]) / 2))
                else:
                    flush("c")
            flush("w"), flush("c")

    # ------------------------------------------------------------------ stop bars and arrows
    def check_lost(self):
        """Every lane of a street has its NPC lane, and a street that goes on beyond a junction is driven straight on."""
        L = self.nav["lanes"]
        G = [LineString(l["path"]) for l in L]
        tree = shapely.STRtree(G)
        for r in self.roads:
            g = r["line"]
            want = sum(LANES.get(r["id"]) or r["lanes"])
            if g.length < 30 or not self.clip.contains(g.interpolate(0.5, normalized=True)):
                continue
            most = 0
            for f in (0.3, 0.5, 0.7):
                p, t = g.interpolate(f, normalized=True), tangent(g, f * g.length, 2)
                n, h = (t[1], -t[0]), r["width"] / 2
                bar = LineString([(p.x - n[0] * h, p.y - n[1] * h), (p.x + n[0] * h, p.y + n[1] * h)])
                most = max(most, sum(angle(t, tangent(G[k], G[k].project(p), 2)) < 25 for k in tree.query(bar, predicate="intersects")))
            if most < want:
                self.add("npc_lost", g.interpolate(0.5, normalized=True), road=r, way=r["id"], lanes=most, want=want)
        go = defaultdict(set)
        for t in self.nav["turns"]:
            if not t.get("bus"):
                go[t["from"]].add(t["to"])
        done = set()
        for l in L:
            if l.get("edgeOut") or l.get("bus") or l["id"] in done:
                continue
            e, d = G[l["id"]].coords[-1], tangent(G[l["id"]], G[l["id"]].length - 0.7)
            def beside(m, at, v, reach):
                q, u = G[m["id"]].coords[at], tangent(G[m["id"]], 0.7 if at == 0 else G[m["id"]].length - 0.7)
                w = (q[0] - e[0], q[1] - e[1])
                return m["road"] == l["road"] and not m.get("bus") and u[0] * d[0] + u[1] * d[1] > 0.77 and v[0] <= w[0] * d[0] + w[1] * d[1] <= v[1] \
                    and abs(w[0] * d[1] - w[1] * d[0]) < reach
            mine = [m["id"] for m in L if beside(m, -1, (-6, 6), 12)]
            on = {m["id"] for m in L if beside(m, 0, (6, 50), 14)}
            done.update(mine)
            seen, front = set(mine), set(mine)       # through the short links inside a wide junction too
            for _ in range(3):
                front = {k for i in front for k in go[i] if L[k]["road"] == l["road"]} - seen
                seen |= front
            if on and not seen & on:
                self.add("npc_lost", Point(e), on_street=l["road"], lanes=mine, on=sorted(on))

    def approaches(self):
        """Every way traffic arrives at a junction: (node, road, unit vector of travel at the junction, lanes)"""
        for n, v in self.nodes.items():
            for r, u, sg in v["arms"]:
                lb, lf = r["lanes"]
                count = lf if sg < 0 else lb     # arriving along the way (its end is here) or against it
                if count:
                    yield n, v, r, (-u[0], -u[1]), sg, count

    def check_bars(self):
        sig = [Point(self.osm.xy(n["id"])) for n in self.osm.nodes.values() if n.get("tags", {}).get("highway") == "traffic_signals"
               and self.osm.xy(n["id"]) is not None]
        stops = [n["id"] for n in self.osm.nodes.values() if n.get("tags", {}).get("highway") == "stop"]
        half = {id(e): None for e in self.bars}
        for e in self.bars:
            g = e["g"]
            if self.cw_union.intersects(g) and g.intersection(self.cw_union).length > 0.5:
                self.add("bar_overlap", g.centroid, e, on="crosswalk")
            if g.intersection(self.core).length > 0.8:
                self.add("bar_overlap", g.centroid, e, on="junction")
            for q in parts(g.difference(self.kerbed.buffer(0.1))):
                if q.length > 0.3 and not self.deck_poly.intersects(q):
                    self.add("bar_side", q.centroid, e, why="over the kerb", len=round(q.length, 1))
            for j in self.ltree.query(g, predicate="intersects"):
                f = self.lines[j]
                for q in parts(g.intersection(f["g"]), "Point"):
                    a, b = Point(g.coords[0]).distance(q), Point(g.coords[-1]).distance(q)
                    if f["m"]["colour"] == "yellow" and min(a, b) > 0.35:
                        self.add("bar_side", q, e, why="across the centre line", over=round(min(a, b), 1))
        for i, e in enumerate(self.bars):
            for f in self.bars[i + 1:]:
                x = e["g"].buffer(0.25, cap_style="flat").intersection(f["g"].buffer(0.25, cap_style="flat")).area
                if x > 0.3:
                    self.add("bar_overlap", e["g"].centroid, e, on="another bar")
        used = set()
        for n, v, r, d, sg, count in self.approaches():
            p = v["p"]
            signalled = any(s.distance(p) < 22 for s in sig)
            s0 = r["line"].project(p)
            def along(q):   # m before the junction on this arm (positive), and right of the centre line for this traffic
                s = r["line"].project(q)
                a = (s0 - s) if sg < 0 else (s - s0)
                c = r["line"].interpolate(s)
                return a, (q.x - c.x) * d[1] - (q.y - c.y) * d[0]
            mine = []
            for e in self.bars:
                if e["road"]["name"] != r["name"] or e["g"].distance(p) > 40:
                    continue
                a, side = along(e["g"].centroid)
                if e["g"].centroid.distance(r["line"]) < r["width"] / 2 and 1 < a < 34:
                    mine.append((a, side, e))
            other = r["lanes"][0] if sg < 0 else r["lanes"][1]      # lanes that leave on this arm
            for a, side, e in mine:
                if id(e) in used:
                    continue
                if other and side < -0.4:                            # on the leaving side
                    cw = min((c["line"].distance(e["g"]) for c in self.cws), default=99)
                    # a bar beyond the arm's crosswalk belongs to the next junction (or a crossing of its own)
                    between = [c for c in self.cws if c["line"].crosses(r["line"]) and 0 < along(c["line"].intersection(r["line"]).centroid)[0] < 25]
                    if a < 14 or (between and a < along(between[0]["line"].intersection(r["line"]).centroid)[0]):
                        used.add(id(e))
                        self.add("bar_exit", e["g"].centroid, e, cw=round(cw, 1))
            stop_here = any(x in self.osm.ways[r["id"] if r["id"] > 0 else -r["id"] // 10]["nodes"]
                            and 0 < along(Point(self.osm.xy(x)))[0] < 22 and
                            self.stop_faces(x, r, sg) for x in stops if self.osm.xy(x) is not None)
            if (signalled or stop_here) and r["cls"] not in ("service",) and not r.get("bare") or stop_here:
                if not any(side > -0.4 or not other for a, side, e in mine) and r["line"].length > 12:
                    self.add("bar_missing", r["line"].interpolate(max(min(s0 + (8 if sg > 0 else -8), r["line"].length), 0)), road=r,
                             at=round(p.x), why="signal" if signalled else "stop sign")
            t = self.osm.ways[r["id"] if r["id"] > 0 else -r["id"] // 10]["tags"]
            tl = t.get("turn:lanes:forward" if sg < 0 else "turn:lanes:backward") or (t.get("turn:lanes") if sg < 0 else None)
            if tl and any(x in tl for x in ("left", "right")):
                have = 0
                for m in self.arrows:
                    q = Point(*np.mean(m["path"], axis=0))
                    a, _ = along(q)
                    w = unit(m["path"][1][0] - m["path"][0][0], m["path"][1][1] - m["path"][0][1])
                    if r["line"].distance(q) < r["width"] / 2 and 0 < a < 60 and w[0] * d[0] + w[1] * d[1] > 0.8:
                        have += 1
                if not have:
                    self.add("arrow_missing", r["line"].interpolate(max(min(s0 + (14 if sg > 0 else -14), r["line"].length), 0)), road=r, lanes=tl)

    def stop_faces(self, n, r, sg):
        d = self.osm.nodes[n]["tags"].get("direction")
        if d in ("forward", "backward"):
            return (d == "forward") == (sg < 0)
        return True

    # ------------------------------------------------------------------ crosswalks and decks
    def check_crosswalks(self):
        for c in self.cws:
            g = c["line"]
            if g.intersection(self.kerbed).length < 1.0 or self.deck_poly.intersects(g):
                continue
            x = c["poly"].buffer(-0.3).intersection(self.core).area
            if x > 0.35 * c["poly"].area:
                self.add("cw_junction", g.centroid, src=c["src"], share=round(x / c["poly"].area, 2))
            for q in (Point(g.coords[0]), Point(g.coords[-1])):
                d = self.kerbed.boundary.distance(q)
                if d > CW_END:
                    self.add("cw_line", q, src=c["src"], off=round(d, 1), inside=bool(self.kerbed.contains(q)))

    def check_decks(self):
        for d in self.decks:
            P = np.array([p[:2] for p in d["path"]], float)
            line = LineString(P)
            for e in (0, 1):
                t = tangent(line, 0 if e == 0 else line.length, 2)
                out = (-t[0], -t[1]) if e == 0 else t
                q = Point(P[0 if e == 0 else -1])
                secs = [self.section(Point(q.x + out[0] * s, q.y + out[1] * s), t, d["width"] / 2 + 1) for s in (1.5, 3.0, 5.0)]
                secs = [s for s in secs if s]
                if not secs:
                    continue
                road = self.road_at(Point(q.x + out[0] * 3, q.y + out[1] * 3), 2)
                for pa in d.get("paint", []):
                    u = -pa["off"][e]      # paint offsets are + = left
                    c = [abs(x[0] - u) for x in secs[0] if x[1] == pa["colour"]]
                    if not c or min(c) > 0.2:
                        self.add("deck_step", q, road=road, colour=pa["colour"], deck=d["id"], off=round(min(c), 2) if c else None)

    def run(self):
        for f in (self.check_lines, self.check_pairs, self.check_joins, self.check_roads, self.check_lanes, self.check_lost, self.check_bars,
                  self.check_crosswalks, self.check_decks):
            f()
        return self.items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(OUT))
    ap.add_argument("--json", default=str(ROOT / "data" / "landscape" / "_context" / "audit_markings.json"))
    ap.add_argument("--list", default="")
    ap.add_argument("--near", nargs=3, type=float)
    ap.add_argument("--core", action="store_true")
    ap.add_argument("--bare", action="store_true")
    a = ap.parse_args()
    A = Audit(pathlib.Path(a.data))
    items = A.run()
    if a.near:
        x, y, r = a.near
        items = [i for i in items if math.hypot(i["x"] - x, i["y"] - y) <= r]
    if a.core:
        items = [i for i in items if i["core"]]
    n, c = Counter(i["cat"] for i in items), Counter(i["cat"] for i in items if i["core"])
    print(f"{'class':16s} {'all':>5s} {'core':>5s}")
    for k in ORDER:
        print(f"{k:16s} {n[k]:5d} {c[k]:5d}")
    print(f"{'total':16s} {sum(n.values()):5d} {sum(c.values()):5d}")
    print(f"audited: {len(A.lines)} street lines ({sum(e['g'].length for e in A.lines):.0f} m), {len(A.bars)} stop bars, "
          f"{len(A.arrows)} arrows, {len(A.cws)} crosswalks, {len(A.nodes)} junctions")
    want = set(a.list.split(",")) - {""}
    for i in items:
        if i["cat"] in want or "all" in want:
            print(json.dumps(i))
    if a.bare:
        names = defaultdict(float)
        for r in A.roads:
            if r.get("bare"):
                names[r["name"] or r["cls"]] += r["line"].intersection(A.clip).length
        print("streets without lines: " + ", ".join(f"{k} ({v:.0f} m)" for k, v in sorted(names.items())))
    p = pathlib.Path(a.json)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(items, indent=1))
    print(f"-> {p}")


if __name__ == "__main__":
    main()
