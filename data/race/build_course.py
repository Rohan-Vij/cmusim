"""Build data/race/course.json: the Sweepstakes (CMU buggy) course from OSM street centre lines + the lidar DEM.

Run from pipeline/ (it uses the pipeline's config, the AOI's OSM extract and the DEM tiles in data/raw/lidar):
    cd pipeline && uv run python ../data/race/build_course.py [--check]

The route is a chain of OSM ways (ROUTE, in race direction). Each way is cut at the node it shares with the next
one, the joined polyline is smoothed at the corners (OSM vertices are angular), resampled every STEP m, and its
ground height read from the DEM. Section boundaries (start, hills, chute, finish) are distances along that line,
anchored on published lengths and landmarks (see data/race/NOTES.md). `--check` prints the elevation profile next
to the published per-hill elevation changes.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
from config import OSM_RAW, to_wgs  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "course.json"
STEP = 2.0  # m between centre-line samples
FILLET_R = 18.0  # m, the tightest line a buggy takes through a junction node (the Chute)
FT = 0.3048

# (OSM way id, street, travelled in way direction?) in race order. 27630527 is entered at a middle node
# (1413950091 joins it there) and 1548200022 runs past the finish to the Tech St junction.
ROUTE = [
    (264432818, "Tech Street", False),       # Margaret Morrison St -> top of Tech St (Hill 1)
    (11698857, "Tech Street", False),        # top of Tech St -> Schenley Dr (Hill 2 crest)
    (294921196, "Schenley Drive", False),    # down Schenley Dr, west (Hill 2 end, freeroll begins)
    (714792792, "Schenley Drive", True),     # freeroll, the long left-hand sweep
    (714793939, "Schenley Drive", True),     # right turn north at the bottom of Flagstaff Hill
    (1413950091, "Schenley Drive", True),
    (27630527, "Schenley Drive", False),     # north along the park
    (24931539, "Schenley Drive", True),      # inbound carriageway beside Flagstaff Hill, down to the Chute
    (11838419, "Frew Street", False),        # the Chute: sharp right onto Frew St
    (1022073978, "Frew Street", False),      # past Scaife Hall to Porter Hall (Window 0)
    (296429762, "Frew Street", False),       # Porter Hall, Baker Hall (Hills 3, 4)
    (1548200022, "Frew Street", False),      # Baker Hall, Hunt Library, CFA (Hill 5) -> finish
]

# Road widths (m) for the course corridor, from public/data/streets.json (pipeline widths) with a floor of 6 m:
# buggies use the whole closed road. The inbound Schenley Dr carriageway is one 3.9 m lane plus shoulders.
MIN_WIDTH = 6.0

# Published lengths (cmubuggy.org/reference/course) and the rulebook's (CMUBuggy/rules, CourseDescription.tex and
# Definitions.tex). The hills' lengths are only checked against (--check): the lines hang on the landmarks below.
HILL1 = 365 * FT   # start line (Lane 1) -> Hill 1 end line
HILL2 = 211 * FT   # the BAA's Hill 2: pushers let go 195-207 m along (the legal zone runs on to the monument)
HILL3 = 223 * FT   # Window 0 -> Hill 3 end line
HILL4 = 404 * FT
HILL5 = 544 * FT
ZONE = 45 * FT     # each transition zone: from a hill's end line to a line 45 ft further on
LANE = 7 * FT      # the three lanes on Hills 1 and 2, 7 ft wide each
STAGGER = 6 * FT   # Lane 2's start and T12 lines are 6 ft further along than Lane 1's, Lane 3's 12 ft
PUBLISHED_DZ = {"hill1": 27 * FT, "hill2": 0.0, "freeroll": -52 * FT, "hill3": 20 * FT, "hill4": 20 * FT,
                "hill5": 9 * FT}

# Rule landmarks in the local frame (pipeline/config.py; data/race/RESEARCH.md "Course corrections"). The rulebook
# measures every painted line from a building corner or door, so the section boundaries hang on these.
HOA_TOWER_NORTH = (273.4, -471.6)  # Hall of the Arts SE stair tower, north edge (OSM way 1002857138)
HILL1_PAST_HOA = 4.39              # Hill 1 ends 14 ft 5 in south of it
CHUTE_APEX = (-228.0, -468.0)      # Schenley Dr / Frew St node, the Chute's right turn
WINDOW_0 = (-121.0, -390.0)        # Porter / Scaife driveway edge on Frew St: end of the Chute ("Window 0")
WINDOW_1_PAST_0 = 0.2              # Window n = Window 1 + 3.6 (n - 1): Porter's west wing, 11 bays at a 3.6 m pitch
WINDOW_PITCH = 3.6
HILL3_PICKUP_WINDOW = 11           # the "latest pickup" used as Hill 3's section start (the real pickup is dynamic)
PORTER_SPINE = (-72.7, -404.5)     # Porter Hall's spine door (OSM 9255060570), its axis on the centre line
HILL3_PAST_DOOR = 60 * FT          # Hill 3 ends 60 ft east of it
BAKER_GABLE = (103.4, -421.3)      # Baker Hall's easternmost face (blender/reference/baker_hall NOTES, u 209.2)
HILL4_BEFORE_GABLE = 60 * FT       # Hill 4 ends 60 ft west of it
HOA_TOWER_WEST = (259.7, -478.2)   # west face of the Hall of the Arts SE stair-tower block
FINISH_BEFORE_TOWER = 19.5 * FT    # the finish line is 19 ft 6 in west of it
RELEASE_CROSSWALK = 270186904      # Schenley Dr ladder crosswalk: the latest usual Hill 2 release
DIRT_PATH = 346090832              # gravel path from Schenley Dr to Circuit Rd; the lanes end 58 ft before it
LANES_END_BEFORE_PATH = 58 * FT
BIGELOW = (-144.5, -533.0)         # Bigelow monument (OSM node 303455197): the legal Hill 2 / Hill 3 line (unpainted)
FREW_CROSSWALK = 270624664         # Frew St crosswalk past the Chute: the bale walls run a little beyond it
SCAIFE_DRIVEWAY = 13419336561      # Frew St crossing at the Scaife Hall driveway (closed on Raceday)
TECH_FREW = 104683082              # top of Tech St at Frew St
TECH_SCHENLEY = 104683076          # Tech St meets Schenley Dr (the crest)
# Lane 1's right edge from the right-hand curb (CourseDescription.tex "Lanes"): 6 ft 6 in on Tech St, 4 ft at the
# closest point about halfway between Frew St and Schenley Dr, 8 ft on Schenley Dr
LANE_EDGE_TECH, LANE_EDGE_PINCH, LANE_EDGE_SCHENLEY = 6.5 * FT, 4 * FT, 8 * FT
# Road closures (CommonRaceFreeroll.tex "Barricades"): (junction node, side way, where). A Type III barricade
# stands across each side street just off the course. The bridge's leaves its north lane open: a buggy that misses
# the Chute runs straight on across the bridge.
CLOSURES = [
    (104683089, 11851716, "Margaret Morrison St at Tech St"),
    (104683089, 911074100, "Margaret Morrison St at Tech St"),
    (104683082, 264432817, "Frew St east of Tech St"),
    (104683076, 11734056, "Schenley Dr east of Tech St"),
    (105058010, 1317034674, "West Circuit Rd at Schenley Dr"),
    (2766492992, 1463037766, "Panther Hollow Rd at Schenley Dr"),
    (270927856, 374792903, "Schenley Bridge (north lane left open)"),
    (270927856, 311537787, "Frew St Extension at the Chute"),
]


def load_ways():
    data = json.loads(OSM_RAW.read_text())
    nodes = {e["id"]: e for e in data["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in data["elements"] if e["type"] == "way"}
    return nodes, ways


def chain(nodes, ways):
    """Node id sequence of the route, each way cut at the node it shares with the next."""
    seqs = []
    for wid, _, fwd in ROUTE:
        if wid not in ways:
            raise SystemExit(f"way {wid} missing from {OSM_RAW} (AOI too small? run fetch_osm.py --force)")
        ns = list(ways[wid]["nodes"])
        seqs.append(ns if fwd else ns[::-1])
    out = []
    for k, seq in enumerate(seqs):
        if k > 0:
            # enter at the node shared with the previous way (the last node so far)
            entry = out[-1]
            if entry not in seq:
                raise SystemExit(f"way {ROUTE[k][0]} does not touch node {entry}")
            seq = seq[seq.index(entry) + 1:]
        if k + 1 < len(seqs):
            nxt = set(seqs[k + 1])
            # leave at the first node shared with the next way (after the entry)
            cut = next((i for i, n in enumerate(seq) if n in nxt), None)
            if cut is None:
                raise SystemExit(f"way {ROUTE[k][0]} does not meet way {ROUTE[k + 1][0]}")
            seq = seq[:cut + 1]
        out.extend(seq)
    return out


def chaikin(pts, passes=3):
    """Corner cutting with the end points kept; turns OSM's angular vertices into drivable curves."""
    p = np.asarray(pts, dtype=float)
    for _ in range(passes):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q.append(0.75 * a + 0.25 * b)
            q.append(0.25 * a + 0.75 * b)
        q.append(p[-1])
        p = np.array(q)
    return p


