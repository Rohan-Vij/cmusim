"""OSM footprints + lidar -> public/data/buildings.json and data/qa_report.md.

Per renderable part the first available source wins (recorded as heightSource):
  override -> osm_height -> osm_levels -> lidar -> default
Hand-built hero buildings come from data/heroes/<slug>.json (schema: data/heroes/README.md) and are merged
over data/overrides.json (a manifest wins on conflict): the building gets `model`, `modelNote`,
`hero` {slug, metrics} and `lighting`; ids in `hideProcedural` are hidden. A manifest with `standalone`
{x, y, type?} (a sculpture or other model that replaces no OSM building) becomes a model-only entry.

    uv run python build_buildings.py [--out <dir>]   (default public/data; --out also redirects qa_report.md)
Buildings with building:part children render their parts and hide the outline
(OSM Simple 3D Buildings). Outlines without parts whose lidar surface shows
clear steps are split into stacked auto-parts (heightSource "lidar", autoParts).
All z values are local (NAVD88 - ELEV_OFFSET).
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely
from rasterio import features
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import Polygon, box, shape as shp_shape
from shapely.ops import unary_union

import lidar_points
import rasters
import roofs
from config import ELEV_OFFSET, OUT, OVERRIDES, QA_REPORT, ROOT, aoi_rect, in_aoi
from osm import OsmData, parse_direction, parse_length, parse_number, polygons_of

LEVEL_H = 3.2
DEFAULT_H = 6.0
SINK = 0.3
SHRINK = 0.75
DELTA_FLAG = 2.0
# OSM building:levels is often counted from the main (uphill) entrance on CMU's hillside
# campus; when confident lidar disagrees by more than this, lidar wins (and it's flagged).
LEVELS_CONFLICT_M = 3.0
LEVELS_CONFLICT_FRAC = 0.25

TYPE_COLOURS = {
    "university": "#c8a47e", "college": "#c8a47e", "school": "#c8a47e",
    "dormitory": "#b98d66", "residential": "#b98d66", "apartments": "#b98d66", "house": "#c9b49a",
    "commercial": "#a7a29a", "retail": "#a7a29a", "office": "#9fa6ad",
    "parking": "#9a9a96", "garage": "#9a9a96", "construction": "#b0aba3",
}
DEFAULT_COLOUR = "#cdbfae"
FLAT_ROOF = "#8d8a86"
PITCHED_ROOF = "#6e5444"


HEROES_DIR = ROOT / "data" / "heroes"


# outline pieces without parts that are kept as mass where parts cover 50-90 % of the outline: opened by REST_OPEN m
# (drops slivers between part and outline edges), at least REST_MIN_AREA m2
REST_OPEN = 2.0
# OSM parking=* values of a multi-storey car park
PARKING_DECKS = {"multi-storey", "multistorey", "multi_storey", "multi-level"}
REST_MIN_AREA = 60.0


def load_overrides():
    if not OVERRIDES.exists():
        return {}
    data = json.loads(OVERRIDES.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_heroes(directory=HEROES_DIR):
    """{osm id: manifest} from data/heroes/*.json (README.md there is the schema)."""
    heroes = {}
    for path in sorted(Path(directory).glob("*.json")) if Path(directory).exists() else []:
        h = json.loads(path.read_text(encoding="utf-8"))
        h.setdefault("slug", path.stem)
        if not h.get("osm"):
            print(f"warn: {path.name} has no 'osm' id; skipped")
            continue
        if h["osm"] in heroes:
            print(f"warn: {path.name} and {heroes[h['osm']]['slug']}.json both claim {h['osm']}; using {path.name}")
        heroes[h["osm"]] = h
    return heroes


def merge_heroes(overrides, heroes):
    """Overrides with the hero manifests applied on top (manifests win on conflict)."""
    out = {k: dict(v) for k, v in overrides.items()}
    for key, h in heroes.items():
        e = out.setdefault(key, {})
        e.pop("hide", None)
        if h.get("model"):
            e["model"] = h["model"]
        if h.get("note") or h.get("name"):
            e["note"] = h.get("note") or h.get("name")
        e["hero"] = {"slug": h["slug"], "metrics": h.get("metrics", {})}
        # the manifest's name labels a building OSM leaves unnamed (maps, tooltips); placeholder names such as
        # "Greek Quad house (way/27630030)" or "(identify) ..." don't
        nm = (h.get("name") or "").strip()
        if nm and not nm.startswith("(") and "(way/" not in nm and "(relation/" not in nm:
            e["name"] = nm
        if h.get("cmu") is False:  # a hand-built neighbour that isn't CMU's: not CMU red on the maps
            e["hero"]["cmu"] = False
        if h.get("lighting"):
            e["lighting"] = h["lighting"]
        for hid in h.get("hideProcedural", []):
            out.setdefault(hid, {})["hide"] = True
    return out


# --------------------------------------------------------------------------- lidar helpers
class Lidar:
    def __init__(self):
        r = rasters.load()
        self.dem = r["dem"]
        self.dsm = r.get("dsm")
        pts = lidar_points.load()
        self.x, self.y, self.z = pts["x"], pts["y"], pts["z"]
        self.tree = shapely.STRtree(shapely.points(self.x, self.y)) if len(self.x) else None
        self.xs, self.ys = rasters.grid_xy()

    def points_in(self, poly):
        if self.tree is None:
            return np.zeros(0, dtype=int)
        idx = self.tree.query(poly, predicate="contains")
        return idx

    def cells_in(self, poly):
        """Grid cell indices (j, i) whose centres fall inside poly."""
        minx, miny, maxx, maxy = poly.bounds
        i0 = max(int(math.floor((minx - rasters.X0) / rasters.CELL)), 0)
        i1 = min(int(math.ceil((maxx - rasters.X0) / rasters.CELL)), rasters.NX - 1)
        j0 = max(int(math.floor((miny - rasters.Y0) / rasters.CELL)), 0)
        j1 = min(int(math.ceil((maxy - rasters.Y0) / rasters.CELL)), rasters.NY - 1)
        if i1 < i0 or j1 < j0:
            return np.zeros(0, int), np.zeros(0, int)
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
        inside = shapely.contains_xy(poly, self.xs[ii], self.ys[jj])
        return jj[inside], ii[inside]

    def ground(self, poly):
        """(min, median) bare-earth elevation under the footprint (NAVD88)."""
        jj, ii = self.cells_in(poly)
        vals = list(self.dem[jj, ii]) if len(jj) else []
        for p in polygons_of(poly):
            bx, by = p.exterior.coords.xy
            vals += list(rasters.sample(self.dem, np.array(bx), np.array(by)))
        vals = np.array(vals)
        return float(vals.min()), float(np.median(vals))

    def top(self, poly, small=False):
        """Lidar roof statistics inside the shrunk footprint, or None."""
        inner = poly.buffer(-SHRINK) if poly.area > 60 else poly.buffer(-0.3)
        if inner.is_empty:
            inner = poly
        idx = self.points_in(inner)
        if len(idx) < 8:
            return None
        z = self.z[idx]
        return {
            "top": float(np.percentile(z, 90 if small else 95)),
            "n": int(len(idx)),
            "density": float(len(idx) / max(inner.area, 1)),
            "spread": float(np.percentile(z, 95) - np.percentile(z, 10)),
            "idx": idx,
            "inner": inner,
        }


# --------------------------------------------------------------------------- step detection
def detect_steps(lid, poly, ground_min):
    """Split a part-less outline into stacked levels from the lidar surface.

    Returns [(polygon, top_navd88)] lowest first, or None if the roof is ~one level.
    """
    if lid.dsm is None or poly.area < 150:
        return None
    inner = poly.buffer(-0.5)
    jj, ii = lid.cells_in(inner)
    if len(jj) < 100:
        return None
    h = lid.dsm[jj, ii] - ground_min
    h = h[np.isfinite(h)]
    if np.percentile(h, 95) - np.percentile(h, 10) < 3.0:
        return None
    # histogram peaks of roof heights (0.5 m bins, smoothed)
    bins = np.arange(0, h.max() + 1.0, 0.5)
    hist, edges = np.histogram(h, bins=bins)
    sm = ndimage.gaussian_filter1d(hist.astype(float), 1.5)
    peaks = [k for k in range(1, len(sm) - 1) if sm[k] >= sm[k - 1] and sm[k] > sm[k + 1]
             and sm[k] > 0.04 * len(h) / 2]
    centres = [(edges[k] + edges[k + 1]) / 2 for k in peaks]
    levels = []
    for c in sorted(centres):
        if c < 2.5:
            continue  # ground-level noise (plazas, courtyards seen through the shrink)
        if levels and c - levels[-1] < 2.5:
            continue
        levels.append(c)
    if len(levels) < 2:
        return None
    levels = levels[:6]
    # label grid around the footprint
    minx, miny, maxx, maxy = poly.bounds
    i0 = max(int(math.floor((minx - rasters.X0) / rasters.CELL)) - 1, 0)
    i1 = min(int(math.ceil((maxx - rasters.X0) / rasters.CELL)) + 1, rasters.NX - 1)
    j0 = max(int(math.floor((miny - rasters.Y0) / rasters.CELL)) - 1, 0)
    j1 = min(int(math.ceil((maxy - rasters.Y0) / rasters.CELL)) + 1, rasters.NY - 1)
    sub = lid.dsm[j0:j1 + 1, i0:i1 + 1] - ground_min
    lv = np.array(levels)
    lab = np.abs(sub[..., None] - lv[None, None, :]).argmin(-1)
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    inside = shapely.contains_xy(poly, lid.xs[ii], lid.ys[jj])
    lab = np.where(inside, lab, -1)
    # majority filter to remove speckle (HVAC units, skylights)
    onehot = np.stack([(lab == k).astype(float) for k in range(len(levels))], -1)
    onehot = ndimage.uniform_filter(onehot, size=(5, 5, 1))
    lab = np.where(inside, onehot.argmax(-1), -1)
    transform = from_origin(rasters.X0 + i0 * rasters.CELL - rasters.CELL / 2,
                            rasters.Y0 + j0 * rasters.CELL - rasters.CELL / 2, rasters.CELL, -rasters.CELL)
    out = []
    for k, lvl in enumerate(levels):
        mask = (lab >= k).astype("uint8")
        if k > 0:
            mask = ndimage.binary_opening(mask, iterations=1).astype("uint8")
        geoms = [shp_shape(g) for g, v in features.shapes(mask, mask=mask.astype(bool), transform=transform) if v == 1]
        region = unary_union(geoms) if geoms else Polygon()
        region = region.simplify(0.75).buffer(0)
        region = poly if k == 0 else region.intersection(poly)
        pieces = [p for p in polygons_of(region) if p.area >= 20]
        if not pieces:
            continue
        # this level's own roof: cells labelled exactly k (higher levels sit on top of it)
        sel = (lab == k) & inside
        top = float(np.percentile(sub[sel], 80)) if sel.sum() >= 10 else lvl
        for p in pieces:
            out.append((p, ground_min + top, k))
    if len({k for _, _, k in out}) < 2:
        return None
    return out


# --------------------------------------------------------------------------- main
def osm_height_info(tags):
    """(height, min_height, source, roof_height) from OSM tags; height/min in metres above ground."""
    h = parse_length(tags.get("height"))
    mh = parse_length(tags.get("min_height"))
    rh = parse_length(tags.get("roof:height"))
    levels = parse_number(tags.get("building:levels"))
    min_level = parse_number(tags.get("building:min_level"))
    roof_levels = parse_number(tags.get("roof:levels")) or 0
    if mh is None and min_level is not None:
        mh = min_level * LEVEL_H
    if h is not None:
        return h, mh or 0.0, "osm_height", rh
    if levels is not None:
        hh = (levels + roof_levels) * LEVEL_H
        if rh is None and roof_levels:
            rh = roof_levels * LEVEL_H
        return hh, mh or 0.0, "osm_levels", rh
    return None, mh or 0.0, None, rh


def colour_of(tags, key="building:colour"):
    c = tags.get(key) or (tags.get("colour") if key == "building:colour" else None)
    if c and (c.startswith("#") and len(c) in (4, 7)):
        return c.lower()
    named = {"white": "#ece9e2", "grey": "#9c9c9c", "gray": "#9c9c9c", "red": "#a2483a",
             "brown": "#7d5a43", "yellow": "#d8c38a", "beige": "#d9c9a8", "black": "#3a3a3a"}
    return named.get(str(c).lower()) if c else None


def main(out_dir=None):
    out_dir = Path(out_dir) if out_dir else OUT
    osm = OsmData()
    heroes = load_heroes()
    overrides = merge_heroes(load_overrides(), heroes)
    lid = Lidar()
    aoi = box(*aoi_rect())

    # ---- collect outlines and parts
    items = []  # dicts: key, tags, geom, is_part
    decks = []  # multi-storey car parks mapped without a building tag
    for w in osm.ways.values():
        t = w.get("tags", {})
        is_part = "building:part" in t and t["building:part"] != "no"
        is_bld = "building" in t and t["building"] != "no"
        if not (is_part or is_bld):
            if t.get("amenity") == "parking" and t.get("parking") in PARKING_DECKS and w["nodes"][0] == w["nodes"][-1]:
                g = osm.way_polygon(w)
                if g is not None:
                    decks.append({"key": f"way/{w['id']}", "tags": {**t, "building": "parking"}, "geom": g, "is_part": False})
            continue
        g = osm.way_polygon(w)
        if g is not None:
            items.append({"key": f"way/{w['id']}", "tags": t, "geom": g, "is_part": is_part and not is_bld})
    # a multi-storey car park (amenity=parking + parking=multi-storey) is a building even without a building tag (the
    # Carnegie Institute garage), unless a building way already covers it
    if decks:
        bld_tree = shapely.STRtree([it["geom"] for it in items])
        for d in decks:
            over = sum(items[k]["geom"].intersection(d["geom"]).area for k in bld_tree.query(d["geom"]))
            if over < 0.3 * d["geom"].area:
                items.append(d)
    for r in osm.rels.values():
        t = r.get("tags", {})
        if t.get("type") != "multipolygon":
            continue
        is_part = "building:part" in t
        if not (is_part or "building" in t):
            continue
        g = osm.relation_polygon(r)
        if g is not None:
            items.append({"key": f"relation/{r['id']}", "tags": t, "geom": g, "is_part": is_part and "building" not in t})
    # ways that are members of a building multipolygon are drawn via the relation
    member_ways = {f"way/{m['ref']}" for r in osm.rels.values()
                   if r.get("tags", {}).get("type") == "multipolygon" and "building" in r.get("tags", {})
                   for m in r.get("members", []) if m["type"] == "way"}
    items = [it for it in items if not (it["key"] in member_ways and "building" not in it["tags"]
                                        and not it["is_part"])]
    items = [it for it in items if it["geom"].intersects(aoi)]
    outlines = [it for it in items if not it["is_part"]]
    parts = [it for it in items if it["is_part"]]

    # ---- assign parts to outlines (largest overlap)
    out_tree = shapely.STRtree([o["geom"] for o in outlines]) if outlines else None
    parts_of = defaultdict(list)
    for p in parts:
        best, best_a = None, 0.0
        if out_tree is not None:
            for k in out_tree.query(p["geom"]):
                a = outlines[k]["geom"].intersection(p["geom"]).area
                if a > best_a:
                    best, best_a = k, a
        if best is not None and best_a > 0.5 * p["geom"].area:
            parts_of[best].append(p)
        else:
            outlines.append({**p, "is_part": False, "orphan_part": True})  # standalone part
    # outlines fully covered by another outline's parts (e.g. duplicate building ways)
    buildings, qa_rows = [], []

    for oi, o in enumerate(outlines):
        okey, otags, ogeom = o["key"], o["tags"], o["geom"]
        ov = overrides.get(okey, {})
        if ov.get("hide"):
            continue
        g_min, g_med = lid.ground(ogeom)
        name = otags.get("name") or otags.get("description") or ov.get("name") or ""
        b = {"id": okey, "name": name, "type": otags.get("building", "yes"), "parts": [],
             "groundMin": round(g_min - ELEV_OFFSET, 3), "flags": []}
        if ov.get("model"):
            b["model"] = ov["model"]
            b["modelNote"] = ov.get("note", "")
        if ov.get("hero"):
            b["hero"] = ov["hero"]
        if ov.get("lighting"):
            b["lighting"] = ov["lighting"]
        renderables = []  # (key, tags, geom, kind)
        child_parts = parts_of.get(oi, [])
        if child_parts:
            renderables = [(p["key"], p["tags"], p["geom"], "part") for p in child_parts]
            covered = unary_union([p["geom"] for p in child_parts])
            if covered.area < 0.9 * ogeom.area:
                b["flags"].append(f"parts cover only {covered.area / ogeom.area:.0%} of outline")
            if covered.area < 0.5 * ogeom.area:
                # a few parts mapped on a big outline (e.g. one wing of Wean Hall): keep the rest of the outline as
                # mass too, or most of the building disappears
                rest = ogeom.difference(covered.buffer(0.05))
                if rest.area > 20.0:
                    renderables.append((okey, otags, rest, "outline"))
                    b["flags"].append("rest of the outline kept as mass")
            elif covered.area < 0.9 * ogeom.area:
                # most of it has parts, but a whole wing has none (David Lawrence Hall's rectangular block beside its
                # round part): keep the wing-sized pieces of the rest (slivers between misaligned part and outline
                # edges are opened away)
                rest = ogeom.difference(covered.buffer(0.05)).buffer(-REST_OPEN, join_style="mitre").buffer(
                    REST_OPEN, join_style="mitre").intersection(ogeom)
                wings = [g for g in polygons_of(rest) if g.area >= REST_MIN_AREA]
                if wings:
                    renderables.append((okey, otags, unary_union(wings), "outline"))
                    b["flags"].append(f"{len(wings)} uncovered wing(s) of the outline kept as mass "
                                      f"({sum(g.area for g in wings):.0f} m2)")
        else:
            renderables = [(okey, otags, ogeom, "outline")]

        for key, tags, geom, kind in renderables:
            pov = overrides.get(key, {}) if key != okey else ov
            if key != okey and pov.get("hide"):
                continue
            for poly in polygons_of(geom):
                b["parts"] += make_parts(lid, key, tags, poly, kind, pov, g_min, b, qa_rows, name)
        if b["parts"] or b.get("model"):
            buildings.append(b)

    buildings += standalone_heroes(heroes, overrides, {b["id"] for b in buildings}, lid)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "buildings.json").write_text(json.dumps({"buildings": buildings}, separators=(",", ":")))
    write_qa(buildings, qa_rows, QA_REPORT if out_dir == OUT else out_dir / "qa_report.md")
    counts = defaultdict(int)
    for b in buildings:
        for p in b["parts"]:
            counts[p["heightSource"]] += 1
    print(f"{len(buildings)} buildings, {sum(len(b['parts']) for b in buildings)} parts; sources {dict(counts)}; "
          f"{len(heroes)} hero manifest(s) -> {out_dir / 'buildings.json'}")
    return buildings


def standalone_heroes(heroes, overrides, emitted, lid):
    """Model-only entries for manifests that replace no OSM building (sculptures, kiosks: `standalone` {x, y, type?}).

    They carry `model`, `hero`, `lighting` like any hero but no procedural `parts`, so the runtime loads the glb
    and draws nothing else for them. A manifest whose `osm` id already matched a building above is not repeated.
    """
    out = []
    for key, h in sorted(heroes.items()):
        st = h.get("standalone")
        if not st or key in emitted or not h.get("model"):
            continue
        ov = overrides.get(key, {})
        x, y = float(st["x"]), float(st["y"])
        if not in_aoi(x, y):
            print(f"warn: standalone hero {h['slug']} at ({x:.0f}, {y:.0f}) is outside the AOI; skipped")
            continue
        g_min, _ = lid.ground(box(x - 1, y - 1, x + 1, y + 1))
        b = {"id": key, "name": h.get("name", h["slug"]), "type": st.get("type", "artwork"), "parts": [],
             "groundMin": round(g_min - ELEV_OFFSET, 3), "flags": ["standalone hero"],
             "model": ov.get("model", h["model"]), "modelNote": ov.get("note", ""), "hero": ov.get("hero")}
        if ov.get("lighting"):
            b["lighting"] = ov["lighting"]
        out.append(b)
    return out


def make_parts(lid, key, tags, poly, kind, ov, ground_min, b, qa_rows, name):
    osm_h, osm_min, osm_src, osm_rh = osm_height_info(tags)
    li = lid.top(poly, small=poly.area < 80)
    lidar_h = (li["top"] - ground_min) if li else None
    tag_shape = tags.get("roof:shape")
    direction = parse_direction(tags.get("roof:direction"))
    orientation = tags.get("roof:orientation")
    colour = ov.get("colour") or colour_of(tags) or TYPE_COLOURS.get(b["type"], DEFAULT_COLOUR)
    roof_colour = ov.get("roof_colour") or colour_of(tags, "roof:colour")

    # height resolution
    min_h = ov.get("min_height", osm_min) or 0.0
    roof_h = ov.get("roof_height", osm_rh)
    levels_conflict = (
        osm_src == "osm_levels" and lidar_h is not None and li["n"] >= 50
        and abs(osm_h - lidar_h) > max(LEVELS_CONFLICT_M, LEVELS_CONFLICT_FRAC * lidar_h)
    )
    if "height" in ov:
        height, src = float(ov["height"]), "override"
    elif osm_src and not levels_conflict:
        height, src = osm_h, osm_src
    elif lidar_h is not None and lidar_h > 1.0:
        height, src = lidar_h, "lidar"
    else:
        height, src = DEFAULT_H, "default"

    # roof shape
    shape, roof_src = None, None
    if ov.get("roof_shape"):
        shape, roof_src = ov["roof_shape"], "override"
    elif tag_shape:
        shape, roof_src = tag_shape, "osm"
    fit = None
    if li is not None and li["n"] >= 40:
        idx = li["idx"]
        fit = roofs.fit_shape(poly, lid.x[idx], lid.y[idx], lid.z[idx] - ground_min)
    if shape is None:
        if fit and fit[0] != "flat":
            shape, roof_src = fit[0], "lidar_fit"
            if roof_h is None:
                roof_h = fit[2]
        else:
            shape, roof_src = "flat", "default"
    if shape == "gabled_across":
        shape, orientation = "gabled", "across"
    shape_n = roofs.normalize_shape(shape)
    if shape_n != "flat" and roof_h is None:
        roof_h = fit[2] if fit and fit[2] > 0.5 else min(3.0, 0.3 * height)
    roof_h = roof_h or 0.0

    delta = None
    if levels_conflict:
        delta = osm_h - lidar_h
        b["flags"].append(f"{key}: OSM building:levels gives {osm_h:.1f} m but lidar shows {lidar_h:.1f} m "
                          f"(Δ {delta:+.1f}); using lidar (levels likely counted from the uphill entrance)")
    elif lidar_h is not None and src in ("osm_height", "osm_levels"):
        delta = height - lidar_h
        if abs(delta) > DELTA_FLAG:
            b["flags"].append(f"{key}: {src} {height:.1f} m vs lidar {lidar_h:.1f} m (Δ {delta:+.1f})")

    # stepped auto-parts for part-less outlines that took their height from lidar
    pieces = None
    if kind == "outline" and src == "lidar" and not ov.get("no_steps"):
        pieces = detect_steps(lid, poly, ground_min)

    base_rows = []
    if pieces:
        out = []
        for k, (pp, top_abs, lvl) in enumerate(pieces):
            h = top_abs - ground_min
            out.append(part_dict(f"{key}#auto{k}", pp, ground_min, 0.0, h, "flat", 0.0, None, None,
                                 colour, roof_colour, "lidar", "lidar_steps", lidar_h, None, li, "auto", lvl))
        base_rows.append((name, key, "lidar (steps)", height, lidar_h, delta, len(pieces), b["flags"]))
        qa_rows += base_rows
        return out
    qa_rows.append((name, key, src, height, lidar_h, delta, 1, list(b["flags"])))
    return [part_dict(key, poly, ground_min, min_h, height, shape_n, roof_h, direction, orientation,
                      colour, roof_colour, src, roof_src, lidar_h, delta, li, kind, None)]


def part_dict(key, poly, ground_min, min_h, height, shape, roof_h, direction, orientation,
              colour, roof_colour, src, roof_src, lidar_h, delta, li, kind, level):
    top = ground_min + height - ELEV_OFFSET
    bottom = (ground_min + min_h - ELEV_OFFSET) if min_h > 0 else (ground_min - SINK - ELEV_OFFSET)
    roof_h = min(roof_h, max(height - min_h - 0.5, 0)) if shape != "flat" else 0.0
    eaves = top - roof_h
    geo = roofs.build(poly, shape, bottom, eaves, roof_h, direction, orientation)
    d = {
        "id": key, "kind": kind, **geo,
        "height": round(height, 2), "minHeight": round(min_h, 2), "top": round(top, 2),
        "heightSource": src, "roofSource": roof_src, "roofHeight": round(roof_h, 2),
        "colour": colour, "roofColour": roof_colour or (FLAT_ROOF if geo["roofShape"] == "flat" else PITCHED_ROOF),
        "area": round(poly.area, 1),
    }
    if lidar_h is not None:
        d["lidarHeight"] = round(lidar_h, 2)
        d["lidarPoints"] = li["n"] if li else 0
    if delta is not None:
        d["delta"] = round(delta, 2)
    if level is not None:
        d["level"] = level
    return d


def write_qa(buildings, rows, qa_path=QA_REPORT):
    lines = ["# Building QA report", "",
             "Generated by `pipeline/build_buildings.py`. Heights in metres above the lowest ground under the footprint.",
             f"Flag threshold: |OSM − lidar| > {DELTA_FLAG} m.", "",
             "| Building | OSM id | Source | Height | Lidar | Δ | Parts |", "|---|---|---|---:|---:|---:|---:|"]
    for name, key, src, h, lh, delta, nparts, _ in sorted(rows, key=lambda r: (r[0] == "", r[0], r[1])):
        lines.append(f"| {name or '—'} | {key} | {src} | {h:.1f} | {'' if lh is None else f'{lh:.1f}'} | "
                     f"{'' if delta is None else f'{delta:+.1f}'} | {nparts} |")
    flagged = [(b["name"] or b["id"], f) for b in buildings for f in b["flags"]]
    lines += ["", "## Flags", ""] + ([f"- **{n}**: {f}" for n, f in flagged] or ["- none"])
    models = [b for b in buildings if b.get("model")]
    lines += ["", "## Hand-built models", ""] + ([f"- {b['name'] or b['id']}: `{b['model']}`"
                                                  + (f" (hero `{b['hero']['slug']}`: {json.dumps(b['hero']['metrics'])})" if b.get("hero") else "")
                                                  for b in models] or ["- none"])
    Path(qa_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None)
