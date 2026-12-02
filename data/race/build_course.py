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

# Published section lengths (cmubuggy.org/reference/course, rule numbers from the Sweepstakes rules).
HILL1 = 365 * FT   # start (bottom of Tech St, by the Margaret Morrison rotunda) -> top of Tech St at Frew St
HILL2 = 211 * FT   # top of Tech St, over the crest, down Schenley Dr to the monument
HILL3 = 223 * FT   # ends ~50 ft past the lower Porter Hall entrance, at the Porter / Baker transition
HILL4 = 404 * FT   # Porter / Baker transition -> top of Baker Hall
HILL5 = 544 * FT   # top of Baker Hall -> finish in front of the College of Fine Arts (the Hall of Arts)
PUBLISHED_DZ = {"hill1": 27 * FT, "hill2": 0.0, "freeroll": -52 * FT, "hill3": 20 * FT, "hill4": 20 * FT,
                "hill5": 9 * FT}

# Landmarks in the local frame (pipeline/config.py), read off public/data/buildings.json footprints.
TOP_OF_TECH = (284.4, -505.7)      # OSM node where Tech St meets Frew St (the stop sign at the top of Hill 1)
CHUTE_APEX = (-228.0, -468.0)      # Schenley Dr / Frew St node, the Chute's right turn
WINDOW_0 = (-121.0, -390.0)        # Porter / Scaife driveway on Frew St: end of the Chute ("Window 0")
PORTER_BAKER = (-20.0, -418.0)     # Porter Hall east wall meets Baker Hall on Frew St: end of Hill 3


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
    """Distance along the sampled line of the point nearest to pt."""
    k = int(np.argmin(np.hypot(line[:, 0] - pt[0], line[:, 1] - pt[1])))
    return float(d[k])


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


