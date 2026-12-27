"""Bridges from OSM (bridge=yes highways/footways) with deck heights from lidar -> public/data/bridges.json.

The terrain is bare earth, so a bridge over a valley (Forbes Ave over Junction Hollow, the Pausch
footbridge) has nothing under the walker unless we build the deck. build_ground.py already skips
bridge ways (no road paint on the valley floor); this script builds the decks instead.

Deck elevation per 2 m station along the centreline: median z of lidar class-17 (bridge deck) returns
within 2.5 m, else the lower quartile of elevated class-1 returns near the line (a span under 25 m only where they
form one hard surface: lowest tenth to median within SURFACE_SPREAD, not a tree crown). A measured
station more than 0.4 m off the median of its neighbours (a tree crown, a lamp, a building edge) is dropped.
Between measured stations the deck is interpolated; past the last one it runs on level. A deck mapped right
beside another one (Forbes' bike lane and footway beside the carriageway, the sidewalks of the Schenley and
Panther Hollow bridges) takes the profile of the deck it abuts and is moved to meet it edge to edge (no
overlap to z-fight, no crack); a footway beside a carriageway gets a kerb strip on the carriageway's edge.

Deck ends (the join with the road) are classified in "ends":
  ground    the deck meets the approach road / path on the terrain the player walks on (terrain.u16d.bin,
            decoded and interpolated exactly like src/terrain.ts heightAt()). A road deck first takes the
            approach carriageway's position and width (measured across the painted ground classes 3-7 m out).
            The end is then extended along the connected way until the terrain comes up to the deck's line
            (a deck that stopped short of the abutment left a cliff), or trimmed back to where the deck leaves
            the ground; the last BLEND m ease into the approach (height and grade, and across the deck the ground's own
            cross profile, sampled every XSTEP m), and the deck dives TUCK m past the landing just under the ground so
            there is no crack. A sidewalk on the approach that no separate deck carries becomes a sidewalk band
            on the road deck.
  deck      it continues into another deck (one bridge mapped as two ways): both share the end height.
  building  it lands on a building: data/bridge_joins.json places it (a hero's deck stub, a wall with a door).
  edge      the way runs off the terrain grid (the world edge): the deck is clipped there and stays level.

Each deck: {"id", "name", "kind": road|cycleway|footway|steps, "highway", "width", "lanes",
            "path": [[x, y, z, row?], ...] z local (NAVD88 - ELEV_OFFSET) at the centreline; the deck is level
                                           across, except at stations with a row: xk + 1 heights from the right
                                           edge to the left (walks included) at a ground end's landing, tuck and
                                           blend, where the deck follows the ground's own cross profile,
            "xk"?: K                       cross-profile segments (present when any station has a row),
            "parapet": [left, right],      parapet / railing on that edge (not where another deck abuts),
            "walks"?: [[l0, l1], [r0, r1]] road decks: sidewalk band widths (m) beyond `width` on the left /
                                           right, at the start / end,
            "kerb"?: [left, right]         road decks: 15 cm kerb strip on that carriageway edge,
            "paint"?: [{"off": [o0, o1], "style": solid | double | dashed, "colour", "width", "dash"?}]
                                           road decks: lane lines, lateral offset (m, + = left) at the start / end:
                                           the approaches' own markings carried across (deck_paint()),
            "ends": [start, end]           {"kind", "land": m from that end back to where the centre line meets
                                           the ground (beyond it the deck is under it), "edges"?: the same for the
                                           [left, right] edges (parapets stop there), "abut": m from that end to the abutment
                                           (where the open span starts), "osm": m the end moved past the OSM
                                           node (+ extended, - trimmed), ground ends also "approach" (painted
                                           cross section: "road" / "paved" [right, left] offsets) and "step0"
                                           (terrain minus deck at the OSM end before the fix)},
            "clearance", "lidarStations", "lights"?}
Lighting (the Pausch Bridge's LED screen) comes from data/bridge_lights.json, keyed by OSM id, and is copied into
the deck as "lights". `uv run python build_bridges.py --lights-only` re-attaches it to the existing bridges.json
without reading the lidar.

Kerbs: streets.json curbs (build_ground.py) outline the carriageway union, so they ran straight across the road
where it meets a bridge (a wall for buggies, src/vehicles/curbs.ts) and under the approach slabs. This step cuts
them inside every deck footprint up to its landing and rewrites streets.json, so build_all runs it after
build_ground. The join audit is scripts/bridge-joins.mjs.
"""
import json
import math
import sys

import laspy
import numpy as np
import shapely
from pyproj import CRS, Transformer
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union

import rasters
from config import ELEV_OFFSET, LIDAR_DIR, LOCAL_CRS, OUT, RAW_AOI, ROOT
from osm import OsmData, parse_length

WIDTH = {"primary": 12.0, "secondary": 10.5, "tertiary": 9.0, "residential": 8.0, "service": 5.0,
         "footway": 3.0, "path": 2.5, "cycleway": 2.0, "steps": 2.5, "pedestrian": 4.0}
KIND = {"footway": "footway", "path": "footway", "pedestrian": "footway", "steps": "steps", "cycleway": "cycleway"}
PRIORITY = {"road": 0, "cycleway": 1, "footway": 2, "steps": 3}
STATION = 2.0
MIN_CLEARANCE = 1.5   # m between deck and ground at the highest point; below this it's a culvert/at-grade
MIN_SPAN_FOR_SURFACE = 25.0  # long spans read their deck from any elevated returns; short ones only from a hard surface
SURFACE_SPREAD = 0.15  # m: elevated returns this tight (lowest tenth to median) are a deck, not a tree crown
OUTLIER = 0.4         # a measured station this far off the median of its neighbours is a tree / lamp, not deck
EDGE_MARGIN = 1.0     # decks stop this far inside the terrain grid (the world edge)
MAX_EXTEND = 30.0     # a ground end extends at most this far along its approach to reach the ground
BLEND = 6.0           # the last metres of a ground end ease into the approach (height, grade, cross slope)
TUCK, TUCK_DEPTH = 0.6, 0.04   # past its landing the deck dives this far under the ground, this deep
LAND_TOL = 0.02
XSTEP = 0.75          # m between the cross-profile columns of a ground end
ZONE_STEP = 0.5       # m between the stations of a ground end's zone
COLUMN_SPREAD = 3.0   # a cross-profile column lands at most this far before / past the centre column
BANK = 0.15           # ground this far over a column short of its landing is a bank beside the deck, not a seam
PLATEAU = 3.0         # a landing on a steep bank moves up to this far on, to where the ground levels off
LAND_SNAP = 0.10      # the ground within this of the deck's line counts as reached (the blend takes up the rest)
MAX_END_GRADE = 0.10
MAX_DECK_GRADE = 0.15  # steeper measured stations at a deck's ends are stairs, not deck
WALK_MAX = 4.0        # widest sidewalk band carried on a road deck
FAR_SIDEWALK = 16.0   # a sidewalk deck this far from its road deck's centreline still runs along it
CACHE = RAW_AOI / "points_bridge.npz"
LIGHTS = ROOT / "data" / "bridge_lights.json"
JOINS = ROOT / "data" / "bridge_joins.json"
PAVED = {"road", "sidewalk", "path", "steps", "tactile", "paved_area", "parking",
         "concrete", "asphalt", "granite", "pavers_light", "brick_pavers", "stone", "gravel", "track", "rubber"}
GROUND_ORDER = ["grass", "forest", "scrub", "sand", "water", "paved_area", "parking", "pitch",
                "road", "sidewalk", "path", "steps", "tactile"]


