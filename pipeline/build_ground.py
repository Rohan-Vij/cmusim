"""Ground cover polygons + automatic streetscape from OSM.

Outputs
  public/data/ground.json   {"features": [{"cls", "rings", "angle"?}]}  -- painted into the terrain's
                            class-ID map (first ring outer, rest holes), drawn in list order (later on top).
                            `angle` = paving/joint orientation, degrees CCW from east.
                            Street sidewalks: pipeline/sidewalks.py; campus walks (OSM footways, paths and
                            stairs corrected by data/campus_paths.json): pipeline/campus_paths.py.
  public/data/streets.json  automatic street dressing derived from OSM highways:
     "roads":      [{"id", "name", "cls", "width", "path"}]   carriageway centrelines (after overrides)
     "markings":   [{"path", "style", "colour", "width", "dash"?, "arrow"?}]  lane/centre/bike lines, stop bars and
                   lane-use arrows (pipeline/road_paint.py)
                   style: solid | dashed | double | arrow;  colour: white | yellow
     "crosswalks": [{"a": [x,y], "b": [x,y], "width", "style"}]   a->b = the pedestrian path across the road;
                   style: zebra (continental bars) | lines (two transverse lines) | ladder (both). Kerb to kerb: a
                   crossing OSM splits on the centreline is joined into one, an end OSM stops short of our kerb is
                   carried on to it (up to REACH m), and one across a driveway / side road mouth that OSM draws off the
                   sidewalk line is moved onto the generated sidewalk (onto_sidewalk), else at least back behind the
                   street's kerb (_clear_of_kerb); it spans the mouth from walk to walk (trim_mouths); a piece running along the roadway is none (_along_road)
     "curbs":      [{"path", "closed"?, "drops"?}]   the major carriageway's edge (rounded corner returns at
                   junctions), one continuous line per kerb run; the roadway is on the LEFT of the path.
                   "drops": [[s0, s1, "crosswalk" | "driveway"], ...] arc-length intervals (m) where the kerb
                   is dropped flush (curb ramp at a crosswalk, apron at a driveway mouth). Crosswalk drops
                   also get a tactile warning pad (ground class "tactile") behind the kerb unless a
                   landscape spec already has one there. "soft": [[s0, s1], ...] stretches with a tree lawn (or
                   no paving) right behind the kerb (pipeline/sidewalks.py), where the kerb's back is short and steep.
     "sidewalks":  [{"street", "side", "lawn", "width", "src", "path"}]   the structured street sidewalks
                   (pipeline/sidewalks.py, data/sidewalks.json): `path` is the kerb line (roadway on its left), the
                   sidewalk a band from `lawn` to `lawn + width` m to its right. Drawn as ground class "sidewalk".
     "fixtures":   [{"type": "manhole" | "drain", "x", "y", "heading"}]

Carriageway widths come from OSM width/lanes/cycleway/parking tags. Area specs
(data/landscape/*.json) may correct them in a "streets" section (validated by build_landscape.py):
  "streets": {
    "roads": [{"name"?: "Forbes Avenue", "near": [x,y], "radius"?: 60, "width"?: m, "shift"?: [dx,dy],
               "lanes_forward"?: n, "lanes_backward"?: n, "bike_lanes"?: "none|both|north|south|east|west",
               "parking"?: "none|both|north|...", "centre"?: "double|dashed|none", "markings"?: bool,
               "bikeway"?: {"side": "north|south|east|west", "width": m, "buffer": m, "contraflow"?: true}}],   # two-way along that kerb, or one-way against the traffic
    "suppress": [{"polygon": [[x,y],...], "what"?: ["markings","crosswalks","curbs","fixtures"]}],
    "split": [{"name"?: "Fifth Avenue", "at": [x,y]}],
    "corners": [{"at": [x,y], "r": m}],
    "bays": [{"id", "polygon": [[x,y],...]}]
  }
An override applies to every OSM way (whole way) that passes within `radius` of `near` (and has `name`, if given).
`split` cuts drivable ways (with that name, if given) at their interior node nearest `at` (within SPLIT_SNAP m), so
two areas can give one long OSM way different widths/shifts on each side of a junction. The first piece keeps the
way id; later pieces get the negative id -(id * 10 + k).
`bays` (bus bays, lay-bys) belong to the carriageway: the kerb, the step up to the walk and the sidewalk follow their
outer edge. The polygon reaches from there at least 1 m into the street.
`corners` gives the kerb of one street corner (the one within r of `at`) its measured radius instead of CORNER_R.
"""
import json
import math
import zlib

import shapely
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, substring, unary_union

import campus_paths
import rasters
import road_paint
import sidewalks
from config import OUT, ROOT, aoi_rect
from osm import OsmData, parse_length, polygons_of

HIGHWAY_WIDTH = {
    "trunk": 13.0, "primary": 12.0, "secondary": 10.5, "tertiary": 9.0, "residential": 8.5, "unclassified": 7.0,
    "service": 5.0, "living_street": 6.0, "pedestrian": 6.0,
    "footway": 2.5, "path": 2.0, "cycleway": 2.5, "steps": 2.5, "track": 3.0,
}
LANE_W = {"trunk": 3.5, "primary": 3.4, "secondary": 3.3, "tertiary": 3.2, "residential": 3.0,
          "unclassified": 3.0, "living_street": 3.0}
MAJOR = set(LANE_W)
DRIVABLE = MAJOR | {"service"}
ORDER = ["grass", "forest", "scrub", "sand", "water", "paved_area", "parking", "pitch",
         "road", "sidewalk", *campus_paths.CLASSES, "steps", "tactile"]