def main(check=False):
    from config import to_local
    nodes, ways = load_ways()
    ids = chain(nodes, ways)
    raw = [to_local(nodes[n]["lon"], nodes[n]["lat"]) for n in ids]
    # drop duplicate consecutive points
    pts = [raw[0]] + [p for a, p in zip(raw[:-1], raw[1:]) if math.hypot(p[0] - a[0], p[1] - a[1]) > 0.05]
    line, d = resample(chaikin(fillet(merge_short(simplify(pts))), 2), STEP)

    s_top = project(line, d, TOP_OF_TECH)
    s_start = s_top - HILL1
    s_hill2 = s_top + HILL2
    s_apex = project(line, d, CHUTE_APEX)
    s_win0 = project(line, d, WINDOW_0)
    s_h3end = project(line, d, PORTER_BAKER)
    s_h3 = s_h3end - HILL3
    s_h4 = s_h3end + HILL4
    s_finish = s_h4 + HILL5
    if s_start < 0 or s_finish > d[-1]:
        raise SystemExit(f"start/finish outside the route ({s_start:.1f}, {s_finish:.1f} of {d[-1]:.1f})")

    # keep 30 m of road before the start (start gates, the lined-up buggies) and 40 m after the finish (run-out)
    k0 = int(max(0, (s_start - 30) // STEP))
    k1 = int(min(len(d) - 1, math.ceil((s_finish + 40) / STEP)))
    line, d = line[k0:k1 + 1], d[k0:k1 + 1] - d[k0]
    off = k0 * STEP
    s = {k: v - off for k, v in dict(start=s_start, top=s_top, hill2=s_hill2, apex=s_apex, win0=s_win0,
                                     h3=s_h3, h3end=s_h3end, h4=s_h4, finish=s_finish).items()}

    h = dem_sampler()
    z = [h(x, y) for x, y in line]
    w = widths_for(line, d, nodes, ways)

    # the Chute's flagger stands where the last bend of the freeroll tightens into the right turn, 80 m before the apex
    s_flag = s["apex"] - 80
    sections = [
        {"id": "hill1", "name": "Hill 1", "kind": "push", "from": s["start"], "to": s["top"],
         "note": "Tech St from the Margaret Morrison rotunda up to the stop sign at Frew St (Rule 5.3.2)"},
        {"id": "hill2", "name": "Hill 2", "kind": "push", "from": s["top"], "to": s["hill2"],
         "note": "over the crest at the top of Tech St and down Schenley Dr to the monument (Rule 5.3.3)"},
        {"id": "freeroll", "name": "Freeroll", "kind": "roll", "from": s["hill2"], "to": s["h3"],
         "note": "Schenley Dr around Flagstaff Hill, through the Chute and the rollout up Frew St to the Hill 3 pusher"},
        {"id": "chute", "name": "The Chute", "kind": "roll", "from": s_flag, "to": s["win0"],
         "note": "flagger at the start; sharp right from Schenley Dr onto Frew St; ends at Porter Hall Window 0"},
        {"id": "hill3", "name": "Hill 3", "kind": "push", "from": s["h3"], "to": s["h3end"],
         "note": "Frew St past the lower Porter Hall entrance to the Porter / Baker transition (Rule 5.3.4)"},
        {"id": "hill4", "name": "Hill 4", "kind": "push", "from": s["h3end"], "to": s["h4"],
         "note": "Frew St along Baker Hall to its top (Rule 5.3.5)"},
        {"id": "hill5", "name": "Hill 5", "kind": "push", "from": s["h4"], "to": s["finish"],
         "note": "Frew St past Hunt Library to the finish in front of the College of Fine Arts (Rule 5.3.6)"},
    ]
    # checkpoints: every section boundary plus the freeroll split every ~150 m (anti-cheat: all must be crossed in order)
    cps = [("start", "Start", s["start"]), ("hill2", "Hill 2", s["top"]), ("freeroll", "Freeroll", s["hill2"])]
    fr0, fr1 = s["hill2"], s_flag
    n_fr = max(1, round((fr1 - fr0) / 150))
    for i in range(1, n_fr):
        cps.append((f"freeroll{i}", f"Freeroll {i}", fr0 + (fr1 - fr0) * i / n_fr))
    cps += [("chute", "Chute flag", s_flag), ("window0", "Window 0", s["win0"]), ("hill3", "Hill 3", s["h3"]),
            ("hill4", "Hill 4", s["h3end"]), ("hill5", "Hill 5", s["h4"]), ("finish", "Finish", s["finish"])]

    def r(v, n=2):
        return round(float(v), n)

    lat0, lon0 = None, None
    start_wgs = to_wgs(*line[int(round(s["start"] / STEP))])
    finish_wgs = to_wgs(*line[int(round(s["finish"] / STEP))])
    course = {
        "name": "Sweepstakes course (CMU buggy)",
        "about": "Generated by data/race/build_course.py from OSM ways + USGS 3DEP DEM; see data/race/NOTES.md",
        "frame": "local metres (pipeline/config.py): x east, y north, z = NAVD88 - 272 m",
        "step": STEP,
        "length": r(s["finish"] - s["start"], 1),
        "start": r(s["start"], 1),
        "finish": r(s["finish"], 1),
        "startWgs": [r(start_wgs[1], 6), r(start_wgs[0], 6)],
        "finishWgs": [r(finish_wgs[1], 6), r(finish_wgs[0], 6)],
        "osmWays": [wid for wid, _, _ in ROUTE],
        "sections": [{**sec, "from": r(sec["from"], 1), "to": r(sec["to"], 1)} for sec in sections],
        "checkpoints": [{"id": i, "name": n, "s": r(v, 1)} for i, n, v in cps],
        "chute": {"apex": r(s["apex"], 1), "flag": r(s_flag, 1), "window0": r(s["win0"], 1)},
        "points": [[r(x), r(y), r(zz - 272.0)] for (x, y), zz in zip(line, z)],
        "width": [r(v, 1) for v in w],
    }
    del lat0, lon0
    OUT.write_text(json.dumps(course, separators=(",", ":")) + "\n")
    print(f"wrote {OUT}: {len(line)} points, course {course['length']:.0f} m "
          f"({course['length'] / 1609.344:.3f} mi; published 0.84 mi = 1352 m)")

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
        print(f"net start->finish {zat(s['finish']) - zat(s['start']):+.1f} m (published +24 ft = +7.3 m)")
        print("start", line[int(round(s["start"] / STEP))], "finish", line[int(round(s["finish"] / STEP))])
        print("bbox", line.min(0), line.max(0))
        mn = zs.argmin()
        print(f"lowest point s={d[mn]:.0f} ({line[mn][0]:.0f}, {line[mn][1]:.0f}) z={zs[mn] - 272:.1f}")


if __name__ == "__main__":
    main(check="--check" in sys.argv)