def attach_lights(decks):
    """Copy the data/bridge_lights.json entries (keyed by OSM id) into their decks as "lights"."""
    spec = json.loads(LIGHTS.read_text(encoding="utf-8")) if LIGHTS.exists() else {}
    for d in decks:
        d.pop("lights", None)
        lit = spec.get(d["id"])
        if lit:
            d["lights"] = {k: v for k, v in lit.items() if k not in ("name", "sources")}
            print(f"lights {d['id']:>16} {lit.get('name', '')}: default pattern {lit.get('pattern', 'rainbow')}")
    return decks


def bridge_points():
    """Class-17 (bridge deck) lidar returns in the AOI, cached (x, y, z NAVD88)."""
    if CACHE.exists():
        z = np.load(CACHE)
        return z["x"], z["y"], z["z"]
    xs, ys, zs = [], [], []
    for path in sorted(LIDAR_DIR.glob("*.laz")):
        with laspy.open(path) as f:
            tf = Transformer.from_crs(CRS.from_epsg(6346), LOCAL_CRS, always_xy=True)
            for ch in f.chunk_iterator(5_000_000):
                keep = np.asarray(ch.classification) == 17
                if not keep.any():
                    continue
                x, y = tf.transform(np.asarray(ch.x)[keep], np.asarray(ch.y)[keep])
                z = np.asarray(ch.z)[keep]
                m = rasters.inside_grid(x, y)
                xs.append(x[m]); ys.append(y[m]); zs.append(z[m])
    x = np.concatenate(xs) if xs else np.zeros(0)
    y = np.concatenate(ys) if ys else np.zeros(0)
    z = np.concatenate(zs) if zs else np.zeros(0)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, x=x, y=y, z=z)
    return x, y, z


# ------------------------------------------------------------------------------------------ terrain
class Terrain:
    """The terrain the app walks on: meta.json's terrain file decoded like src/data.ts, sampled on the same
    triangles as src/terrain.ts heightAt() (local z)."""

    def __init__(self, meta=None):
        t = meta or json.loads((OUT / "meta.json").read_text())["terrain"]
        self.nx, self.ny, self.cell, self.x0, self.y0 = t["nx"], t["ny"], t["cell"], t["x0"], t["y0"]
        if t.get("encoding") == "u16-delta":
            d = np.fromfile(OUT / t["file"], dtype="<u2").reshape(self.ny, self.nx).astype(np.int64)
            q = np.cumsum(d, axis=1) % 65536
            self.h = (t["offset"] + q * t["scale"]).astype(np.float32).astype(np.float64)
        else:
            self.h = np.fromfile(OUT / t["file"], dtype="<f4").reshape(self.ny, self.nx).astype(np.float64)
        self.x1 = self.x0 + (self.nx - 1) * self.cell
        self.y1 = self.y0 + (self.ny - 1) * self.cell

    def at(self, x, y):
        x = np.asarray(x, dtype=np.float64); y = np.asarray(y, dtype=np.float64)
        fx = np.clip((x - self.x0) / self.cell, 0, self.nx - 1.001)
        fy = np.clip((y - self.y0) / self.cell, 0, self.ny - 1.001)
        i = np.floor(fx).astype(int); j = np.floor(fy).astype(int)
        tx = fx - i; ty = fy - j
        h = self.h
        a, b, c, e = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
        return np.where(tx >= ty, a + (b - a) * tx + (e - b) * ty, a + (e - c) * tx + (c - a) * ty)

    def grid_box(self, margin):
        return box(self.x0 + margin, self.y0 + margin, self.x1 - margin, self.y1 - margin)


# ------------------------------------------------------------------------------------- ground classes
class GroundClasses:
    """What the terrain is painted with at a point: ground.json, then the landscape surfaces on top (the order
    src/groundcover.ts draws them in)."""

    def __init__(self):
        feats = []
        g = OUT / "ground.json"
        if g.exists():
            gf = json.loads(g.read_text())["features"]
            gf.sort(key=lambda f: GROUND_ORDER.index(f["cls"]) if f["cls"] in GROUND_ORDER else 0)
            feats += [(f["rings"], f["cls"]) for f in gf]
        lj = OUT / "landscape.json"
        if lj.exists():
            for s in json.loads(lj.read_text()).get("surfaces", []):
                rings = s.get("rings") or ([s["polygon"]] if s.get("polygon") else None)
                if rings:
                    feats.append((rings, s.get("type", "")))
        self.polys, self.cls = [], []
        for rings, cls in feats:
            try:
                p = Polygon(rings[0], rings[1:]).buffer(0)
            except Exception:
                continue
            if not p.is_empty:
                self.polys.append(p); self.cls.append(cls)
        self.tree = shapely.STRtree(self.polys)

    def at(self, x, y):
        pt = Point(x, y)
        best = -1
        for k in self.tree.query(pt):
            if k > best and self.polys[k].contains(pt):
                best = int(k)
        return self.cls[best] if best >= 0 else None


# ------------------------------------------------------------------------------------------- geometry
def unit(dx, dy):
    l = math.hypot(dx, dy) or 1.0
    return dx / l, dy / l


def resample(coords, step=STATION):
    line = LineString(coords)
    n = max(int(round(line.length / step)), 1)
    return [(p.x, p.y) for p in (line.interpolate(line.length * k / n) for k in range(n + 1))]


def arclen(pts):
    s = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        s.append(s[-1] + math.hypot(bx - ax, by - ay))
    return np.array(s)


def normals(pts):
    """Left normals per station, from the neighbours (as the deck ribbon in src/bridges.ts)."""
    out = []
    for i in range(len(pts)):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        ux, uy = unit(b[0] - a[0], b[1] - a[1])
        out.append((-uy, ux))
    return out


def along(pts, S, s):
    """Point at arc length s (clamped) on a polyline."""
    s = min(max(s, 0.0), S[-1])
    return float(np.interp(s, S, [p[0] for p in pts])), float(np.interp(s, S, [p[1] for p in pts]))


def approach_line(osm, deck_ids, node, out_dir, length):
    """The road / path leading away from a deck end: the connected way that best continues the deck, followed for
    `length` m (then straight on). Returns (LineString from the end node, way or None)."""
    p0 = osm.xy(node)
    best, best_dot = None, math.cos(math.radians(75))
    for w in osm.ways.values():
        if w["id"] in deck_ids or "highway" not in w.get("tags", {}) or node not in w["nodes"]:
            continue
        if w["tags"].get("area") == "yes":
            continue
        coords = osm.way_coords(w)
        if not coords:
            continue
        k = w["nodes"].index(node)
        for seq in (coords[k:], coords[k::-1]):
            if len(seq) < 2:
                continue
            ln = LineString(seq)
            q = ln.interpolate(min(3.0, ln.length))
            dx, dy = unit(q.x - p0[0], q.y - p0[1])
            dot = dx * out_dir[0] + dy * out_dir[1]
            if dot > best_dot:
                best, best_dot = (list(seq), w), dot
    seq, way = best if best else ([p0], None)
    ln = LineString(seq) if len(seq) > 1 else None
    if ln is None or ln.length < length:
        if ln is None:
            ex, ey = out_dir
        else:
            q = ln.interpolate(max(ln.length - 3.0, 0))
            ex, ey = unit(seq[-1][0] - q.x, seq[-1][1] - q.y)
        rest = length - (ln.length if ln is not None else 0.0)
        seq = seq + [(seq[-1][0] + ex * rest, seq[-1][1] + ey * rest)]
        ln = LineString(seq)
    return substring(ln, 0, length), way