BIKE_W, PARK_W, GUTTER = 1.6, 2.4, 0.6
CORNER_R = 3.0          # curb radius at intersections (closing of the carriageway union)
DROP_PAD = 0.3          # a kerb drop extends this far past each side of the crosswalk / driveway
TACTILE_DEPTH, TACTILE_BACK = 0.6, 0.2   # warning pad depth, and its offset behind the kerb line (m)
LANDSCAPE_DIR = ROOT / "data" / "landscape"
NATURAL = {"grass", "forest", "scrub", "pitch"}   # natural ground cover, drawn under the paving
NATURAL_REACH = 0.8     # how far natural ground is extended under the paving next to it (m)


def classify_area(t):
    lu, le, na, am = t.get("landuse"), t.get("leisure"), t.get("natural"), t.get("amenity")
    if am == "parking" or t.get("parking"):
        return "parking"
    if le in ("pitch", "track"):
        return "pitch"
    if le in ("park", "garden", "recreation_ground", "common") or lu in ("grass", "recreation_ground", "meadow", "village_green", "cemetery"):
        return "grass"
    if na in ("wood",) or lu == "forest":
        return "forest"
    if na in ("scrub", "heath"):
        return "scrub"
    if na in ("water",) or lu in ("reservoir", "basin"):
        return "water"
    if na in ("sand", "beach"):
        return "sand"
    if "area:highway" in t or t.get("highway") in ("pedestrian",) and t.get("area") == "yes" or le == "plaza" or t.get("place") == "square":
        return "paved_area"
    return None


