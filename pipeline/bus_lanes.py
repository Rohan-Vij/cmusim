"""Red bus lanes of an area spec, and hand-placed street lines kept off the crosswalks (called by build_landscape.py).

  "bus_lanes": [{"id", "along": [[x,y],...], "offset"?: m, "width"?: m (3.1),
                 "spans": [{"from": [x,y], "to": [x,y], "turn"?: m, "text"?: bool}]}]

`along` runs the way the buses go (a street's centre line will do: `offset` m to its right is the lane's middle); each span
is a stretch between two junctions, its ends given by any points beside it. A span is a red surface with BUS ONLY on it
(real glyphs, ground_text) and a solid white line on its left; over its last `turn` m, where cars may turn right across it,
the red is striped, the line dashed and a right-turn arrow painted. expand() turns the entries into ordinary surfaces,
markings and ground_text of the spec.
"""
import copy
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union

RED = "#9c3a33"
STRIPE = 1.0                # red and bare bands of a turn zone (m along the lane)
LINE_W, LINE_DASH = 0.2, [1.0, 1.0]
TEXT_FIRST, TEXT_EVERY = 9.0, 40.0
UNCUT = ("frew_", "scaife_fire_lane")   # the paint on Frew Street (buggy course) stays as it is


def _pts(g):
    return [[round(x, 2), round(y, 2)] for x, y in g.coords]


def _side(line, u):
    """line moved u m to the right"""
    return line if abs(u) < 1e-3 else line.offset_curve(-u, join_style="round")


def expand(spec):
    if not spec.get("bus_lanes"):
        return spec
    spec = copy.deepcopy(spec)
    S, M, T = (spec.setdefault(k, []) for k in ("surfaces", "markings", "ground_text"))
    for b in spec.pop("bus_lanes"):
        mid = _side(LineString(b["along"]), float(b.get("offset", 0)))
        w = float(b.get("width", 3.1))
        def red(i, a, z):
            poly = substring(mid, a, z).buffer(w / 2, cap_style="flat", join_style="mitre")
            S.append({"id": i, "type": "asphalt", "polygon": _pts(poly.exterior)[:-1], "colour": RED})
        for k, sp in enumerate(b["spans"]):
            i = f"{b['id']}_{k}"
            s0, s1 = mid.project(Point(sp["from"])), mid.project(Point(sp["to"]))
            if s1 - s0 < 3:
                raise ValueError(f"{spec.get('area')}: bus lane {i} runs backwards or is shorter than 3 m")
            t = max(s1 - float(sp.get("turn", 0)), s0)
            if t - s0 > 1:
                red(f"{i}_red", s0, t)
                M.append({"id": f"{i}_line", "path": _pts(_side(substring(mid, s0, t), -w / 2 - 0.1)), "style": "solid", "colour": "white", "width": LINE_W})
            if s1 - t > 1:
                n = 0
                while t + STRIPE * (2 * n + 1) < s1:
                    a = t + STRIPE * (2 * n + 1)
                    red(f"{i}_stripe{n}", a, min(a + STRIPE, s1))
                    n += 1
                M.append({"id": f"{i}_line_turn", "path": _pts(_side(substring(mid, t, s1), -w / 2 - 0.1)), "style": "dashed", "colour": "white",
                          "width": LINE_W, "dash": LINE_DASH})
                M.append({"id": f"{i}_arrow", "path": _pts(LineString([mid.interpolate(s1 - 7.0), mid.interpolate(s1 - 4.6)])), "style": "arrow", "arrow": "right",
                          "colour": "white"})
            s, n = s0 + TEXT_FIRST, 0
            while sp.get("text", True) and s < t - 5:
                p, q, c = mid.interpolate(s - 0.5), mid.interpolate(s + 0.5), mid.interpolate(s)
                T.append({"id": f"{i}_text{n}", "text": "ONLY\nBUS", "at": [round(c.x, 2), round(c.y, 2)],
                          "heading": round(math.degrees(math.atan2(q.x - p.x, q.y - p.y)) % 360, 1), "height_m": 1.83, "width_m": 1.8,
                          "font": "condensed-bold", "colour": "#f2f2f2", "line_gap": 2.0, "opacity": 0.9})
                s, n = s + TEXT_EVERY, n + 1
    return spec


def off_crosswalks(markings, crosswalks):
    """Cut the hand-placed lane, centre and bike lines where they run through a crosswalk. Lines of a parking lot, a court,
    a hatch or along the crosswalk itself stay."""
    cws = [(LineString([c["a"], c["b"]]), c["width"]) for c in crosswalks if math.dist(c["a"], c["b"]) > 1]
    if not cws:
        return markings, 0
    polys = [g.buffer(w / 2 + 0.3, cap_style="flat") for g, w in cws]
    tree = shapely.STRtree(polys)
    out, n = [], 0
    for m in markings:
        g = LineString(m["path"]) if len(m["path"]) > 1 else None
        if g is None or m.get("area") == "parking_lots" or m["id"].split(":")[-1].startswith(UNCUT) or m["style"] not in ("solid", "dashed", "double", "double_dashed") or m["width"] > 0.25 \
                or g.length < 8 or m["path"][0] == m["path"][-1]:
            out.append(m)
            continue
        cut = []
        for j in tree.query(g, predicate="intersects"):
            x, c = g.intersection(polys[j]), cws[j][0]
            for p in getattr(x, "geoms", [x]):
                if p.geom_type == "LineString" and p.length > 0.3:
                    a, b, u, v = p.coords[0], p.coords[-1], c.coords[0], c.coords[-1]
                    dot = abs((b[0] - a[0]) * (v[0] - u[0]) + (b[1] - a[1]) * (v[1] - u[1])) / (math.dist(a, b) * c.length or 1)
                    if dot < 0.7:
                        cut.append(polys[j])
        if not cut:
            out.append(m)
            continue
        n += 1
        rest = g.difference(unary_union(cut))
        for k, p in enumerate(q for q in getattr(rest, "geoms", [rest]) if q.geom_type == "LineString" and q.length > 1):
            out.append({**m, "id": m["id"] + (f"~{k}" if k else ""), "path": _pts(p)})
    return out, n