def run_around(samples, ok, centre, reach=15):
    """[lo, hi] index range of the contiguous run of ok samples containing (or nearest) `centre`, one-sample
    gaps bridged."""
    idx = [i for i in range(len(samples)) if ok(samples[i])]
    if not idx:
        return None
    c = min(idx, key=lambda i: abs(i - centre))
    if abs(c - centre) > reach:
        return None
    lo = hi = c
    n = len(samples)
    while lo - 1 >= 0 and (ok(samples[lo - 1]) or (lo - 2 >= 0 and ok(samples[lo - 2]))):
        lo -= 1
    while hi + 1 < n and (ok(samples[hi + 1]) or (hi + 2 < n and ok(samples[hi + 2]))):
        hi += 1
    return lo, hi


def cross_section(classes, x, y, nx, ny, half=20.0, step=0.2):
    """Painted ground across (x, y) along the normal (nx, ny): the carriageway and the paved run around the centre,
    as (lo, hi) offsets along the normal."""
    offs = np.arange(-half, half + 1e-6, step)
    cls = [classes.at(x + nx * o, y + ny * o) for o in offs]
    c = len(offs) // 2
    road = run_around(cls, lambda k: k == "road", c)
    paved = run_around(cls, lambda k: k in PAVED, c)
    span = lambda r: None if r is None else (float(offs[r[0]] - step / 2), float(offs[r[1]] + step / 2))
    return {"road": span(road), "paved": span(paved)}


def hermite(t, z0, g0, z1, g1, length):
    """Cubic from (z0, grade g0) to (z1, grade g1) over `length`, t in 0..1. The grades are limited the Fritsch-Carlson
    way so the curve stays monotone: no sag or hump between two ends at about the same height."""
    delta = (z1 - z0) / length
    if abs(delta) < 1e-6:
        g0 = g1 = 0.0
    else:
        g0 = 0.0 if g0 * delta <= 0 else min(g0 / delta, 3.0) * delta
        g1 = 0.0 if g1 * delta <= 0 else min(g1 / delta, 3.0) * delta
    h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
    return h00 * z0 + h10 * length * g0 + h01 * z1 + h11 * length * g1


# ------------------------------------------------------------------------------------------- profiles
def measure_profile(sx, sy, kd17, bz, kd1, pts, bld, span_len):
    zs = []
    n17 = 0
    for x, y in zip(sx, sy):
        z = None
        if kd17 is not None:
            idx = kd17.query_ball_point([x, y], 2.5)
            if len(idx) >= 3:
                z = float(np.median(bz[idx])) - ELEV_OFFSET
                n17 += 1
        if z is None and kd1 is not None and span_len >= MIN_SPAN_FOR_SURFACE:
            # Unclassified decks (e.g. the Pausch footbridge): elevated returns (>2 m above bare earth) within
            # 4 m, lower quartile: the deck surface, below railings / lights / overhanging trees.
            idx = np.asarray(kd1.query_ball_point([x, y], 4.0), dtype=int)
            if len(idx):
                keep = pts["hag"][idx] > 2.0
                if bld is not None:   # bridges end at buildings: their walls/roofs aren't deck
                    keep &= ~shapely.contains_xy(bld, pts["x"][idx], pts["y"][idx])
                cand = pts["z"][idx][keep]
                if len(cand) >= 5:
                    z = float(np.percentile(cand, 25)) - ELEV_OFFSET
        if z is None and kd1 is not None and span_len < MIN_SPAN_FOR_SURFACE:
            # a short span reads elevated returns only where they form one hard surface (a tree crown scatters):
            # within 1.5 m, the lowest tenth to the median within SURFACE_SPREAD
            idx = np.asarray(kd1.query_ball_point([x, y], 1.5), dtype=int)
            if len(idx):
                keep = pts["hag"][idx] > 1.0
                if bld is not None:
                    keep &= ~shapely.contains_xy(bld, pts["x"][idx], pts["y"][idx])
                cand = pts["z"][idx][keep]
                if len(cand) >= 10:
                    p10, p25, p50 = np.percentile(cand, [10, 25, 50])
                    if p50 - p10 < SURFACE_SPREAD:
                        z = float(p25) - ELEV_OFFSET
        zs.append(np.nan if z is None else z)
    zs = np.array(zs)
    m = ~np.isnan(zs)
    bad = []
    for i in np.where(m)[0]:
        nb = [zs[j] for j in range(max(i - 4, 0), min(i + 5, len(zs))) if j != i and m[j]]
        if len(nb) >= 3 and abs(zs[i] - np.median(nb)) > OUTLIER:
            bad.append(i)
    zs[bad] = np.nan
    # a deck is not a stair: measured stations climbing off its ends steeper than MAX_DECK_GRADE (the stairs a
    # footbridge lands on, read as one surface with it) are dropped, so the deck runs on level to where they meet
    for order in (range(len(zs)), range(len(zs) - 1, -1, -1)):
        m = [i for i in order if not np.isnan(zs[i])]
        while len(m) >= 3:
            a, b = m[0], m[1]
            if abs(zs[a] - zs[b]) / (abs(a - b) * STATION) <= MAX_DECK_GRADE:
                break
            zs[a] = np.nan
            m = m[1:]
    return zs, n17


def fill_profile(zs):
    """Linear between measured stations, level past the first / last; light smoothing. None without any."""
    m = ~np.isnan(zs)
    if m.sum() == 0:
        return None
    i = np.arange(len(zs))
    z = np.interp(i, i[m], zs[m])
    if len(z) >= 3:
        zp = np.pad(z, 1, mode="edge")
        z = (zp[:-2] + 2 * zp[1:-1] + zp[2:]) / 4
    return z