def principal_angle(geom):
    """Orientation (deg CCW from east, 0..180) of the long side of the minimum rotated rectangle."""
    try:
        r = geom.minimum_rotated_rectangle
        c = list(r.exterior.coords)
    except Exception:
        return 0.0
    if len(c) < 4:
        return 0.0
    best, ang = -1, 0.0
    for a, b in zip(c, c[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d > best:
            best, ang = d, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return round(ang % 180, 1)


# ------------------------------------------------------------------------------------- road profiles
def _int(v):
    try:
        return int(str(v).split(";")[0])
    except (TypeError, ValueError):
        return None


def _side_flags(t, key, yes):
    """(left, right) booleans for a both/left/right tag family like cycleway / parking."""
    l = r = False
    v = t.get(key)
    if v in yes:
        l = r = True
    for k in (f"{key}:both", f"{key}:lane:both"):
        if t.get(k) in yes:
            l = r = True
    if t.get(f"{key}:left") in yes or t.get(f"{key}:lane:left") in yes:
        l = True
    if t.get(f"{key}:right") in yes or t.get(f"{key}:lane:right") in yes:
        r = True
    return l, r


def road_profile(t, hw):
    oneway = t.get("oneway") in ("yes", "1", "-1", "true")
    lanes = _int(t.get("lanes"))
    lf, lb = _int(t.get("lanes:forward")), _int(t.get("lanes:backward"))
    tagged = lanes is not None
    if lanes is None:
        lanes = 1 if oneway else 2
    if oneway:
        lf, lb = lanes, 0
    elif lf is not None and lb is None:
        lb = max(lanes - lf, 1)
    elif lb is not None and lf is None:
        lf = max(lanes - lb, 1)
    elif lf is None:
        lb = lanes // 2
        lf = lanes - lb
    if lf + lb != lanes and not oneway:
        lanes = lf + lb
    bike = _side_flags(t, "cycleway", ("lane", "track_lane"))
    park = _side_flags(t, "parking", ("lane", "parallel", "diagonal", "perpendicular", "marked", "street_side", "half_on_kerb"))
    width = parse_length(t.get("width"))
    if width is None:
        if tagged or any(bike) or any(park):
            width = lanes * LANE_W.get(hw, 3.0) + BIKE_W * sum(bike) + PARK_W * sum(park) + GUTTER
        else:
            width = HIGHWAY_WIDTH.get(hw, 6.0)
    marked = hw in MAJOR and t.get("lane_markings") != "no" and (tagged or hw in ("primary", "secondary", "tertiary", "trunk"))
    centre = "double" if hw in ("primary", "secondary", "tertiary", "trunk") else "dashed"
    return {"width": round(width, 2), "lf": lf, "lb": lb, "oneway": oneway, "bike": list(bike), "park": list(park),
            "marked": marked, "centre": centre}


def compass_side(line, side):
    """Which side ('left'/'right' of the way direction) faces the compass word north/south/east/west."""
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    lx, ly = -(y1 - y0), (x1 - x0)  # left normal
    v = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}[side]
    return "left" if lx * v[0] + ly * v[1] > 0 else "right"


SPLIT_SNAP = 15.0


def split_way_nodes(osm, w, splits):
    """[(id, nodes)] pieces of way w cut at the split points that match it (see `split` in the module doc)."""
    nodes = w["nodes"]
    name = w.get("tags", {}).get("name")
    cuts = set()
    for sname, pt in splits:
        if sname and sname != name:
            continue
        best, bd = None, SPLIT_SNAP
        for i in range(1, len(nodes) - 1):
            xy = osm.xy(nodes[i])
            if xy is None:
                continue
            d = math.hypot(xy[0] - pt.x, xy[1] - pt.y)
            if d <= bd:
                best, bd = i, d
        if best is not None:
            cuts.add(best)
    if not cuts:
        return [(w["id"], nodes)]
    out, start = [], 0
    for k, i in enumerate(sorted(cuts) + [len(nodes) - 1]):
        out.append((w["id"] if k == 0 else -(w["id"] * 10 + k), nodes[start:i + 1]))
        start = i
    return out


SPLITS = []  # (name | None, Point), filled by load_street_specs()


CORNERS = []  # (Point, radius), filled by load_street_specs()
BAYS = []  # Polygon, filled by load_street_specs()


def round_corners(area):
    """The carriageway with its corners rounded: CORNER_R, or the radius measured there."""
    out = area.buffer(CORNER_R, join_style="round").buffer(-CORNER_R, join_style="round")
    for at, r in CORNERS:
        near = area.intersection(at.buffer(6 * r))
        out = out.union(near.buffer(r, join_style="round").buffer(-r, join_style="round").intersection(at.buffer(1.5 * r)))
    return out


def load_street_specs():
    SPLITS.clear()
    CORNERS.clear()
    BAYS.clear()
    roads, suppress, tactile = [], [], []
    if not LANDSCAPE_DIR.exists():
        return roads, suppress, tactile
    for path in sorted(LANDSCAPE_DIR.glob("*.json")):
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for sf in spec.get("surfaces", []):
            if sf.get("type") == "tactile" and sf.get("polygon"):
                try:
                    tactile.append(Polygon(sf["polygon"]).buffer(0))
                except Exception:
                    pass
        st = spec.get("streets") or {}
        for r in st.get("roads", []):
            try:
                roads.append({**r, "_area": spec.get("area", path.stem), "_pt": Point(float(r["near"][0]), float(r["near"][1]))})
            except Exception:
                pass
        for s in st.get("split", []):
            try:
                SPLITS.append((s.get("name"), Point(float(s["at"][0]), float(s["at"][1]))))
            except Exception:
                pass
        for c in st.get("corners", []):
            CORNERS.append((Point(float(c["at"][0]), float(c["at"][1])), float(c["r"])))
        for b in st.get("bays", []):
            BAYS.append(Polygon(b["polygon"]).buffer(0))
        for s in st.get("suppress", []):
            try:
                suppress.append((Polygon(s["polygon"]).buffer(0), set(s.get("what") or ["markings", "crosswalks", "curbs", "fixtures"])))
            except Exception:
                pass
    return roads, suppress, tactile


def apply_road_overrides(way_id, name, line, prof, overrides):
    for o in overrides:
        if o.get("name") and o["name"] != name:
            continue
        if line.distance(o["_pt"]) > float(o.get("radius", 60)):
            continue
        if "width" in o:
            prof["width"] = float(o["width"])
        if "shift" in o:
            line = translate(line, float(o["shift"][0]), float(o["shift"][1]))
        if "lanes_forward" in o:
            prof["lf"] = int(o["lanes_forward"])
        if "lanes_backward" in o:
            prof["lb"] = int(o["lanes_backward"])
            prof["oneway"] = prof["lb"] == 0
        for key, pk in (("bike_lanes", "bike"), ("parking", "park")):
            if key in o:
                v = o[key]
                pr = [False, False]
                if v == "both":
                    pr = [True, True]
                elif v in ("north", "south", "east", "west"):
                    pr[0 if compass_side(line, v) == "left" else 1] = True
                prof[pk] = pr
        if "bikeway" in o:
            b = o["bikeway"]
            prof["bikeway"] = (0 if compass_side(line, b["side"]) == "left" else 1, float(b["width"]), float(b["buffer"]), bool(b.get("contraflow")))
        if "centre" in o:
            prof["centre"] = o["centre"]
        if "markings" in o:
            prof["marked"] = bool(o["markings"])
        prof["override"] = o["_area"]
    return line, prof


# ------------------------------------------------------------------------------------- streets
def _round_path(g):
    return [[round(x, 2), round(y, 2)] for x, y in g.coords]


def _lines(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "LineString"]


def _hash(*a):
    return zlib.crc32("|".join(map(str, a)).encode()) / 0xFFFFFFFF


def _drop_intervals(line, zones, tree):
    """Arc-length intervals [s0, s1, kind] where `line` runs through the drop zones (merged, sorted)."""
    out = []
    for k in tree.query(line):
        poly, kind = zones[k]
        for seg in _lines(line.intersection(poly)):
            if seg.length < 0.2:
                continue
            sm = line.project(seg.interpolate(0.5, normalized=True))
            out.append([max(sm - seg.length / 2, 0.0), min(sm + seg.length / 2, line.length), kind])
    out.sort()
    merged = []
    for a, b, kind in out:
        if merged and a <= merged[-1][1] + 0.5:
            merged[-1][1] = max(merged[-1][1], b)
            if kind == "crosswalk":
                merged[-1][2] = "crosswalk"
        else:
            merged.append([a, b, kind])
    return [[round(a, 2), round(b, 2), kind] for a, b, kind in merged]


CORNER_REACH = 3.0  # and at a corner, sideways to the nearest kerb, up to this far (m)
MOUTH_W = 2.2       # a crosswalk across a driveway mouth fits in the sidewalk (m)
REACH = 6.0   # a crosswalk that stops inside the carriageway is carried on to the kerb, up to this far (m)


def _join_crossings(cws):
    """OSM maps some crossings as two ways that meet on the centreline or a refuge island: join collinear pieces that
    share an end into one crosswalk, so it is painted, dropped and stop-barred as one, kerb to kerb."""
    out = list(cws)
    merged = True
    while merged:
        merged = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                a, b = list(out[i]["line"].coords), list(out[j]["line"].coords)
                for ra in (a, a[::-1]):
                    for rb in (b, b[::-1]):
                        if math.dist(ra[-1], rb[0]) > 0.6:
                            continue
                        ux, uy = ra[-1][0] - ra[0][0], ra[-1][1] - ra[0][1]
                        vx, vy = rb[-1][0] - rb[0][0], rb[-1][1] - rb[0][1]
                        if (ux * vx + uy * vy) < 0.94 * math.hypot(ux, uy) * math.hypot(vx, vy):
                            continue
                        c = {**out[i], "line": LineString([ra[0], rb[-1]]), "width": max(out[i]["width"], out[j]["width"]),
                             "signal": out[i]["signal"] or out[j]["signal"]}
                        out = [o for k, o in enumerate(out) if k not in (i, j)] + [c]
                        merged = True
                        break
                    if merged:
                        break
                if merged:
                    break
            if merged:
                break
    return out


def _reach_kerbs(line, major_b):
    """Carry an end that stops inside the kerbed carriageway (`major_b`: the major roads' carriageway + 0.3 m; an OSM
    crossing way drawn short of our kerb, or ending on the centreline) straight on to the kerb, if the kerb is within
    REACH m. An end near a corner can point along the other street, past the corner: it goes to the nearest kerb within
    CORNER_REACH m that is not behind it. Else leave it."""
    c = list(line.coords)
    edge = major_b.boundary
    for end, inner in ((0, 1), (-1, -2)):
        p = Point(c[end])
        if edge.distance(p) < 0.05 or not major_b.contains(p):
            continue
        ux, uy = c[end][0] - c[inner][0], c[end][1] - c[inner][1]
        d = math.hypot(ux, uy) or 1.0
        ray = LineString([c[end], (c[end][0] + ux / d * REACH, c[end][1] + uy / d * REACH)])
        hit = ray.intersection(edge)
        pts = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "Point"]
        if pts:
            q = min(pts, key=p.distance)
            c[end] = (q.x, q.y)
        elif edge.distance(p) <= CORNER_REACH:
            q = nearest_points(edge, p)[0]
            if (q.x - p.x) * ux + (q.y - p.y) * uy > -0.2 * d * p.distance(q):
                c[end] = (q.x, q.y)
    return LineString(c)