def simplify(pts, tol=1.2):
    """Ramer-Douglas-Peucker: drops the short kinks OSM keeps at junctions so the fillets get long enough arms."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    ab = b - a
    L = np.hypot(*ab) or 1e-9
    d = np.abs(ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / L
    k = int(np.argmax(d))
    if d[k] <= tol:
        return np.array([a, b])
    return np.vstack([simplify(p[:k + 1], tol)[:-1], simplify(p[k:], tol)])


def merge_short(p, min_len=12.0):
    """A short segment between two longer ones (a junction's kink) becomes one corner: the two neighbours'
    lines are extended to their intersection."""
    p = [np.asarray(q, dtype=float) for q in p]
    k = 1
    while k < len(p) - 2:
        a, b, c, d = p[k - 1], p[k], p[k + 1], p[k + 2]
        if np.hypot(*(c - b)) < min_len and np.hypot(*(b - a)) > min_len and np.hypot(*(d - c)) > min_len:
            u, v = b - a, d - c
            den = u[0] * v[1] - u[1] * v[0]
            if abs(den) > 1e-6:
                t = ((c[0] - a[0]) * v[1] - (c[1] - a[1]) * v[0]) / den
                x = a + u * t
                if np.hypot(*(x - b)) < 3 * min_len:
                    p[k:k + 2] = [x]
                    continue
        k += 1
    return np.array(p)


def fillet(pts, radius=FILLET_R, min_turn_deg=8.0):
    """Replace sharp vertices with circular arcs of `radius` (tangent lengths capped by the free part of the incoming
    segment and half the outgoing one). OSM puts street junctions on single nodes; a buggy takes the Chute on an arc, not a corner."""
    p = [np.asarray(q, dtype=float) for q in pts]
    out = [p[0]]
    for k in range(1, len(p) - 1):
        a, v, b = out[-1], p[k], p[k + 1]
        u1, u2 = v - a, b - v
        l1, l2 = np.hypot(*u1), np.hypot(*u2)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        u1, u2 = u1 / l1, u2 / l2
        turn = math.acos(max(-1.0, min(1.0, float(u1 @ u2))))
        if math.degrees(turn) < min_turn_deg:
            out.append(v)
            continue
        t = min(radius * math.tan(turn / 2), 0.95 * l1, 0.5 * l2)
        r = t / math.tan(turn / 2)
        p0, p1 = v - u1 * t, v + u2 * t
        # arc centre on the inside of the turn
        side = 1.0 if (u1[0] * u2[1] - u1[1] * u2[0]) > 0 else -1.0
        n = np.array([-u1[1], u1[0]]) * side
        c = p0 + n * r
        a0 = math.atan2(*(p0 - c)[::-1])
        a1 = math.atan2(*(p1 - c)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        m = max(2, int(abs(da) * r / 1.0))
        for i in range(m + 1):
            ang = a0 + da * i / m
            out.append(c + r * np.array([math.cos(ang), math.sin(ang)]))
    out.append(p[-1])
    return np.array(out)


def resample(p, step):
    seg = np.hypot(*(p[1:] - p[:-1]).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = int(cum[-1] // step) + 1
    d = np.linspace(0, (n - 1) * step, n)
    x = np.interp(d, cum, p[:, 0])
    y = np.interp(d, cum, p[:, 1])
    return np.stack([x, y], 1), d


def project(line, d, pt):
    """(s, lat) of the point nearest to pt on the sampled line (between samples; lat + = left of travel)."""
    a, b = line[:-1], line[1:]
    ab = b - a
    l2 = np.maximum((ab ** 2).sum(1), 1e-12)
    t = np.clip(((pt[0] - a[:, 0]) * ab[:, 0] + (pt[1] - a[:, 1]) * ab[:, 1]) / l2, 0, 1)
    px, py = a[:, 0] + ab[:, 0] * t, a[:, 1] + ab[:, 1] * t
    k = int(np.argmin(np.hypot(px - pt[0], py - pt[1])))
    lat = (ab[k, 0] * (pt[1] - py[k]) - ab[k, 1] * (pt[0] - px[k])) / math.sqrt(l2[k])
    return float(d[k] + t[k] * (d[k + 1] - d[k])), float(lat)


def dem_sampler():
    """Bilinear ground height (NAVD88 m) from the USGS 0.5 m OPR DEM tiles in data/raw/lidar (any AOI)."""
    import rasterio
    from pyproj import CRS, Transformer
    from config import LIDAR_DIR, LOCAL_CRS
    tiles = []
    for p in sorted(LIDAR_DIR.glob("USGS_OPR_*.tif")):
        with rasterio.open(p) as src:
            band = src.read(1).astype("float64")
            if src.nodata is not None:
                band[band == src.nodata] = np.nan
            band[band < -1000] = np.nan
            tiles.append((src.transform, band))
    if not tiles:
        raise SystemExit("no DEM tiles in data/raw/lidar: run pipeline/fetch_lidar.py")
    to_utm = Transformer.from_crs(LOCAL_CRS, CRS.from_epsg(6346), always_xy=True)

    def h(x, y):
        e, n = to_utm.transform(x, y)
        for tr, band in tiles:
            c, r = ~tr * (e, n)
            c -= 0.5
            r -= 0.5
            if not (-1 <= c <= band.shape[1] and -1 <= r <= band.shape[0]):
                continue
            # clamp: the half pixel between two tiles' centre rows is read from the nearer tile's edge
            c = min(max(c, 0.0), band.shape[1] - 1.000001)
            r = min(max(r, 0.0), band.shape[0] - 1.000001)
            i, j = int(c), int(r)
            if True:
                tx, ty = c - i, r - j
                a, b, cc, d = band[j, i], band[j, i + 1], band[j + 1, i], band[j + 1, i + 1]
                v = (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty
                if not np.isnan(v):
                    return float(v)
        raise SystemExit(f"no DEM coverage at ({x:.1f}, {y:.1f})")

    return h


def widths_for(line, d, nodes, ways):
    """Course width per sample: the pipeline width of the nearest route way (public/data/streets.json)."""
    streets = json.loads((HERE.parents[1] / "public" / "data" / "streets.json").read_text())
    width = {r["id"]: r["width"] for r in streets["roads"]}
    from config import to_local
    segs = []
    for wid, _, _ in ROUTE:
        pts = [to_local(nodes[n]["lon"], nodes[n]["lat"]) for n in ways[wid]["nodes"]]
        segs.append((max(MIN_WIDTH, width.get(wid, MIN_WIDTH)), np.array(pts)))
    out = []
    for x, y in line:
        best, bw = 1e9, MIN_WIDTH
        for w, pts in segs:
            dd = np.min(np.hypot(pts[:, 0] - x, pts[:, 1] - y)) if len(pts) < 3 else min(
                _seg_dist(x, y, a, b) for a, b in zip(pts[:-1], pts[1:]))
            if dd < best:
                best, bw = dd, w
        out.append(bw)
    return out


def _seg_dist(x, y, a, b):
    ab = b - a
    t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / max(1e-9, ab @ ab), 0, 1)
    return math.hypot(x - a[0] - ab[0] * t, y - a[1] - ab[1] * t)


def bale_runs(line, d, w, s0, s1, side, junctions, gap=0.42, min_run=3.0, reach=30.0):
    """[from, to] runs (m) of a bale wall `gap` m outside the course edge on `side` (+1 left, -1 right) between s0
    and s1, broken wherever the wall would stand on another street's asphalt, or on its way through a junction with
    the course (a side street ending on a route node, `junctions`, carried on `reach` m into the junction): the
    Chute's outside wall stops at the Schenley Bridge, so a buggy that misses the turn runs on across the bridge."""
    streets = json.loads((HERE.parents[1] / "public" / "data" / "streets.json").read_text())
    route = {wid for wid, _, _ in ROUTE}
    roads = []
    for r in streets["roads"]:
        if r["id"] in route or len(r["path"]) < 2:
            continue
        p = np.array(r["path"], dtype=float)
        for end, nxt in ((0, 1), (-1, -2)):
            if min(math.hypot(p[end][0] - jx, p[end][1] - jy) for jx, jy in junctions) < 1.0:
                u = p[end] - p[nxt]
                u /= np.hypot(*u) or 1
                ext = p[end] + u * reach
                p = np.vstack([ext[None], p]) if end == 0 else np.vstack([p, ext[None]])
        roads.append((r["width"] / 2, p))
    runs, cur = [], None
    for sv in np.arange(s0, s1 + 1e-6, 0.5):
        x, y = float(np.interp(sv, d, line[:, 0])), float(np.interp(sv, d, line[:, 1]))
        k = min(len(d) - 2, int(sv // STEP))
        tx, ty = line[k + 1] - line[k]
        n = math.hypot(tx, ty) or 1
        lat = side * (float(np.interp(sv, d, w)) / 2 + gap)
        px, py = x - ty / n * lat, y + tx / n * lat
        on_road = any(min(_seg_dist(px, py, a, b) for a, b in zip(p[:-1], p[1:])) < hw + 0.3
                      for hw, p in roads if np.min(np.hypot(p[:, 0] - px, p[:, 1] - py)) < 200)
        if not on_road:
            cur = [sv, sv] if cur is None else [cur[0], sv]
        elif cur is not None:
            runs.append(cur)
            cur = None
    if cur is not None:
        runs.append(cur)
    return [[round(a, 1), round(b, 1)] for a, b in runs if b - a >= min_run]


def closures(line, d, w, nodes, ways, off):
    """Type III barricade positions (output frame): across each closed side street, just off the course."""
    from config import to_local
    streets = json.loads((HERE.parents[1] / "public" / "data" / "streets.json").read_text())
    width = {r["id"]: r["width"] for r in streets["roads"]}
    xy = lambda n: np.array(to_local(nodes[n]["lon"], nodes[n]["lat"]))  # noqa: E731
    out = []
    for nid, wid, note in CLOSURES:
        ns = ways[wid]["nodes"]
        i = ns.index(nid)
        nxt = ns[i + 1] if i + 1 < len(ns) else ns[i - 1]
        p0 = xy(nid)
        u = xy(nxt) - p0
        u /= np.hypot(*u)
        s, _ = project(line, d, p0)
        half = float(np.interp(s, d, w)) / 2
        sw = width.get(wid, MIN_WIDTH)
        c = p0 + u * (half + 3.0)
        span = sw
        if "north lane left open" in note:
            # cover the half of the bridge away from its north lane
            n = np.array([-u[1], u[0]])
            if n[1] > 0:
                n = -n
            c = c + n * sw / 4
            span = sw / 2
        out.append({"x": round(float(c[0]), 2), "y": round(float(c[1]), 2),
                    "heading": round(math.degrees(math.atan2(u[0], u[1])) % 360, 1),
                    "width": round(float(span), 2), "s": round(s - off, 1), "note": note})
    return out


def main(check=False):
    from config import to_local
    nodes, ways = load_ways()
    ids = chain(nodes, ways)
    raw = [to_local(nodes[n]["lon"], nodes[n]["lat"]) for n in ids]
    # drop duplicate consecutive points
    pts = [raw[0]] + [p for a, p in zip(raw[:-1], raw[1:]) if math.hypot(p[0] - a[0], p[1] - a[1]) > 0.05]
    line, d = resample(chaikin(fillet(merge_short(simplify(pts))), 2), STEP)

    def at(pt):
        return project(line, d, pt)[0]

    def node(nid):
        return to_local(nodes[nid]["lon"], nodes[nid]["lat"])

    # the painted lines, each from its rule landmark (data/race/RESEARCH.md "Course corrections")
    s_h1end = at(HOA_TOWER_NORTH) + HILL1_PAST_HOA
    s_start = s_h1end - HILL1
    s_release = at(node(RELEASE_CROSSWALK))
    path = [node(n) for n in ways[DIRT_PATH]["nodes"]]
    s_lanes_end = min((project(line, d, p) for p in path), key=lambda r: abs(r[1]))[0] - LANES_END_BEFORE_PATH
    s_bigelow, lat_bigelow = project(line, d, BIGELOW)
    s_apex = at(CHUTE_APEX)
    s_win0 = at(WINDOW_0)
    s_win1 = s_win0 + WINDOW_1_PAST_0
    s_h3 = s_win1 + WINDOW_PITCH * (HILL3_PICKUP_WINDOW - 1)
    s_h3end = at(PORTER_SPINE) + HILL3_PAST_DOOR
    s_h4end = at(BAKER_GABLE) - HILL4_BEFORE_GABLE
    s_finish = at(HOA_TOWER_WEST) - FINISH_BEFORE_TOWER
    if s_start < 0 or s_finish > d[-1]:
        raise SystemExit(f"start/finish outside the route ({s_start:.1f}, {s_finish:.1f} of {d[-1]:.1f})")

    # keep up to 30 m of road before the start (the grid; Tech St begins 18 m before it, at Margaret Morrison St,
    # and the street beyond is the staging area) and 40 m after the finish (run-out)
    k0 = int(max(0, (s_start - 30) // STEP))
    k1 = int(min(len(d) - 1, math.ceil((s_finish + 40) / STEP)))
    full_line, full_d = line, d
    line, d = line[k0:k1 + 1], d[k0:k1 + 1] - d[k0]
    off = k0 * STEP
    s = {k: v - off for k, v in dict(
        start=s_start, h1end=s_h1end, release=s_release, lanes_end=s_lanes_end, bigelow=s_bigelow, apex=s_apex,
        win0=s_win0, win1=s_win1, h3=s_h3, h3end=s_h3end, h4end=s_h4end, finish=s_finish,
        tech_frew=at(node(TECH_FREW)), tech_schenley=at(node(TECH_SCHENLEY)),
        frew_crosswalk=at(node(FREW_CROSSWALK)), scaife=at(node(SCAIFE_DRIVEWAY))).items()}
    starts = [s["start"] + k * STAGGER for k in range(3)]
    t12 = (s["h1end"], s["h1end"] + ZONE)
    t34 = (s["h3end"], s["h3end"] + ZONE)
    t45 = (s["h4end"], s["h4end"] + ZONE)

    h = dem_sampler()
    z = [h(x, y) for x, y in line]
    w = widths_for(line, d, nodes, ways)

    # Lane 1's right edge (lat, m, + = left): its distance from the right-hand curb is 6 ft 6 in on Tech St, 4 ft
    # halfway from Frew St to Schenley Dr, 8 ft once on Schenley Dr (the crest junction, + one lane width to settle)
    pinch = (s["tech_frew"] + s["tech_schenley"]) / 2
    edge_s = [s["tech_frew"], pinch, s["tech_schenley"] + 8.0]
    edge_v = [LANE_EDGE_TECH, LANE_EDGE_PINCH, LANE_EDGE_SCHENLEY]
    # where the street data narrows (Schenley Dr past West Circuit Rd is 7 m in streets.json) the three lanes are
    # kept on the road (Lane 1's edge at least 0.3 m in from the right curb), then the edge is smoothed over 16 m so
    # the lane lines don't step at junctions or width changes
    ss = np.arange(math.floor((starts[0] - 14) / 2) * 2, s["lanes_end"] + 14, 2.0)
    raw = []
    for sv in ss:
        half = float(np.interp(sv, d, w)) / 2
        v = -half + float(np.interp(sv, edge_s, edge_v))
        raw.append(max(-half + 0.3, min(v, half - 3 * LANE - 0.1)))
    raw = np.array(raw)
    k = 4  # +-8 m
    smooth = np.array([raw[max(0, i - k):i + k + 1].mean() for i in range(len(raw))])
    lane_right = [[round(float(sv), 1), round(float(v), 2)] for sv, v in zip(ss, smooth)
                  if starts[0] - 6 <= sv <= s["lanes_end"] + 4 and int(sv) % 4 == 0]

    # the Chute's flagger stands where the last bend of the freeroll tightens into the right turn, 80 m before the
    # apex (the callout); the flagger's stand is on the outside curb a little later (~53 m before it, low confidence)
    s_flag = s["apex"] - 80
    s_flagger = s["apex"] - 53
    sections = [
        {"id": "hill1", "name": "Hill 1", "kind": "push", "from": s["start"], "to": t12[0],
         "note": "Tech St from the start lines by Margaret Morrison St to the line 14 ft 5 in past the Hall of the Arts' "
                 "SE corner"},
        {"id": "hill2", "name": "Hill 2", "kind": "push", "from": t12[1], "to": s["release"],
         "note": "over the crest at the top of Tech St and down Schenley Dr to the release at the ladder crosswalk "
                 "(the legal zone runs on to the Bigelow monument, `bigelow`)"},
        {"id": "freeroll", "name": "Freeroll", "kind": "roll", "from": s["release"], "to": s["h3"],
         "note": "Schenley Dr around Flagstaff Hill, through the Chute and the rollout up Frew St to the Hill 3 pusher"},
        {"id": "chute", "name": "The Chute", "kind": "roll", "from": s_flag, "to": s["win0"],
         "note": "flagger at the start; sharp right from Schenley Dr onto Frew St; ends at Porter Hall Window 0"},
        {"id": "hill3", "name": "Hill 3", "kind": "push", "from": s["h3"], "to": t34[0],
         "note": "Frew St from the latest pickup (Window 11) to 60 ft east of Porter Hall's spine door"},
        {"id": "hill4", "name": "Hill 4", "kind": "push", "from": t34[1], "to": t45[0],
         "note": "Frew St along Baker Hall to 60 ft before its east gable"},
        {"id": "hill5", "name": "Hill 5", "kind": "push", "from": t45[1], "to": s["finish"],
         "note": "Frew St past Hunt Library to the finish in front of the Hall of the Arts"},
    ]
    # checkpoints: every section boundary plus the freeroll split every ~150 m (anti-cheat: all must be crossed in
    # order). The start gate is Lane 3's start line, the furthest along, so every lane crosses it after the go.
    cps = [("start", "Start", starts[2]), ("hill2", "Hill 2", t12[1]), ("freeroll", "Freeroll", s["release"])]
    fr0, fr1 = s["release"], s_flag
    n_fr = max(1, round((fr1 - fr0) / 150))
    for i in range(1, n_fr):
        cps.append((f"freeroll{i}", f"Freeroll {i}", fr0 + (fr1 - fr0) * i / n_fr))
    cps += [("chute", "Chute flag", s_flag), ("window0", "Window 0", s["win0"]), ("hill3", "Hill 3", s["h3"]),
            ("hill4", "Hill 4", t34[1]), ("hill5", "Hill 5", t45[1]), ("finish", "Finish", s["finish"])]

    def r(v, n=2):
        return round(float(v), n)

    def wgs(sv):
        x = float(np.interp(sv, d, line[:, 0]))
        y = float(np.interp(sv, d, line[:, 1]))
        lon, lat = to_wgs(x, y)
        return [r(lat, 6), r(lon, 6)]

    bx, by = BIGELOW
    junctions = [to_local(nodes[n]["lon"], nodes[n]["lat"]) for n in ids]
    course = {
        "name": "Sweepstakes course (CMU buggy)",
        "about": "Generated by data/race/build_course.py from OSM ways + USGS 3DEP DEM; see data/race/NOTES.md and "
                 "data/race/RESEARCH.md",
        "frame": "local metres (pipeline/config.py): x east, y north, z = NAVD88 - 272 m",
        "step": STEP,
        "length": r(s["finish"] - s["start"], 1),
        "start": r(s["start"], 2),
        "finish": r(s["finish"], 1),
        "startWgs": wgs(s["start"]),
        "finishWgs": wgs(s["finish"]),
        "osmWays": [wid for wid, _, _ in ROUTE],
        "sections": [{**sec, "from": r(sec["from"], 1), "to": r(sec["to"], 1)} for sec in sections],
        "checkpoints": [{"id": i, "name": n, "s": r(v, 1)} for i, n, v in cps],
        "transitions": [{"id": "t12", "from": r(t12[0], 1), "to": r(t12[1], 1), "lane": r(STAGGER)},
                        {"id": "t34", "from": r(t34[0], 1), "to": r(t34[1], 1)},
                        {"id": "t45", "from": r(t45[0], 1), "to": r(t45[1], 1)}],
        "lanes": {"start": [r(v, 2) for v in starts], "end": r(s["lanes_end"], 1), "width": r(LANE),
                  "right": lane_right},
        "bigelow": {"s": r(s["bigelow"], 1), "x": bx, "y": by, "lat": r(lat_bigelow, 1)},
        "chute": {"apex": r(s["apex"], 1), "flag": r(s_flag, 1), "window0": r(s["win0"], 1),
                  "flagger": r(s_flagger, 1), "window1": r(s["win1"], 1), "windowPitch": WINDOW_PITCH},
        "marks": {"techFrew": r(s["tech_frew"], 1), "crest": r(s["tech_schenley"], 1),
                  "releaseCrosswalk": r(s["release"], 1), "frewCrosswalk": r(s["frew_crosswalk"], 1),
                  "scaifeDriveway": r(s["scaife"], 1), "porterSpine": r(s["h3end"] - HILL3_PAST_DOOR, 1),
                  "bakerGable": r(s["h4end"] + HILL4_BEFORE_GABLE, 1)},
        "closures": closures(full_line, full_d, np.interp(full_d, d + off, w), nodes, ways, off),
        # the Chute's hay-bale walls (RESEARCH.md "Section 4"): both curbs, two high, from the outside 68 m and the
        # inside 28 m before the apex up Frew St to 9 m past the crosswalk; [from, to] runs off other streets
        "bales": {"left": bale_runs(line, d, w, s["apex"] - 68, s["frew_crosswalk"] + 9, 1, junctions),
                  "right": bale_runs(line, d, w, s["apex"] - 28, s["frew_crosswalk"] + 9, -1, junctions)},
        "points": [[r(x), r(y), r(zz - 272.0)] for (x, y), zz in zip(line, z)],
        "width": [r(v, 1) for v in w],
    }
    OUT.write_text(json.dumps(course, separators=(",", ":")) + "\n", newline="\n")
    print(f"wrote {OUT}: {len(line)} points, course {course['length']:.1f} m "
          f"({course['length'] / 1609.344:.3f} mi; published 0.84 mi = 1352 m), start at s {s['start']:.1f}")

    if check:
        zs = np.array(z)

        def zat(sv):
            return float(np.interp(sv, d, zs))

        print(f"{'section':10s} {'from':>7s} {'to':>7s} {'len m':>6s} {'dz m':>6s} {'published':>9s}")
        for sec in sections:
            dz = zat(sec["to"]) - zat(sec["from"])
            pub = PUBLISHED_DZ.get(sec["id"])
            print(f"{sec['id']:10s} {sec['from']:7.1f} {sec['to']:7.1f} {sec['to'] - sec['from']:6.1f} {dz:+6.1f} "
                  f"{'' if pub is None else f'{pub:+9.1f}'}")
        print("transitions", course["transitions"])
        print("lanes", {k: v for k, v in course["lanes"].items() if k != "right"}, "bigelow", course["bigelow"])
        print("chute", course["chute"], "marks", course["marks"])
        for c in course["closures"]:
            print("closure", c)
        print(f"net start->finish {zat(s['finish']) - zat(s['start']):+.1f} m (published +24 ft = +7.3 m)")
        print("start", wgs(s["start"]), "finish", wgs(s["finish"]))
        print("bbox", line.min(0), line.max(0))
        mn = zs.argmin()
        print(f"lowest point s={d[mn]:.0f} ({line[mn][0]:.0f}, {line[mn][1]:.0f}) z={zs[mn] - 272:.1f}")


if __name__ == "__main__":
    main(check="--check" in sys.argv)