# ---------------------------------------------------------------------------------------------- main
def main(terrain_meta=None):
    """`terrain_meta`: build_terrain.main()'s terrain block (build_all writes meta.json last), else meta.json's."""
    osm = OsmData()
    terrain = Terrain(terrain_meta)
    classes = GroundClasses()
    joins = json.loads(JOINS.read_text(encoding="utf-8")) if JOINS.exists() else {}
    bx, by, bz = bridge_points()
    kd17 = cKDTree(np.stack([bx, by], 1)) if len(bx) else None
    import lidar_points
    pts = lidar_points.load()
    kd1 = cKDTree(np.stack([pts["x"], pts["y"]], 1)) if len(pts["x"]) else None
    grid = terrain.grid_box(EDGE_MARGIN)
    bld = None
    bj = OUT / "buildings.json"
    if bj.exists():
        polys = [Polygon(p["outer"]).buffer(0.5) for b in json.loads(bj.read_text())["buildings"] for p in b["parts"]]
        bld = shapely.union_all([p for p in polys if p.is_valid and not p.is_empty])
        shapely.prepare(bld)
    building_nodes = set()
    for w in osm.ways.values():
        if "building" in w.get("tags", {}) or "building:part" in w.get("tags", {}):
            building_nodes.update(w["nodes"])

    # ---- 1. core decks: the OSM way (inside the terrain grid), measured profile
    decks = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        hw = t.get("highway")
        if t.get("bridge") in (None, "no") or hw not in WIDTH or t.get("footway") == "crossing":
            continue
        full = osm.way_line(w)
        if full is None or full.length < 3 or not full.intersects(grid):
            continue
        line = full
        edge = [not grid.contains(Point(full.coords[0])), not grid.contains(Point(full.coords[-1]))]
        if any(edge):
            piece = full.intersection(grid)
            parts = [piece] if piece.geom_type == "LineString" else list(getattr(piece, "geoms", []))
            parts = [p for p in parts if p.geom_type == "LineString" and p.length > 0]
            if not parts:
                continue
            line = max(parts, key=lambda p: p.length)
            if full.project(Point(line.coords[0])) > full.project(Point(line.coords[-1])):
                line = LineString(list(line.coords)[::-1])
            if line.length < 3:
                continue
        P = resample(list(line.coords))
        sx = np.array([p[0] for p in P]); sy = np.array([p[1] for p in P])
        zm, n17 = measure_profile(sx, sy, kd17, bz, kd1, pts, bld, full.length)
        spec = joins.get(f"way/{w['id']}") or {}
        decks.append({
            "id": f"way/{w['id']}", "wid": w["id"], "name": t.get("name", ""), "kind": KIND.get(hw, "road"),
            "highway": hw, "width": float(spec.get("width") or parse_length(t.get("width")) or WIDTH[hw]),
            "lanes": t.get("lanes"), "pts": P, "zm": zm, "z": fill_profile(zm), "ground": terrain.at(sx, sy),
            "nodes": [w["nodes"][0], w["nodes"][-1]], "edge": edge, "lidarStations": n17, "spec": spec,
        })
    for d in decks:   # culverts / at-grade "bridges" need no deck: the terrain already carries the path
        top = d["z"] if d["z"] is not None else np.interp(np.arange(len(d["pts"])), [0, len(d["pts"]) - 1], [d["ground"][0], d["ground"][-1]])
        d["clearance"] = float(np.max(top - d["ground"]))
    decks = [d for d in decks if d["clearance"] >= MIN_CLEARANCE]
    ids = {d["wid"] for d in decks}

    # ---- 2. parapets on outer edges only; which deck runs alongside each edge
    lines = [LineString(d["pts"]) for d in decks]
    for i, d in enumerate(decks):
        sides, nbrs = [], []
        for side in (1, -1):
            off = lines[i].offset_curve(side * (d["width"] / 2 + 0.8))
            samples = [off.interpolate(s) for s in np.arange(0, off.length + 0.01, 2.0)] or [off.interpolate(0.5, normalized=True)]
            near, gap, hit = {}, {}, 0
            for p in samples:
                js = [j for j in range(len(decks)) if j != i and p.distance(lines[j]) < decks[j]["width"] / 2 + 0.5]
                hit += bool(js)
                for j in js:
                    near[j] = near.get(j, 0) + 1
                    gap[j] = gap.get(j, 0.0) + p.distance(lines[j]) - decks[j]["width"] / 2
            sides.append(hit / len(samples) < 0.5)
            # the deck right beside this edge: of those alongside most of it, the nearest edge
            close = [j for j in near if near[j] / len(samples) >= 0.5]
            nbrs.append(min(close, key=lambda j: gap[j] / near[j]) if close else None)
        d["parapet"] = sides
        d["nbr"] = nbrs

    # sidewalks mapped well clear of their carriageway (the Schenley and Panther Hollow bridges: the deck between them
    # is solid in the lidar): remember them as the road deck's neighbours, the road deck is widened to them in step 4
    for i, d in enumerate(decks):
        if d["kind"] != "road":
            continue
        d["far"] = [None, None]
        N = normals(d["pts"]); S = arclen(d["pts"]); li = lines[i]
        for j, o in enumerate(decks):
            if o["kind"] not in ("footway", "cycleway") or j == i:
                continue
            lats = []
            for q in o["pts"]:
                sq = li.project(Point(q))
                if sq <= 0.5 or sq >= li.length - 0.5:
                    continue
                pq = li.interpolate(sq)
                nx_, ny_ = float(np.interp(sq, S, [n[0] for n in N])), float(np.interp(sq, S, [n[1] for n in N]))
                lats.append((q[0] - pq.x) * nx_ + (q[1] - pq.y) * ny_)
            if len(lats) < 0.5 * len(o["pts"]) or len(lats) * STATION < 0.5 * li.length:
                continue
            lat = float(np.median(lats))
            if abs(lat) > FAR_SIDEWALK or min(abs(v) for v in lats) < d["width"] / 2:
                continue
            k = 0 if lat > 0 else 1
            if d["nbr"][k] is None and (d["far"][k] is None or abs(lat) < abs(d["far"][k][1])):
                d["far"][k] = (j, lat)
        for k, f in enumerate(d["far"]):
            if f is None:
                continue
            j = f[0]
            d["nbr"][k] = j
            d["parapet"][k] = False
            o = decks[j]
            # the sidewalk's side facing the road
            mid = LineString(o["pts"]).interpolate(0.5, normalized=True)
            pr = li.interpolate(li.project(mid))
            Nj = normals(o["pts"]); kj = len(o["pts"]) // 2
            kk = 0 if (pr.x - mid.x) * Nj[kj][0] + (pr.y - mid.y) * Nj[kj][1] > 0 else 1
            o["nbr"][kk] = i
            o["parapet"][kk] = False

    # ---- 3. end classes and approaches
    node_ends = {}
    for i, d in enumerate(decks):
        for e in (0, 1):
            if not d["edge"][e]:
                node_ends.setdefault(d["nodes"][e], []).append((i, e))
    for i, d in enumerate(decks):
        P = d["pts"]
        d["endinfo"] = []
        for e in (0, 1):
            q, r = (P[-1], P[-2]) if e else (P[0], P[1])
            out_dir = unit(q[0] - r[0], q[1] - r[1])
            spec = d["spec"].get("end" if e else "start") or {}
            info = {"kind": "ground", "out": out_dir, "spec": spec}
            node = d["nodes"][e]
            partners = [(j, f) for j, f in node_ends.get(node, []) if j != i and decks[j]["kind"] == d["kind"]]
            if d["edge"][e]:
                info["kind"] = "edge"
            elif spec.get("kind"):
                info["kind"] = spec["kind"]
            elif partners:
                info["kind"] = "deck"
                info["partner"] = partners[0]
            elif node in building_nodes:
                info["kind"] = "building"
            if info["kind"] == "ground":
                info["approach"], way = approach_line(osm, ids, node, out_dir, MAX_EXTEND + 10)
                info["way"] = way["id"] if way else None
            d["endinfo"].append(info)

    # ---- 4. lateral fit: a road deck onto the approach carriageway, a building end onto its spec point
    for d in decks:
        P = d["pts"]
        N = normals(P)
        shifts = [None, None]
        widths = []
        for e in (0, 1):
            info = d["endinfo"][e]
            q, n = (P[-1], N[-1]) if e else (P[0], N[0])
            if info["spec"].get("at"):
                ax, ay = info["spec"]["at"]
                shifts[e] = (ax - q[0]) * n[0] + (ay - q[1]) * n[1]
            elif info["kind"] == "ground" and d["kind"] == "road":
                ln = info["approach"]
                spans = []
                for dist in (3.0, 5.0, 7.0):
                    p = ln.interpolate(dist)
                    cs = cross_section(classes, p.x, p.y, n[0], n[1])   # across the deck end's own normal
                    if cs["road"] is not None:
                        base = (p.x - q[0]) * n[0] + (p.y - q[1]) * n[1]
                        spans.append((base + cs["road"][0], base + cs["road"][1]))
                if spans:
                    r0 = float(np.median([s[0] for s in spans])); r1 = float(np.median([s[1] for s in spans]))
                    if abs((r1 - r0) - d["width"]) < 5.0 and r0 < 0 < r1:   # a junction mouth is not the carriageway
                        shifts[e] = (r0 + r1) / 2
                        widths.append(r1 - r0)
                        info["carriage"] = [round(r0, 2), round(r1, 2)]
        d["shift"] = shifts
        if widths and not d["spec"].get("width"):
            d["width"] = float(np.mean(widths))
    for _ in range(2):   # a road deck continuing another (Schenley Drive) shares its fit at the joint
        for d in decks:
            for e in (0, 1):
                info = d["endinfo"][e]
                if info["kind"] == "deck" and d["shift"][e] is None:
                    j, f = info["partner"]
                    o = decks[j]
                    if o["shift"][f] is not None:
                        d["shift"][e] = o["shift"][f]
                    elif o["shift"][1 - f] is not None:
                        d["shift"][e] = o["shift"][1 - f]
                    if d["kind"] == "road" and any(s is not None for s in o["shift"]):
                        d["width"] = o["width"]
    for d in decks:
        s0, s1 = d["shift"]
        if s0 is None and s1 is None:
            continue
        s0 = s1 if s0 is None else s0
        s1 = s0 if s1 is None else s1
        S = arclen(d["pts"]); N = normals(d["pts"]); L = S[-1] or 1.0
        d["pts"] = [(p[0] + n[0] * (s0 + (s1 - s0) * s / L), p[1] + n[1] * (s0 + (s1 - s0) * s / L)) for p, n, s in zip(d["pts"], N, S)]
    # a road deck reaches out to sidewalks mapped clear of it (the deck between is solid): widened to their inner
    # edges, the centre line stays over the carriageway; decks continuing each other share the widening
    for d in decks:
        d["edges"] = None
        if d["kind"] != "road" or not any(d.get("far") or [None]):
            continue
        hw = d["width"] / 2
        li = LineString(d["pts"]); S = arclen(d["pts"]); N = normals(d["pts"])
        eL, eR = hw, -hw
        for k, f in enumerate(d["far"]):
            if f is None:
                continue
            o = decks[f[0]]
            lats = []
            for q in o["pts"]:
                sq = li.project(Point(q))
                if 0.5 < sq < li.length - 0.5:
                    pq = li.interpolate(sq)
                    lats.append((q[0] - pq.x) * float(np.interp(sq, S, [n[0] for n in N])) + (q[1] - pq.y) * float(np.interp(sq, S, [n[1] for n in N])))
            inner = float(np.median(lats)) - (1 if k == 0 else -1) * o["width"] / 2
            if k == 0 and inner > eL + 0.3:
                eL = inner
            if k == 1 and inner < eR - 0.3:
                eR = inner
        d["edges"] = [eR, eL]
    for _ in range(2):
        for d in decks:
            for e in (0, 1):
                info = d["endinfo"][e]
                if info["kind"] == "deck" and d["kind"] == "road":
                    o = decks[info["partner"][0]]
                    if d["edges"] and o["edges"]:
                        same = (info["partner"][1] != e)   # end meets start: same direction
                        oe = o["edges"] if same else [-o["edges"][1], -o["edges"][0]]
                        m = [(d["edges"][0] + oe[0]) / 2, (d["edges"][1] + oe[1]) / 2]
                        d["edges"] = m
                        o["edges"] = m if same else [-m[1], -m[0]]
                    elif o["edges"] and not d["edges"]:
                        same = (info["partner"][1] != e)
                        d["edges"] = list(o["edges"]) if same else [-o["edges"][1], -o["edges"][0]]
    for d in decks:
        if not d.get("edges"):
            continue
        eR, eL = d["edges"]
        sh = (eL + eR) / 2
        N = normals(d["pts"])
        d["pts"] = [(p[0] + n[0] * sh, p[1] + n[1] * sh) for p, n in zip(d["pts"], N)]
        d["centre"] = round(-sh, 2)   # the carriageway's centre line, from the widened deck's centre
        d["width"] = eL - eR

    # ---- 5. decks side by side: the lower-priority one follows its host's edge and profile
    order = sorted(range(len(decks)), key=lambda i: (PRIORITY[decks[i]["kind"]], i))
    rank = {i: k for k, i in enumerate(order)}

    def chain(j):
        """The host deck plus the decks it continues into (one bridge mapped as several ways), as one line."""
        seq = [(j, False)]
        for forward in (True, False):
            cur, rev = j, False
            while True:
                e = (0 if rev else 1) if forward else (1 if rev else 0)
                info = decks[cur]["endinfo"][e]
                if info["kind"] != "deck":
                    break
                nj, f = info["partner"]
                if any(nj == s for s, _ in seq) or decks[nj]["z"] is None:
                    break
                nrev = (f == 1) if forward else (f == 0)
                if forward:
                    seq.append((nj, nrev))
                else:
                    seq.insert(0, (nj, nrev))
                cur, rev = nj, nrev
        cp, cz = [], []
        for k, r in seq:
            p = decks[k]["pts"][::-1] if r else decks[k]["pts"]
            zz = list(decks[k]["z"][::-1] if r else decks[k]["z"])
            if cp:
                p, zz = p[1:], zz[1:]
            cp += list(p); cz += zz
        return cp, np.array(cz)

    for i in order:
        d = decks[i]
        hosts = [(j, k) for k, j in enumerate(d["nbr"]) if j is not None and rank[j] < rank[i]]
        if not hosts:
            continue
        j, k = hosts[0]
        h = decks[j]
        if h["z"] is None:
            continue
        hpts, hz = chain(j)
        h = {**h, "pts": hpts, "z": hz}
        hl = LineString(h["pts"]); HS = arclen(h["pts"]); HN = normals(h["pts"])
        mid = LineString(d["pts"]).interpolate(0.5, normalized=True)
        sh = hl.project(mid)
        hp = hl.interpolate(sh)
        hn = (float(np.interp(sh, HS, [n[0] for n in HN])), float(np.interp(sh, HS, [n[1] for n in HN])))
        side = 1.0 if (mid.x - hp.x) * hn[0] + (mid.y - hp.y) * hn[1] > 0 else -1.0
        off = side * (h["width"] / 2 + d["width"] / 2)
        a, b = hl.project(Point(d["pts"][0])), hl.project(Point(d["pts"][-1]))
        n = max(int(round(abs(b - a) / STATION)), 1)
        newp, newz = [], []
        for t in range(n + 1):
            s = a + (b - a) * t / n
            x, y = along(h["pts"], HS, s)
            nx_, ny_ = float(np.interp(s, HS, [q[0] for q in HN])), float(np.interp(s, HS, [q[1] for q in HN]))
            nl = math.hypot(nx_, ny_) or 1.0
            newp.append((x + nx_ / nl * off, y + ny_ / nl * off)); newz.append(float(np.interp(s, HS, h["z"])))
        d["pts"], d["z"] = newp, np.array(newz)
        d["follows"] = h["id"]
    for d in decks:   # a carriageway edge with a sidewalk deck beside it gets a kerb
        if d["kind"] == "road":
            for k, j in enumerate(d["nbr"]):
                if j is not None and decks[j]["kind"] == "footway":
                    d.setdefault("kerb", [False, False])[k] = True

    # ---- 6. profiles still missing (short spans without lidar): level from a ground end into a building, else
    # straight between the ground at the two ends
    for d in decks:
        if d["z"] is not None:
            continue
        S = arclen(d["pts"])
        g0, g1 = float(terrain.at(*d["pts"][0])), float(terrain.at(*d["pts"][-1]))
        k0, k1 = d["endinfo"][0]["kind"], d["endinfo"][1]["kind"]
        if k0 == "building" and k1 != "building":
            g0 = g1
        elif k1 == "building" and k0 != "building":
            g1 = g0
        d["z"] = np.interp(S, [0, S[-1]], [g0, g1])
        d["unmeasured"] = True
    for i, d in enumerate(decks):   # deck-to-deck joints share one height
        for e in (0, 1):
            info = d["endinfo"][e]
            if info["kind"] == "deck":
                j, f = info["partner"]
                zz = (d["z"][-1 if e else 0] + decks[j]["z"][-1 if f else 0]) / 2
                d["z"][-1 if e else 0] = zz
                decks[j]["z"][-1 if f else 0] = zz

    # ---- 7. sidewalk bands on road decks: an approach sidewalk on an edge no other deck carries
    for d in decks:
        if d["kind"] != "road":
            continue
        walks = [[0.0, 0.0], [0.0, 0.0]]
        P = d["pts"]; N = normals(P)
        for k in (0, 1):   # 0 left, 1 right
            if not d["parapet"][k]:
                continue
            got = []
            for e in (0, 1):
                info = d["endinfo"][e]
                if info["kind"] != "ground":
                    got.append(None)
                    continue
                q, n = (P[-1], N[-1]) if e else (P[0], N[0])
                ln = info["approach"]
                vals = []
                for dist in (4.0, 6.0, 8.0):
                    p = ln.interpolate(dist)
                    base = (p.x - q[0]) * n[0] + (p.y - q[1]) * n[1]
                    cs = cross_section(classes, p.x, p.y, n[0], n[1])
                    if cs["paved"] is None:
                        continue
                    lo, hi = base + cs["paved"][0], base + cs["paved"][1]
                    vals.append((hi - d["width"] / 2) if k == 0 else (-d["width"] / 2 - lo))
                got.append(max(0.0, min(float(np.median(vals)), WALK_MAX)) if vals else 0.0)
            if all(g is not None and g > 1.0 for g in got):
                walks[k] = [round(got[0], 2), round(got[1], 2)]
                d.setdefault("kerb", [False, False])[k] = True
        if any(w[0] > 0 for w in walks):
            d["walks"] = walks

    # a deck beside another lands along a copy of its host's approach (parallel to it), so the two stay side by
    # side past their OSM ends instead of each following its own way (and overlapping where those converge)
    for d in decks:
        if not d.get("follows"):
            continue
        for e in (0, 1):
            info = d["endinfo"][e]
            if info["kind"] != "ground":
                continue
            q = d["pts"][-1] if e else d["pts"][0]
            best = None
            for h in decks:
                if h is d or PRIORITY[h["kind"]] > PRIORITY[d["kind"]]:
                    continue
                for f in (0, 1):
                    hi = h["endinfo"][f]
                    if hi["kind"] != "ground":
                        continue
                    hq = h["pts"][-1] if f else h["pts"][0]
                    dist = math.hypot(hq[0] - q[0], hq[1] - q[1])
                    if dist < 16 and hi["out"][0] * info["out"][0] + hi["out"][1] * info["out"][1] > 0.8 and (best is None or dist < best[0]):
                        best = (dist, hi)
            if best:
                info["approach"] = best[1]["approach"]
                info["hostEnd"] = True

    # ---- 8. land the ground ends, place the building ends
    for d in decks:
        land_ends(d, terrain, classes)

    # ---- 9. lane lines on road decks: the approach's own markings carried across
    marks = approach_markings()
    for d in decks:
        if d["kind"] == "road":
            d["paint"] = deck_paint(d, marks)

    # ---- 10. kerbs: cut streets.json curbs inside the deck footprints
    cut_curbs(decks)

    out = []
    for d in decks:
        rows = d["rows"]
        o = {"id": d["id"], "name": d["name"], "kind": d["kind"], "highway": d["highway"],
             "width": round(d["width"], 2), "lanes": d["lanes"],
             "path": [[round(float(x), 2), round(float(y), 2), round(float(z), 3)] + ([[round(float(v), 3) for v in r]] if r is not None else [])
                      for (x, y), z, r in zip(d["pts"], d["z"], rows)],
             "parapet": d["parapet"]}
        if any(r is not None for r in rows):
            o["xk"] = d["xk"]
        if d.get("walks"):
            o["walks"] = d["walks"]
        if d.get("kerb") and any(d["kerb"]):
            o["kerb"] = d["kerb"]
        if d.get("paint"):
            o["paint"] = d["paint"]
        o["ends"] = d["ends"]
        o["clearance"] = round(d["clearance"], 1)
        o["lidarStations"] = d["lidarStations"]
        out.append(o)
    attach_lights(out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bridges.json").write_text(json.dumps({"bridges": out}, separators=(",", ":")))
    for o in out:
        L = arclen([(p[0], p[1]) for p in o["path"]])[-1]
        ends = " | ".join(e["kind"] + (f" {e['osm']:+.1f} m (was {e['step0']:+.2f})" if e["kind"] == "ground" else "") for e in o["ends"])
        print(f"bridge {o['id']:>16} {o['kind']:8} {o['name'][:24]:24} len {L:5.0f} w {o['width']:5.2f} "
              f"z {o['path'][0][2]:6.2f}..{o['path'][-1][2]:6.2f} clr {o['clearance']:5.1f}  {ends}")
    return out


def land_ends(d, terrain, classes):
    """Extend / trim each ground end to where the deck meets the terrain and ease it in; place building ends."""
    pts, z = list(d["pts"]), np.array(d["z"], dtype=float)
    c = [None] * len(pts)   # per-station cross-profile rows (right edge to left edge), None = level across
    hw = d["width"] / 2
    K = d["xk"] = max(2, int(math.ceil((d["width"] + max(walk_w(d, 0, 0), walk_w(d, 0, 1)) + max(walk_w(d, 1, 0), walk_w(d, 1, 1))) / XSTEP)))
    flip = lambda rows: [None if r is None else r[::-1] for r in rows[::-1]]
    ends = [None, None]
    for e in (0, 1):
        info = d["endinfo"][e]
        if e == 0:   # work on the tail
            pts, z, c = pts[::-1], z[::-1].copy(), flip(c)
        S = arclen(pts)
        L = float(S[-1])
        res = {"kind": info["kind"], "land": 0.0, "abut": 0.0, "osm": 0.0}
        spec = info["spec"]
        if info["kind"] == "ground":
            ln = info["approach"]
            # the approach carries the deck's lateral fit: offset of our tail from the OSM end node
            p0 = ln.interpolate(0)
            dx, dy = pts[-1][0] - p0.x, pts[-1][1] - p0.y

            def xy(s):
                if s <= 0:
                    return along(pts, S, L + s)
                q = ln.interpolate(min(s, ln.length))
                return q.x + dx, q.y + dy

            T = lambda s: float(terrain.at(*xy(s)))
            k6 = int(np.searchsorted(S, max(L - 6.0, 0)))
            g = 0.0 if d.get("unmeasured") or L - S[k6] < 1 else (z[-1] - z[k6]) / (L - S[k6])
            g = float(np.clip(g, -MAX_END_GRADE, MAX_END_GRADE))
            z_end = float(z[-1])
            zl = lambda s: z_end + g * s if s >= 0 else float(np.interp(L + s, S, z))
            t0 = T(0.0)
            # the end zone, dense: from inside the span out along the approach. Each cross-profile column lands on its
            # own: where the ground under it comes up to the deck's line (the ground across a road is not flat, and a
            # sidewalk band can sit over an embankment that rises later than the carriageway's)
            v_lo = -min(0.45 * L, 20.0)
            core = [float(v) for v in (S - L) if v < v_lo - 0.25]
            zone = [float(v) for v in np.arange(v_lo, MAX_EXTEND + 1e-6, ZONE_STEP)]
            vs = core + zone
            P2 = [xy(v) for v in vs]
            N2 = normals(P2)
            wl, wr = walk_w(d, 0, e), walk_w(d, 1, e)
            if e == 0:
                wl, wr = wr, wl   # reversed: left and right swap
            offs = np.linspace(-hw - wr, hw + wl, K + 1)
            nz = len(core)
            zv = np.array(zone)
            G = np.array([terrain.at(P2[i][0] + N2[i][0] * offs, P2[i][1] + N2[i][1] * offs) for i in range(nz, len(vs))])
            D = np.array([zl(v) for v in zone])
            lam, covered = [], []
            for k in range(K + 1):
                above = G[:, k] < D - LAND_SNAP          # the deck still clear of the ground
                inside = np.where(above & (zv <= 0))[0]
                i0 = int(inside[-1]) if len(inside) else -1
                covered.append(i0 < 0 and not above[0])   # the ground is up to the deck all along this column
                after = np.where(~above[i0 + 1:])[0]
                if not len(after):
                    lam.append(None)
                    continue
                i = i0 + 1 + int(after[0])
                # ground still climbing steeply there (the bank up to a raised sidewalk or plaza): land where it
                # levels off, within PLATEAU m, so the deck eases up to the walking level instead of the bank's foot
                j, steps = i, int(round(PLATEAU / ZONE_STEP))
                while j + 2 < len(zv) and j < i + steps and (G[j + 2, k] - G[j, k]) / (2 * ZONE_STEP) > MAX_END_GRADE:
                    j += 1
                if j > i and (G[j + 2, k] - G[j, k]) / (2 * ZONE_STEP) <= MAX_END_GRADE:
                    lam.append(float(zv[j]))
                elif i == 0 or not above[i - 1]:
                    lam.append(float(zv[i]))
                else:   # refine between the stations: where G - (D - SNAP) crosses 0
                    a, b = G[i - 1, k] - D[i - 1] + LAND_SNAP, G[i, k] - D[i] + LAND_SNAP
                    lam.append(float(zv[i - 1] + (zv[i] - zv[i - 1]) * (-a / (b - a) if b != a else 1.0)))
            if all(x is None for x in lam):
                # the approach never comes up to the deck (stairs or a structure the sim does not model): the deck
                # stays as it is, level, and a railing closes its end
                res.update({"unlanded": True, "closed": True, "step0": round(t0 - z_end, 2), "approachWay": info.get("way")})
                if e == 0:
                    pts, z, c = pts[::-1], z[::-1].copy(), flip(c)
                ends[e] = res
                continue
            if any(x is None for x in lam):
                res["unlanded"] = True
                lam = [max(x for x in lam if x is not None) if x is None else x for x in lam]
            # a column lands near the centre's landing: ground that rises into the deck's line further in (a bank, a
            # stair beside it) just covers the deck there
            lc = lam[K // 2]
            # the ground came up to this column far sooner (or was up to it all along): a bank beside the deck
            banked = [x < lc - COLUMN_SPREAD or cov for x, cov in zip(lam, covered)]
            lam = [min(max(x, lc - COLUMN_SPREAD), lc + COLUMN_SPREAD) for x in lam]
            lam_max, lam_min, lam_c = max(lam), min(lam), float(np.interp(0.0, offs, lam))
            v_end = lam_max + TUCK
            # the painted approach 3 m past the deck's end, across it (for the audit's width / offset check), in the
            # path's own frame (+ = left of the path)
            ax, ay = xy(v_end + 2.0); bx, by = xy(v_end + 4.0); cx, cy = xy(v_end + 3.0)
            ux, uy = unit(bx - ax, by - ay)
            cs = cross_section(classes, cx, cy, -uy, ux)
            flipv = (lambda r: None if r is None else [round(-r[1], 2), round(-r[0], 2)]) if e == 0 else (lambda r: None if r is None else [round(r[0], 2), round(r[1], 2)])
            res["approach"] = {k: flipv(v) for k, v in cs.items()}
            # the stations kept: the core, the zone up to the end (and exactly at it)
            keep = [i for i, v in enumerate(vs) if v < v_end - 0.25]
            vs2 = [vs[i] for i in keep] + [v_end]
            pts2 = [P2[i] for i in keep] + [xy(v_end)]
            Gz = lambda v, k: float(np.interp(v, zv, G[:, k]))
            def column(v, k):
                if banked[k]:   # under the bank: on the deck's line or under the ground, whichever is lower
                    return min(zl(v), Gz(v, k) - TUCK_DEPTH)
                lk = lam[k]
                a0 = lk - BLEND
                if v <= a0:
                    return zl(v)
                if v <= lk:
                    ga = (zl(a0 + 0.05) - zl(a0 - 0.05)) / 0.1
                    gk = float(np.clip((Gz(lk + 2.0, k) - Gz(lk, k)) / 2.0, -MAX_END_GRADE, MAX_END_GRADE))   # a stair beyond is not a grade
                    h = hermite((v - a0) / BLEND, zl(a0), ga, Gz(lk, k), gk, BLEND)
                    g = Gz(v, k)
                    if g > h + BANK:   # a bank or a stair beside the deck: it covers the deck there
                        return min(h, g - TUCK_DEPTH)
                    return max(h, g + 0.01) if v < lk - 0.3 else h   # never let the ground show through the deck
                # past its landing a column stays on the deck's line or under the ground, whichever is lower: it
                # never climbs a bank or a stair beside it
                return min(zl(v), Gz(v, k) - TUCK_DEPTH * min(1.0, (v - lk) / TUCK))
            old_row = {round(float(v), 3): r for v, r in zip(S - L, c)}   # the other end's rows
            zz, rr = [], []
            for v in vs2:
                if v <= lam_min - BLEND:
                    zz.append(zl(v)); rr.append(old_row.get(round(v, 3)))
                else:
                    row = np.array([column(v, k) for k in range(K + 1)])
                    zz.append(float(np.interp(0.0, offs, row))); rr.append(row)
            pts, z = pts2, np.array(zz)
            c = rr
            res["land"] = round(v_end - lam_c, 2)   # the centre line meets the ground there
            # and each edge (parapets stop there), [left, right] of the path
            le, ri = (lam[0], lam[K]) if e == 0 else (lam[K], lam[0])
            res["edges"] = [round(v_end - le, 2), round(v_end - ri, 2)]
            res["abut"] = round(v_end - min(0.0, lam_c) + 1.0, 2)
            res["osm"] = round(v_end, 2)
            res["step0"] = round(t0 - z_end, 2)
            res["approachWay"] = info.get("way")
        else:
            if spec.get("at"):   # trim / extend straight along our line to the spec point (already moved onto it)
                ax_, ay_ = spec["at"]
                ux, uy = unit(pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                s_at = float(LineString(pts).project(Point(ax_, ay_)))
                if s_at >= L - 0.05:
                    s_at = L + max(0.0, (ax_ - pts[-1][0]) * ux + (ay_ - pts[-1][1]) * uy)
                keep = [k for k in range(len(pts)) if S[k] < s_at - 0.5]
                zt = float(np.interp(min(s_at, L), S, z))
                pts = [pts[k] for k in keep] + [(pts[-1][0] + ux * (s_at - L), pts[-1][1] + uy * (s_at - L)) if s_at > L else along(pts, S, s_at)]
                z = np.array(list(z[keep]) + [zt]); c = [c[k] for k in keep] + [None]
                res["osm"] = round(s_at - L, 2)
                S = arclen(pts); L = float(S[-1])
            if spec.get("z") is not None:   # ease into the landing height and grade
                zt, gt = float(spec["z"]), float(spec.get("grade", 0.0))
                a0 = L - BLEND
                za = float(np.interp(a0, S, z))
                ga = (float(np.interp(a0 + 0.05, S, z)) - float(np.interp(a0 - 0.05, S, z))) / 0.1
                extra = [float(v) for v in np.arange(a0, L, 1.0)]
                s_all = []
                for v in sorted(set([float(v) for v in S] + extra)):   # no slivers: stations 0.25 m apart at least
                    if s_all and v - s_all[-1] <= 0.25:
                        if v == L:
                            s_all[-1] = v   # the end itself wins
                        continue
                    s_all.append(v)
                pts = [along(pts, S, v) for v in s_all]
                z = np.array([float(np.interp(v, S, z)) if v <= a0 else hermite((v - a0) / BLEND, za, ga, zt, gt, BLEND) for v in s_all])
                old_row = {round(float(v), 3): r for v, r in zip(S, c)}
                c = [old_row.get(round(v, 3)) if v <= a0 else None for v in s_all]
                S = arclen(pts); L = float(S[-1])
            if spec.get("tuck"):   # run on under the landing's surface: a landing edge not square to the deck
                tk = float(spec["tuck"])
                ux, uy = unit(pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                gt = float(spec.get("grade", 0.0))
                pts = pts + [(pts[-1][0] + ux * tk, pts[-1][1] + uy * tk)]
                z = np.array(list(z) + [z[-1] + gt * tk - float(spec.get("tuckDepth", 0.03))])
                c = list(c) + [None]
                res["land"] = round(tk, 2)
        if e == 0:
            pts, z, c = pts[::-1], z[::-1].copy(), flip(c)
        ends[e] = res
    d["pts"], d["z"], d["rows"] = pts, z, c
    d["ends"] = ends


def approach_markings():
    """Lane lines painted on the terrain: streets.json markings and the landscape specs' markings."""
    out = []
    for f, key in ((OUT / "streets.json", "markings"), (OUT / "landscape.json", "markings")):
        if f.exists():
            for m in json.loads(f.read_text()).get(key, []):
                if len(m.get("path", [])) >= 2 and m.get("style") in ("solid", "double", "dashed"):
                    out.append((LineString(m["path"]), m))
    return out


def deck_paint(d, marks):
    """The approach's lane lines carried across a road deck: at each ground end, the markings that cross the
    perpendicular 2-8 m out along the road (parallel to it), as lateral offsets from the deck's centre line. A line
    found at both ends runs from one offset to the other; a line found at one end runs on at its offset (inside the
    deck). Without any, the double yellow centre line over the carriageway (`centre`)."""
    P = d["pts"]; S = arclen(P); L = S[-1]
    N = normals(P)
    found = [[], []]
    hw = d["width"] / 2
    for e in (0, 1):
        if d["ends"][e]["kind"] != "ground":
            continue
        q, n = (P[-1], N[-1]) if e else (P[0], N[0])
        qq = P[-2] if e else P[1]
        ux, uy = unit(q[0] - qq[0], q[1] - qq[1])
        hits = {}
        for dist in (2.0, 4.0, 6.0, 8.0):
            cx, cy = q[0] + ux * dist, q[1] + uy * dist
            cross = LineString([(cx - n[0] * (hw + 1), cy - n[1] * (hw + 1)), (cx + n[0] * (hw + 1), cy + n[1] * (hw + 1))])
            for k, (ln, m) in enumerate(marks):
                if not ln.intersects(cross):
                    continue
                x = ln.intersection(cross)
                pts = [x] if x.geom_type == "Point" else [g for g in getattr(x, "geoms", []) if g.geom_type == "Point"]
                for pt in pts:
                    # parallel to the road there
                    sm = ln.project(pt)
                    a, b = ln.interpolate(max(sm - 1, 0)), ln.interpolate(min(sm + 1, ln.length))
                    mx, my = unit(b.x - a.x, b.y - a.y)
                    if abs(mx * ux + my * uy) < 0.9:
                        continue
                    hits.setdefault(k, []).append((pt.x - cx) * n[0] + (pt.y - cy) * n[1])
        for k, offs in hits.items():
            if len(offs) >= 2:
                m = marks[k][1]
                found[e].append({"off": float(np.median(offs)), "style": m["style"], "colour": m["colour"],
                                 "width": float(m.get("width", 0.12)), "dash": m.get("dash")})
    lines = []
    used = set()
    for a in found[0]:
        best = None
        for j, b in enumerate(found[1]):
            if j in used or b["style"] != a["style"] or b["colour"] != a["colour"]:
                continue
            if abs(b["off"] - a["off"]) < 2.0 and (best is None or abs(b["off"] - a["off"]) < abs(found[1][best]["off"] - a["off"])):
                best = j
        if best is not None:
            used.add(best)
        lines.append((a, found[1][best] if best is not None else a))
    lines += [(b, b) for j, b in enumerate(found[1]) if j not in used]
    out = []
    for a, b in lines:
        if max(abs(a["off"]), abs(b["off"])) > hw - 0.2:
            continue
        p = {"off": [round(a["off"], 2), round(b["off"], 2)], "style": a["style"], "colour": a["colour"], "width": a["width"]}
        if a.get("dash"):
            p["dash"] = a["dash"]
        out.append(p)
    if not any(p["colour"] == "yellow" for p in out):
        c = d.get("centre", 0.0)
        out.append({"off": [c, c], "style": "double", "colour": "yellow", "width": 0.1})
    return out


def walk_w(d, k, e):
    w = d.get("walks")
    return w[k][e] if w else 0.0


def cut_curbs(decks):
    """streets.json kerbs stop at the deck ends: cut them inside each deck footprint, up to its landing."""
    sp = OUT / "streets.json"
    if not sp.exists():
        return
    streets = json.loads(sp.read_text())
    foot = []
    for d in decks:
        pts = d["pts"]
        S = arclen(pts)
        e0 = d["ends"][0]["land"] if d["ends"][0]["kind"] == "ground" else 0.0
        e1 = d["ends"][1]["land"] if d["ends"][1]["kind"] == "ground" else 0.0
        if S[-1] - e1 - e0 < 0.5:
            continue
        ln = substring(LineString(pts), e0, S[-1] - e1)
        extra = max([0.0] + [v for w in (d.get("walks") or []) for v in w])
        foot.append(ln.buffer(d["width"] / 2 + extra + 0.4, cap_style="flat"))
    if not foot:
        return
    cut = unary_union(foot)
    curbs, removed = [], 0.0
    for cb in streets["curbs"]:
        line = LineString(cb["path"] + ([cb["path"][0]] if cb.get("closed") else []))
        if not line.intersects(cut):
            curbs.append(cb)
            continue
        rest = line.difference(cut)
        removed += line.length - rest.length
        if not rest.is_empty and rest.geom_type == "MultiLineString":
            rest = linemerge(rest)
        parts = [rest] if rest.geom_type == "LineString" else list(getattr(rest, "geoms", []))
        marks = [("drops", substring(line, a, b), [kind]) for a, b, kind in cb.get("drops", [])]
        marks += [("soft", substring(line, a, b), []) for a, b in cb.get("soft", [])]     # the lawn behind it stays
        for part in parts:
            if part.geom_type != "LineString" or part.length < 1.5:
                continue
            c = {"path": [[round(x, 2), round(y, 2)] for x, y in part.coords]}
            if part.is_ring and cb.get("closed"):
                c["closed"] = True
                c["path"] = c["path"][:-1]
            kept = {}
            for key, seg, kind in marks:
                ov = seg.intersection(part.buffer(0.01, cap_style="flat"))
                if ov.is_empty or ov.length < 0.05:
                    continue
                cs = [part.project(Point(p)) for g in (getattr(ov, "geoms", None) or [ov]) for p in g.coords]
                kept.setdefault(key, []).append([round(min(cs), 2), round(max(cs), 2), *kind])
            for key, v in kept.items():
                c[key] = sorted(v)
            curbs.append(c)
    streets["curbs"] = curbs
    sp.write_text(json.dumps(streets, separators=(",", ":")))
    print(f"kerbs: {removed:.1f} m cut inside deck footprints")


if __name__ == "__main__":
    if "--lights-only" in sys.argv:
        out = OUT / "bridges.json"
        data = json.loads(out.read_text())
        attach_lights(data["bridges"])
        out.write_text(json.dumps(data, separators=(",", ":")))
    else:
        main()