def _along_road(line, major, major_b):
    """A crossing way's piece that lies in the roadway from end to end and runs along the street instead of across it
    (OSM draws the walk beside a side road's mouth inside our wider carriageway): no crosswalk."""
    return major_b.buffer(-0.8).contains(line) and _parallel(line, major)


def _parallel(line, major):
    """Does it run along the nearest street (<30 deg), so that it crosses a mouth and not the street?"""
    m = line.interpolate(0.5, normalized=True)
    r = min(major, key=lambda r: r["line"].distance(m))
    s = r["line"].project(m)
    a, b = r["line"].interpolate(max(s - 2, 0)), r["line"].interpolate(min(s + 2, r["line"].length))
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    dot = abs((b.x - a.x) * (x1 - x0) + (b.y - a.y) * (y1 - y0))
    return dot > math.cos(math.radians(30)) * a.distance(b) * line.length


def _clear_of_kerb(c, major_carriage):
    """A crosswalk across a driveway or side road mouth runs along the street's sidewalk, not over its kerb: where OSM's
    line is too close to the kerb for the painted width, narrow it to MOUTH_W m and move it back behind the kerb."""
    line, w = c["line"], c["width"]
    if not c["mouth"] or line.distance(major_carriage) >= w / 2:
        return
    mid = line.interpolate(0.5, normalized=True)
    q = nearest_points(major_carriage, mid)[0]
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    nx, ny = -(y1 - y0) / line.length, (x1 - x0) / line.length
    side = 1.0 if (mid.x - q.x) * nx + (mid.y - q.y) * ny > 0 or major_carriage.contains(
        Point(mid.x - nx * 1.5, mid.y - ny * 1.5)) else -1.0
    w = min(w, MOUTH_W)
    for k in range(1, 26):
        moved = translate(line, nx * side * k * 0.1, ny * side * k * 0.1)
        if moved.buffer(w / 2, cap_style="flat").intersection(major_carriage).area < 0.05:
            c["line"], c["width"] = moved, w
            return


def build_streets(osm, clip, overrides, suppress, tactile_specs=()):
    roads = []   # {id, name, hw, line, prof, poly}
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if hw not in DRIVABLE or t.get("area") == "yes" or t.get("tunnel") not in (None, "no") \
                or t.get("layer", "0") not in ("0", "") or t.get("bridge") not in (None, "no"):
            continue
        if hw == "service" and t.get("service") in ("parking_aisle", "drive-through"):
            continue
        for wid, nodes in split_way_nodes(osm, w, SPLITS):
            line = osm.way_line({"nodes": nodes})
            if line is None or not line.intersects(clip):
                continue
            if t.get("oneway") == "-1":
                line = LineString(list(line.coords)[::-1])
            prof = road_profile(t, hw)
            line, prof = apply_road_overrides(wid, t.get("name"), line, prof, overrides)
            poly = line.buffer(prof["width"] / 2, cap_style="flat", join_style="round")
            roads.append({"id": wid, "name": t.get("name", ""), "hw": hw, "line": line, "prof": prof, "poly": poly,
                          "nodes": nodes, "tags": t})
    major = [r for r in roads if r["hw"] in MAJOR]
    carriage = unary_union([r["poly"] for r in roads])
    carriage = unary_union([round_corners(carriage), *BAYS]).intersection(clip)
    shapely.prepare(carriage)

    # junctions: node degree among major ways (interior occurrence counts 2, endpoint 1)
    deg, members = {}, {}
    for r in major:
        ns = r["nodes"]
        for k, n in enumerate(ns):
            deg[n] = deg.get(n, 0) + (1 if k in (0, len(ns) - 1) else 2)
            members.setdefault(n, []).append(r)
    junction_cuts = []
    for n, d in deg.items():
        if d >= 3 and osm.xy(n) is not None:
            rad = max(r["prof"]["width"] / 2 for r in members[n]) + 1.5
            junction_cuts.append(Point(osm.xy(n)).buffer(rad))
    junction_union = unary_union(junction_cuts) if junction_cuts else Polygon()

    # crosswalks
    crosswalks = []
    crossing_ways = [w for w in osm.ways.values() if w.get("tags", {}).get("footway") == "crossing"
                     or w.get("tags", {}).get("highway") == "crossing"]
    signal_nodes = [Point(osm.xy(n["id"])) for n in osm.nodes.values()
                    if n.get("tags", {}).get("highway") == "traffic_signals" and osm.xy(n["id"]) is not None]

    def crossing_style(t):
        m, c = t.get("crossing:markings"), t.get("crossing")
        if c in ("unmarked", "no") or m in ("no", "surface"):
            return None
        if m in ("lines", "dashes", "dots"):
            return "lines"
        if m in ("ladder", "ladder:skewed", "ladder:paired"):
            return "ladder"
        return "zebra"

    carriage_b = carriage.buffer(0.3)
    shapely.prepare(carriage_b)
    major_carriage = unary_union([r["poly"] for r in major])
    major_carriage = unary_union([round_corners(major_carriage), *BAYS]).intersection(clip)
    major_b = major_carriage.buffer(0.3)
    shapely.prepare(major_b)
    for w in crossing_ways:
        t = w["tags"]
        style = crossing_style(t)
        if style is None:
            continue
        line = osm.way_line(w)
        if line is None:
            continue
        signal = t.get("crossing") == "traffic_signals" or t.get("crossing_ref") == "pelican" or \
            any(osm.nodes.get(n, {}).get("tags", {}).get("crossing") == "traffic_signals" for n in w["nodes"])
        width = 3.0 if signal else 2.6
        for piece in _lines(line.intersection(carriage_b)):
            if piece.length < 0.5:
                continue
            # OSM sometimes maps one crossing twice (two ways over the same nodes, e.g. Margaret Morrison St at
            # Forbes): keep one crosswalk
            twin = next((c for c in crosswalks if c["line"].hausdorff_distance(piece) < 0.6), None)
            if twin is not None:
                twin["width"], twin["signal"] = max(twin["width"], width), twin["signal"] or signal
                continue
            crosswalks.append({"line": piece, "width": width, "style": style, "signal": signal})
    crosswalks = [c for c in _join_crossings(crosswalks) if c["line"].length >= 3.0]
    for c in crosswalks:
        c["line"] = _reach_kerbs(c["line"], major_b)
    covered = unary_union([c["line"].buffer(4) for c in crosswalks]) if crosswalks else Polygon()
    for n in osm.nodes.values():
        t = n.get("tags", {})
        if t.get("highway") != "crossing":
            continue
        style = crossing_style(t)
        p = osm.xy(n["id"])
        if style is None or p is None or covered.contains(Point(p)):
            continue
        r = next((r for r in major if n["id"] in r["nodes"]), None)
        if r is None:
            continue
        s = r["line"].project(Point(p))
        a, b = r["line"].interpolate(max(s - 0.5, 0)), r["line"].interpolate(min(s + 0.5, r["line"].length))
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1
        hw = r["prof"]["width"] / 2 + 0.2
        piece = LineString([(p[0] + dy / L * hw, p[1] - dx / L * hw), (p[0] - dy / L * hw, p[1] + dx / L * hw)])
        piece = _reach_kerbs(piece, major_b)
        signal = t.get("crossing") == "traffic_signals"
        crosswalks.append({"line": piece, "width": 3.0 if signal else 2.6, "style": style, "signal": signal})
    crosswalks = [c for c in crosswalks if not _along_road(c["line"], major, major_b)]
    for c in crosswalks:
        # "mouth": it crosses a driveway or side road beside the street, not the street itself
        inside = c["line"].intersection(major_carriage).length
        c["mouth"] = inside < 1.0 or (inside < 0.9 * c["line"].length and _parallel(c["line"], major))
        _clear_of_kerb(c, major_carriage)
        c["poly"] = c["line"].buffer(c["width"] / 2, cap_style="flat")

    # lane lines, stop bars, lane-use arrows (pipeline/road_paint.py)
    markings = road_paint.build(osm, major, crosswalks, signal_nodes, clip, LANDSCAPE_DIR)

    # curbs: the edge of the major carriageway, closed with CORNER_R so junctions get rounded corner
    # returns. One continuous kerb per edge run: crosswalks and driveway mouths (minor drivable ways
    # joining it) drop it flush instead of cutting it, so there are no gaps, overlaps or loose ends
    # except where a building or a spec suppression zone really interrupts it.
    buildings = [osm.way_polygon(w) for w in osm.ways.values() if "building" in w.get("tags", {})]
    cuts = [p for p in buildings if p is not None]
    cuts += [poly for poly, what in suppress if "curbs" in what]
    cuts.append(clip.exterior.buffer(0.05))   # the AOI edge is not a kerb
    # nor is the end of the carriageway where the road runs on onto a bridge (build_bridges.py draws the deck, and cuts
    # the kerbs under the stretch it carries past the OSM node)
    for w in osm.ways.values():
        t = w.get("tags", {})
        if t.get("highway") in DRIVABLE and t.get("bridge") not in (None, "no"):
            line = osm.way_line(w)
            if line is not None:
                cuts.append(line.buffer((parse_length(t.get("width")) or HIGHWAY_WIDTH.get(t["highway"], 8.0)) / 2 + 1.5))
    edge = major_carriage.boundary.difference(unary_union(cuts)) if cuts else major_carriage.boundary
    zones = [(c["poly"].buffer(DROP_PAD, cap_style="flat"), "crosswalk") for c in crosswalks if not c["mouth"]]
    zones += [(r["poly"].buffer(DROP_PAD), "driveway") for r in roads if r["hw"] not in MAJOR]
    tree = shapely.STRtree([z[0] for z in zones])
    tactile_specs = unary_union(list(tactile_specs)).buffer(2.0) if tactile_specs else Polygon()
    curbs, pads = [], []
    for piece in _lines(shapely.line_merge(edge)):
        if piece.length < 1.5:
            continue
        piece = piece.simplify(0.05)
        closed = piece.is_ring
        # orient: roadway on the left
        mid = piece.interpolate(0.5, normalized=True)
        a, b = piece.interpolate(max(piece.project(mid) - 0.2, 0)), piece.interpolate(min(piece.project(mid) + 0.2, piece.length))
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1
        if not major_carriage.contains(Point(mid.x - dy / d * 0.6, mid.y + dx / d * 0.6)):
            piece = LineString(list(piece.coords)[::-1])
        line = LineString(_round_path(piece))
        c = {"path": _round_path(line)}
        if closed:
            c["closed"] = True
        drops = _drop_intervals(line, zones, tree) if zones else []
        if drops:
            c["drops"] = drops
        curbs.append(c)
        # tactile warning pads behind crosswalk kerb ramps
        for s0, s1, kind in drops:
            if kind != "crosswalk" or s1 - s0 < 1.2:
                continue
            sm, half = (s0 + s1) / 2, min((s1 - s0) / 2 - DROP_PAD, 1.6)
            sub = substring(line, max(sm - half, 0), min(sm + half, line.length))
            if sub.length < 0.8 or tactile_specs.intersects(sub):
                continue
            # roadway on the left, so the sidewalk is on the right (negative offset in shapely)
            back = sub.offset_curve(-(TACTILE_BACK + TACTILE_DEPTH / 2))
            if back.is_empty or back.geom_type != "LineString":
                continue
            pad = back.buffer(TACTILE_DEPTH / 2, cap_style="flat")
            if pad.area > 0.3:
                ang = math.degrees(math.atan2(sub.coords[-1][1] - sub.coords[0][1], sub.coords[-1][0] - sub.coords[0][0]))
                pads.append((pad, ang % 180))

    # fixtures: manholes in lanes, storm drains at the curb
    fixtures = []
    for r in major:
        L = r["line"].length
        lw = r.get("lane_w", 3.2)
        u0 = r.get("lane_u0", -r["prof"]["width"] / 2)
        s = 18 + 30 * _hash(r["id"], "m")
        k = 0
        while s < L:
            lane = int(_hash(r["id"], k) * max(r["prof"]["lf"] + r["prof"]["lb"], 1))
            u = u0 + (lane + 0.5) * lw + (_hash(r["id"], k, "j") - 0.5) * 0.8
            p = r["line"].interpolate(s)
            q = r["line"].interpolate(min(s + 0.5, L))
            dx, dy = q.x - p.x, q.y - p.y
            d = math.hypot(dx, dy) or 1
            pt = (p.x + dy / d * u, p.y - dx / d * u)
            if clip.contains(Point(pt)) and not junction_union.contains(Point(pt)):
                fixtures.append({"type": "manhole", "x": round(pt[0], 2), "y": round(pt[1], 2), "heading": 0})
            s += 35 + 40 * _hash(r["id"], k, "s")
            k += 1
    for k, c in enumerate(curbs):
        line = LineString(c["path"])
        s = 6 + 10 * _hash("d", k)
        while s < line.length - 2:
            if any(a - 1.0 <= s <= b + 1.0 for a, b, _ in c.get("drops", [])):
                s += 3.0
                continue
            p, q = line.interpolate(s), line.interpolate(min(s + 0.5, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            d = math.hypot(dx, dy) or 1
            fixtures.append({"type": "drain", "x": round(p.x - dy / d * 0.45, 2), "y": round(p.y + dx / d * 0.45, 2),
                             "heading": round(math.degrees(math.atan2(dx, dy)), 1)})
            s += 55 + 20 * _hash("d", k, s)

    # spec suppression zones
    def keep(what, geom):
        return not any(w_ in what_set and poly.intersects(geom) for poly, what_set in suppress for w_ in (what,))

    out = {
        "roads": [{"id": r["id"], "name": r["name"], "cls": r["hw"], "width": r["prof"]["width"],
                   "lanes": [r["prof"]["lb"], r["prof"]["lf"]], "path": _round_path(r["line"].simplify(0.1)),
                   **({"override": r["prof"]["override"]} if "override" in r["prof"] else {})} for r in major],
        "markings": [m for m in markings if keep("markings", LineString(m["path"]).interpolate(0.5, normalized=True))],
        "crosswalks": [{"a": _round_path(c["line"])[0], "b": _round_path(c["line"])[-1], "width": c["width"], "style": c["style"]}
                       for c in crosswalks if keep("crosswalks", c["line"].interpolate(0.5, normalized=True))],
        "curbs": curbs,   # suppression zones already cut them
        "fixtures": [f for f in fixtures if keep("fixtures", Point(f["x"], f["y"]))],
    }
    ctx = {"major": major, "roads": roads, "crosswalks": crosswalks, "buildings": buildings}
    return out, carriage, pads, major_carriage, ctx


def trim_mouths(streets, kerbed, band, spec_walks):
    """A crosswalk across a driveway or side road mouth ends where the walks begin: OSM's crossing way (or its node)
    often runs on over the sidewalk. Returns the painted areas of these crosswalks."""
    walks, out = unary_union([band, spec_walks]), []
    for cw in streets["crosswalks"]:
        line = LineString([cw["a"], cw["b"]])
        if line.length < 1 or line.intersection(kerbed).length >= 1.0:
            continue
        free = line.difference(walks)
        run = max(getattr(free, "geoms", [free]), key=lambda g: g.length)
        if run.length >= 3.0 and run.length < line.length - 0.6:
            a, b = sorted(line.project(Point(c)) for c in (run.coords[0], run.coords[-1]))
            line = substring(line, max(a - 0.2, 0), min(b + 0.2, line.length))
            cw["a"], cw["b"] = ([round(v, 2) for v in c] for c in (line.coords[0], line.coords[-1]))
        out.append(line.buffer(cw["width"] / 2 + 0.1, cap_style="flat"))
    return out


def onto_sidewalk(streets, roads, kerbed, band):
    """A crosswalk across a driveway or side road mouth (no major carriageway under it) runs along the street's
    sidewalk. OSM often draws it a few metres off the kerb, where its old sidewalk line ran; the generated sidewalk is
    paved through the mouth along the kerb, so such a crosswalk landed on the lawn beside it. Where neither end lands
    on the sidewalk band and the band runs alongside within KERB_NEAR m, the crosswalk is moved onto the band's centre
    line and re-cut to the minor carriageway it crosses."""
    minor = unary_union([r["poly"] for r in roads if r["hw"] not in MAJOR]).buffer(0.3)
    n = 0
    for cw in streets["crosswalks"]:
        line = LineString([cw["a"], cw["b"]])
        if line.length < 1:
            continue
        ux, uy = (line.coords[1][0] - line.coords[0][0]) / line.length, (line.coords[1][1] - line.coords[0][1]) / line.length
        if line.intersection(kerbed).length >= 1.0:
            continue
        ends = [Point(cw["a"][0] - ux * 0.5, cw["a"][1] - uy * 0.5), Point(cw["b"][0] + ux * 0.5, cw["b"][1] + uy * 0.5)]
        if any(band.distance(e) < 0.2 for e in ends):
            continue
        m = line.interpolate(0.5, normalized=True)
        if band.distance(m) < 0.05:
            continue
        shift = None
        for sg in (1, -1):   # the band beside it, on either side
            nx, ny = -uy * sg, ux * sg
            ray = LineString([(m.x, m.y), (m.x + nx * KERB_NEAR, m.y + ny * KERB_NEAR)])
            hit = ray.intersection(band)
            segs = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "LineString" and g.length > 0.8]
            if segs:
                seg = min(segs, key=lambda g: g.distance(m))
                d = m.distance(seg.interpolate(0.5, normalized=True))
                if shift is None or d < shift[0]:
                    shift = (d, nx, ny)
        if shift is None or shift[0] < 0.3:
            continue
        d, nx, ny = shift
        moved = translate(line, nx * d, ny * d)
        if any(band.distance(moved.interpolate(moved.length / 2 + o)) > 0.05 for o in (-1.0, 0.0, 1.0)):
            continue   # the band does not run along it there
        if moved.intersection(kerbed.buffer(0.6)).length > 0.3:
            continue   # it would lie over the kerb
        c = list(moved.coords)
        long = LineString([(c[0][0] - ux * 4, c[0][1] - uy * 4), (c[1][0] + ux * 4, c[1][1] + uy * 4)])
        mid = moved.interpolate(0.5, normalized=True)
        pieces = [g for g in _lines(long.intersection(minor)) if g.length >= 2.0]
        if not pieces:
            continue
        piece = min(pieces, key=lambda g: g.distance(mid))
        if piece.distance(mid) > 0.5:
            continue
        cw["a"], cw["b"] = _round_path(piece)[0], _round_path(piece)[-1]
        n += 1
    return n


KERB_NEAR = 6.0


def main():
    osm = OsmData()
    clip = box(*aoi_rect(rasters.PAD))
    feats = []

    natural, hard = [], []

    def add(cls, geom, angle=None):
        if cls in NATURAL:
            natural.append((cls, geom))   # added last, grown under the paving next to it (see below)
            return
        hard.append(geom)
        put(cls, geom, angle)

    def put(cls, geom, angle=None):
        geom = geom.intersection(clip)
        for p in polygons_of(geom):
            if p.area < 0.5:
                continue
            p = orient(p.simplify(0.1), 1.0)
            rings = [list(p.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in p.interiors]
            f = {"cls": cls, "rings": [[[round(x, 2), round(y, 2)] for x, y in r] for r in rings]}
            a = principal_angle(p) if angle is None else round(angle % 180, 1)
            if a:
                f["angle"] = a
            feats.append(f)

    overrides, suppress, tactile_specs = load_street_specs()
    paths_table = campus_paths.load_table()
    streets, carriage, pads, kerbed, ctx = build_streets(osm, clip, overrides, suppress, tactile_specs)
    shapely.prepare(kerbed)
    add("road", carriage, 0)
    # structured street sidewalks along the kerbs (pipeline/sidewalks.py); the OSM footways they replace are dropped
    sw = sidewalks.build(osm, streets["curbs"], ctx["major"], ctx["roads"], ctx["crosswalks"], kerbed, ctx["buildings"], clip)
    for poly, ang in sw.pieces:
        add("sidewalk", poly, ang)
    streets["sidewalks"] = sw.model
    n_moved = onto_sidewalk(streets, ctx["roads"], kerbed, sw.band)
    spec_walks = sidewalks.spec_zones(paving_only=True)
    mouths = trim_mouths(streets, kerbed, sw.band, sidewalks.spec_zones(paving_only=True, but={"asphalt", "cobble", "setts", "gravel"}))
    for g in mouths:   # the driveway's flare under the paint, where the drive is drawn narrower than its crosswalk
        add("asphalt", g.difference(unary_union([kerbed, carriage, sw.band, spec_walks])))
    for pad, ang in pads:
        add("tactile", pad, ang)
    plazas = []   # OSM paved areas, which the walks join like any other paving

    for w in osm.ways.values():
        t = w.get("tags", {})
        if "building" in t or "building:part" in t:
            continue
        cls = classify_area(t)
        hw = t.get("highway")
        if cls and w["nodes"][0] == w["nodes"][-1]:
            g = osm.way_polygon(w)
            if g is not None:
                add(cls, g)
                if cls == "paved_area":
                    plazas.append(g)
        elif hw in HIGHWAY_WIDTH and hw not in campus_paths.WALKS and t.get("area") != "yes" \
                and t.get("tunnel") not in ("yes", "building_passage") and t.get("layer", "0") in ("0", ""):
            if hw in DRIVABLE and not (hw == "service" and t.get("service") in ("parking_aisle", "drive-through")):
                continue  # part of the carriageway union
            line = osm.way_line(w)
            if line is None:
                continue
            width = parse_length(t.get("width")) or HIGHWAY_WIDTH[hw]
            add("road", line.buffer(width / 2, cap_style="flat", join_style="round"), 0)
    # campus walks (pipeline/campus_paths.py): one crisp strip network, corrected by data/campus_paths.json
    walks = campus_paths.osm_walks(osm, paths_table)
    specs = sidewalks.spec_zones()
    spec_polys = list(polygons_of(specs))
    spec_tree = shapely.STRtree(spec_polys)
    for wk in walks:
        # a crossing way's tail behind the kerb is part of the OSM sidewalk network the band replaces, like the sidewalks
        wk.parts = [wk.line] if wk.kind == "steps" else sw.leftover(wk.line)
    bld_union = unary_union([b for b in ctx["buildings"] if b is not None and not b.is_empty])
    paving = unary_union([sw.band, sidewalks.spec_zones(paving_only=True), *plazas,
                          *[g for g, _, _ in campus_paths.areas(paths_table)]])
    joins = campus_paths.connect(walks, paving, unary_union([bld_union, kerbed]), bld_union, kerbed)
    lots = [osm.relation_polygon(r) for r in osm.rels.values()
            if r.get("tags", {}).get("type") == "multipolygon" and "building" not in r["tags"] and classify_area(r["tags"]) == "parking"]
    drives = unary_union([carriage, *[g for g in lots if g is not None],
                          *[Polygon(f["rings"][0], f["rings"][1:]).buffer(0) for f in feats if f["cls"] == "parking"]])
    shapely.prepare(drives)
    pieces = []
    for g, lcls, ang, width, crossing in campus_paths.strips(walks):
        # paths and sidewalks stop at the kerb line: the carriageway (and its crosswalk paint)
        # runs right up to the curb instead of paving spilling past it into the road. A footway
        # mapped partly inside the carriageway (OSM offset) is a sidewalk along the kerb: it keeps
        # its paving, moved behind the curb (a band up to width + 0.5 m deep from the kerb line).
        if kerbed.intersects(g):
            if not crossing and g.intersection(kerbed).area > 1.0:
                local = kerbed.intersection(g.buffer(2 * width + 1.0, join_style="mitre").envelope)
                band = local.buffer(width + 0.5).difference(local)
                g = g.union(g.buffer(width, join_style="mitre").intersection(band))
            g = g.difference(kerbed)
            if g.geom_type == "MultiPolygon":
                # a corner of a strip that ends in the roadway pokes out past the far kerb: not a walk
                g = unary_union([p for p in g.geoms if p.area >= 1.0])
        g = sw.cut(g)   # paths join the street sidewalk at its edge
        near = [spec_polys[k] for k in spec_tree.query(g) if spec_polys[k].intersects(g)]
        if near:
            # and stop at the hand-landscaped surfaces (drawn over them anyway): their edges meet exactly, with no
            # sliver of walk showing beside a spec's own paving or lawn
            g = shapely.difference(shapely.make_valid(g), unary_union(near), grid_size=0.01)
        if crossing and lcls == "asphalt":
            # OSM's crossing way runs on behind the kerb to the sidewalk's middle: asphalt on the roadway, walk beyond it
            pieces.append([lcls, g.intersection(drives), ang, width])
            lcls, g = "sidewalk", g.difference(drives)
        pieces.append([lcls, g, ang, width])
    stairs = [osm.way_line(w) for w in osm.ways.values() if w.get("tags", {}).get("highway") == "steps"]
    n_beside, n_nubs = campus_paths.tidy(pieces, spec_walks, unary_union([sw.band, *plazas]), carriage,
                                         unary_union([bld_union, *[s for s in stairs if s is not None]]))
    for lcls, g, ang, _ in pieces:
        add(lcls, g, ang)
    for g, lcls, ang in campus_paths.areas(paths_table):
        add(lcls, sw.cut(g.difference(kerbed)), ang)
    for r in osm.rels.values():
        t = r.get("tags", {})
        if t.get("type") == "multipolygon" and "building" not in t:
            cls = classify_area(t)
            if cls:
                g = osm.relation_polygon(r)
                if g is not None:
                    add(cls, g)
    # Natural ground (lawns, woods) reaches under the paving drawn over it: an OSM lawn edge that stops a few cm short
    # of a walk's edge (or a few cm inside it) would otherwise leave a sliver of the base ground, or a second edge,
    # within a texel of the walk's edge and spoil its sharp line in the ground map (src/groundcover.ts).
    paved = unary_union(hard).buffer(NATURAL_REACH, join_style="mitre")
    for cls, g in natural:
        put(cls, g.union(g.buffer(NATURAL_REACH, join_style="mitre").intersection(paved)))
    feats.sort(key=lambda f: ORDER.index(f["cls"]))
    (OUT / "ground.json").write_text(json.dumps({"features": feats}, separators=(",", ":")))
    (OUT / "streets.json").write_text(json.dumps(streets, separators=(",", ":")))
    counts = {}
    for f in feats:
        counts[f["cls"]] = counts.get(f["cls"], 0) + 1
    print(f"ground: {len(feats)} features {counts}")
    n_drops = sum(len(c.get("drops", [])) for c in streets["curbs"])
    kerb_m = sum(LineString(c["path"]).length for c in streets["curbs"])
    print(f"streets: {len(streets['roads'])} roads, {len(streets['markings'])} markings, {len(streets['crosswalks'])} crosswalks, "
          f"{len(streets['curbs'])} curbs ({kerb_m:.0f} m, {n_drops} drops, {len(pads)} tactile pads), {len(streets['fixtures'])} fixtures")
    print(f"sidewalks: {sw.stats}")
    print(f"walk joins: {joins}; driveway crosswalks moved onto the sidewalk line: {n_moved}; "
          f"leftovers beside a spec's walk: {n_beside}, stubs: {n_nubs}")
    for r in streets["roads"]:
        if r["name"] and "override" in r:
            print(f"  road override [{r['override']}]: {r['name']} way {r['id']} width {r['width']}")


if __name__ == "__main__":
    main()
