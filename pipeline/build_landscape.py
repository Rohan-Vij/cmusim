"""Validate + merge hand-authored landscape specs -> public/data/landscape.json, public/data/trees.json.

Specs live in data/landscape/<area>.json (one per area, authored by landscaping agents
from Street View / Google Maps references). Local frame metres, x east, y north; angles in
degrees: `heading` = compass (0 = north, 90 = east, clockwise); pattern `angle` = CCW from east.
Every field marked ? is optional; old specs stay valid.

{
  "area": "tepper_quad", "title": "...", "boundary": [[x,y],...], "references": [...], "notes": "...",

  "surfaces": [{"id", "type": SURFACE_TYPES, "polygon": [[x,y],...], "holes"?: [[...]],
                "pattern"?: PATTERNS,        # paving layout (default per type, see DEFAULT_PATTERN)
                "unit"?: [w, l] | m,         # paver / slab / plank size in m (default per type)
                "angle"?: deg,               # joint orientation, CCW from east (default: polygon's long axis)
                "colour"?: "#rrggbb",        # tint override (e.g. buff vs charcoal pavers)
                "stripes"?: m,               # lawn / turf mowing-stripe width (0 = none)
                "density"?: plants per m²,   # planting / mulch / flower_bed / groundcover / meadow scatter
                "mix"?: {PLANT_SPECIES: weight, ...},   # species mix for the scatter (default per type)
                "seed"?: int}],              # vary the scatter deterministically
  "lines":    [{"id", "type": LINE_TYPES, "path": [[x,y],...], "height": m, "width": m, "closed"?: bool,
                "colour"?: "#rrggbb", "material"?: "concrete"|"stone"|"brick"|"granite"|"wood"|"metal",
                "cap"?: bool (coping on walls, default true for wall/seat_wall/retaining_wall/planter_edge),
                "top"?: local z (retaining_wall: a level top at this height instead of `height` over the highest
                ground; for walls standing on a terrain step, where the ground under the line is half way up)}],
                # split_rail_fence: timber posts every 3 m, 2 rails (3 over 1.3 m); lattice_screen: framed lattice panels
                # (white, or material "wood"); gabion_wall: stone baskets in 1 m courses (`width` the depth); gate: a leaf
                # between two piers at the path's first and last points (`height` the leaf; material "wood" = boarded,
                # else a metal picket leaf; a masonry material colours the piers)
  "steps":    [{"id", "bottom": [[x,y],[x,y]], "top": [[x,y],[x,y]], "risers": n,
                "zBottom"?: local z, "zTop"?: local z, "material"?: "concrete"|"stone"|"brick"|"granite",
                "landings"?: [{"after": riser k, "depth": m}],   # flat landings inside the run
                "handrails"?: "none"|"left"|"right"|"both"|"center"|"all",  # left/right looking up the stair
                "cheeks"?: bool}],                               # side walls (default false)
  "ramps":    [{"id", "bottom": [[x,y],[x,y]], "top": [[x,y],[x,y]], "zBottom"?, "zTop"?,
                "material"?: "concrete"|..., "handrails"?: as steps, "curbs"?: bool}],
  "markings": [{"id", "path": [[x,y],...], "style"?: "solid"|"dashed"|"double"|"double_dashed"|"dotted",
                "colour"?: "white"|"yellow"|"blue"|"red"|"green", "width"?: m (0.12),
                "dash"?: [on, off] m, "closed"?: bool,
                "repeat"?: n, "spacing"?: m}],     # n parallel copies offset `spacing` m to the right (track lanes)
                # style "hatch": diagonal stripes (`width` each, `spacing` m apart (1.5), at `angle` deg to the path /
                #   polygon's long axis (45)) inside a closed polygon or a `band` m wide strip centred on the path, with
                #   its outline ("outline": false: stripes only) - hatched bike buffers, median gores
                # style "fill": solid paint over a closed polygon or a `band` (green bike boxes, painted islands)
                # style "kerb": paint on the kerb's face and top (yellow no-parking kerbs); the path runs along the kerb
                #   line with the roadway on its LEFT (as the generated curbs in streets.json)
                # style "bike" | "sharrow" | "arrow": a painted symbol; path = [tail, tip] (where it starts, the way
                #   traffic reads it, its length: bike ~1.8 m, sharrow ~3.4 m, arrow 2.4..7.5 m); "arrow": ARROWS
  "crosswalks": [{"id", "from": [x,y], "to": [x,y], "width"?: m (3), "style"?: "zebra"|"ladder"|"lines"}],
                # from->to is the pedestrian path across the road; bars run parallel to traffic
  "bus_lanes": [...]     # red bus lanes with their lettering, line and turn zones: see pipeline/bus_lanes.py
  "parking":  [{"id", "along": [[x,y],[x,y],...], "side"?: "left"|"right" (of the along direction),
                "stall"?: m (2.7), "depth"?: m (5.5), "angle"?: deg (90 = perpendicular; 0 = parallel stalls along
                the kerb: stall 6.4, depth 2.4, an outer edge line + ticks), "count"?: n,
                "colour"?: "white"|"yellow"|"blue", "wheel_stops"?: bool}],   # -> markings (+ objects)
  "objects":  [{"id", "type": OBJECT_TYPES, "x", "y", "heading"?: deg, ...params}
               | {"id", "type", "along": [[x,y],...], "spacing": m, "offset"?: m, ...params}],
               params (all optional): "size": [w, d, h] (stands/bleachers/scoreboard/pergola/canopy/kiosk/
               fountain/planter/electrical_box/bus_shelter/tent), "rows": n (stands), "count": n (bike_rack hoops,
               cafe_set chairs), "length": m (traffic_signal arm), "height": m (poles/masts/flagpole),
               "colour": "#rrggbb" (main colour)
               flagpole (cloth animated in the live wind: src/landscape/flags.ts): "flag"?: "us" (default, the US flag
               drawn procedurally) | "none" (bare pole) | "#rrggbb" (plain-coloured cloth; a pole "colour" without "flag"
               does the same), "size"?: [fly, 0, hoist] cloth m (default [1.8, 0, 0.95]; hoist 0 = fly x 10/19),
               "height"?: pole m (default 10)
               statue: "size"?: pedestal [w, d, h] (default [1.2, 1.2, 1.6]; h 0 = figure on the ground), "height"?: figure m
               (default 1.9), "pose"?: "standing" (default) | "seated", "pedestal"?: "block" (dressed stone, default) | "rock"
               (rough granite boulder), "colour"?: the figure (bronze default); the figure faces heading.
               column: "size"?: [w, d, h] tapering monumental shaft (default [1.2, 1.2, 12] weathering steel).
               lamp: "head": "cylinder" (white glass cylinder, no lantern); light_post_tall: "head": "bell" (bell lamp on a crook arm).
               cross: wooden three-bar cross, "height"? (3). utility_pole: "light": false = a bare pole (no cobra-head arm).
               flex_post: delineator, "colour" "#f2f2ee" white (default) or yellow, e.g. "#e6b520"; put a row on "along".
               "on_road": true on an object or line says it is meant to stand in a carriageway (else the build warns).
               dumpster / concrete_block / playground / gazebo ("size": [diameter, 0, eave h]): "size"?: [w, d, h].
               banner (src/landscape/banners.ts): "design": BANNER_DESIGNS, "mount"?: "pole" (on a lamp post at x, y;
               panels out along heading + 90, "count": 2 = double) | "blade" (projecting from a wall) | "wall" (flat on a
               facade, facing heading), "size"?: [w, 0, h] panel m, "height"?: panel bottom m, "pole"?: BANNER_POLES (draws
               a post where the data has no lamp)
               sign text (SIGN_TYPES only; src/render/text.ts draws it on the object's face(s)):
               "text": "Line 1\nLine 2"            one face (a leading "^" makes a line half size: "^Oakland 400\nS Craig St")
                     | ["blade 1", "blade 2"]        one entry per face (street_sign: one per blade, both sides)
                     | {"value": str | [str], "font"?: TEXT_FONTS, "colour"?: "#rrggbb" (letters),
                        "align"?: "left"|"center"|"right", "size"?: m (letter height cap),
                        "background"?: "#rrggbb"|"none", "border"?: "#rrggbb" (frame; with an effect, its
                        second tone), "effect"?: "flat"|"carved"|"raised" (incised stone / applied letters),
                        "glow"?: bool (lit at night), "tracking"?: em (letter spacing)},
               "font"?, "align"? (flat shorthands for the same keys). A street_sign without text is named
               from the two nearest OSM roads (public/data/streets.json), blade 1 along the road closest to
               heading + 90. A traffic_signal's mast-arm blade names the street its arm runs along (the nearest
               named road within 40 m whose direction is within 30 degrees of the heading), unless it has text;
               "blade": false leaves the blade off an arm that carries none (no text either). "lettering" is text alone (building names on facades): "size": [w, 0, h] is the
               lettering box, "height" the box centre above the ground, heading = the way the facade faces.
  "ground_text": [{"id", "text": "CARNEGIE MELLON" ("
" splits lines), "at": [x, y] (centre of the text block),
                "heading": deg (compass direction the tops of the letters point; the text reads left to right
                toward heading + 90, so a reader faces `heading`),
                "height_m": m (cap height of a full-size line, 0.05..12),
                "font"?: GROUND_FONTS (default "sans-bold"), "colour"?: "#rrggbb" (default white),
                "opacity"?: 0.1..1 (worn paint: grass / asphalt shows through, default 1),
                "width_m"?: m (stretch or condense the widest line to exactly this width),
                "tracking"?: em (extra letter spacing, -0.2..2), "align"?: "left"|"center"|"right" (lines in a block),
                "line_gap"?: line pitch in cap heights (default 1.4),
                "outline"?: "#rrggbb", "outline_m"?: m (outline width, default 0.08 x height_m)}]
               painted lettering and numbers flat on the ground / turf, drawn from real font glyphs
               (src/render/groundText.ts: SDF glyph atlas, draped on the terrain). Never fake letters with markings.
  "trees":    {"remove": ["t12" | {"x","y","radius"}], "edit": [{"id","h"?,"r"?,"kind"?,"species"?,"form"?,"lights"?}],
               "add": [{"x","y","h","r","kind": TREE_KINDS, "species"?, "form"?: TREE_FORMS, "lights"?,
                        "heroClash"?, "note"?}]},  (heroClash / note: see pipeline/tree_hero_clash.py)
               "lights": string lights on the tree (src/landscape/trees.ts), glowing at night:
                 {"style"?: "wrap" (trunk spiral + limbs + branch tips, default) | "canopy" (draped over the crown),
                  "colour"?: "#rrggbb" (default warm white "#ffd9a0"), "density"?: 0.3..3 (bulb spacing multiplier)}
                 or null to take lights off a tree another spec lit
  "streets":  {"roads": [...], "suppress": [...], "split": [...], "corners": [...], "bays": [...]}   # corrections to the automatic OSM streetscape;
                                                   # see pipeline/build_ground.py (re-run it after editing)
}
Later specs win on overlap; surfaces are drawn in file order on top of OSM ground cover. A generated kerb-ramp tactile
pad (build_ground.py) that a spec paves over is added back on top as a surface of area "kerb_ramps" (lift_kerb_pads).
Trees outside every spec area are corrected in data/tree_overrides.json (applied first; see build_trees.py).
After the edits, trunks standing on paving, the road, a stair or at a door are moved by pipeline/tree_trunks.py (to a
tree grate, unpaved ground or a kerb tree pit; the pits are added as "mulch" surfaces of area "tree_pits").
Every output feature (surface, line, step, ramp, marking, crosswalk, object) carries its source `area`.
Exit code 1 on validation errors (warnings don't fail).

  uv run python build_landscape.py                  # validate all specs, write public/data/landscape.json + trees.json
  uv run python build_landscape.py --check <area>   # validate one spec only, write nothing
                                                   # (--check campus_paths: data/campus_paths.json's steps / ramps)
  uv run python build_landscape.py --out <dir>      # write the outputs to <dir> instead
  --raw <dir> (or env CMUSIM_RAW): raw data directory; lidar trees are read from <dir>/<AOI tag>/trees.json
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import bus_lanes
from config import AOI_TAG, OUT, ROOT, TREES_RAW, aoi_rect, in_aoi

LANDSCAPE_DIR = ROOT / "data" / "landscape"

SURFACE_TYPES = {"lawn", "planting", "mulch", "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "concrete",
                 "asphalt", "parking", "gravel", "stone", "granite", "cobble", "water", "crosswalk", "sports", "turf",
                 "track", "wood_deck", "tactile", "dirt", "sand", "rubber", "flower_bed", "groundcover", "meadow",
                 "setts", "rain_garden"}
PATTERNS = {"none", "slabs", "grid", "running_bond", "herringbone", "basketweave", "flagstone", "planks", "stripes"}
LINE_TYPES = {"hedge", "wall", "seat_wall", "retaining_wall", "fence", "railing", "handrail", "curb", "planter_edge",
              "bollard_row", "chainlink_fence", "picket_fence", "guardrail", "jersey_barrier", "lawn_edge", "rope_fence",
              "tennis_net", "split_rail_fence", "lattice_screen", "gabion_wall", "gate"}
OBJECT_TYPES = {
    # seating / tables
    "bench", "bench_backless", "table", "chair", "cafe_set", "picnic_table", "umbrella",
    # lighting / poles
    "lamp", "lamp_double", "light_post_tall", "bollard", "bollard_light", "field_light", "utility_pole", "flagpole",
    "emergency_phone", "lamp_globe", "pendant_lantern", "gooseneck_light",
    # street
    "fire_hydrant", "traffic_signal", "ped_signal", "street_sign", "stop_sign", "sign", "parking_meter",
    "newspaper_box", "mailbox", "bus_stop_pole", "bus_shelter", "electrical_box", "manhole", "drain", "tree_grate",
    "wheel_stop", "flex_post", "pay_station", "concrete_block",
    # bins / bikes
    "trash", "recycling", "trash_recycling", "bike_rack", "bike_repair_station", "dumpster",
    # planting / features
    "planter", "planter_round", "shrub", "boulder", "sculpture", "fountain", "drinking_fountain",
    # monuments
    "statue", "column", "cross",
    # structures
    "kiosk", "tent", "pergola", "canopy", "info_board", "gazebo", "playground",
    # signage (text: src/render/text.ts)
    "plaque", "lettering",
    # campus banners (fabric: src/landscape/banners.ts)
    "banner",
    # sports
    "stands", "bleachers", "goal_post", "soccer_goal", "scoreboard",
}
TREE_KINDS = {"deciduous", "conifer", "ornamental"}
TREE_FORMS = {"round", "oval", "columnar", "vase", "weeping", "conifer", "ornamental", "spreading"}
LIGHT_STYLES = {"wrap", "canopy"}
PLANT_SPECIES = {"boxwood", "shrub", "azalea", "hydrangea", "juniper", "yew", "grass", "tall_grass", "perennial",
                 "fern", "groundcover", "flowers_yellow", "flowers_purple", "flowers_red", "flowers_white",
                 "flowers_pink", "rose"}
PLANTED = {"planting", "mulch", "flower_bed", "groundcover", "meadow", "rain_garden"}
MARK_STYLES = {"solid", "dashed", "double", "double_dashed", "dotted", "hatch", "fill", "kerb", "bike", "sharrow", "arrow"}
ARROWS = {"straight", "left", "right", "straight_left", "straight_right", "left_right"}
MARK_COLOURS = {"white", "yellow", "blue", "red", "green"}
HANDRAILS = {"none", "left", "right", "both", "center", "all"}
STEP_MATERIALS = {"concrete", "stone", "brick", "granite"}
LINE_MATERIALS = {"concrete", "stone", "brick", "granite", "wood", "metal"}
SIZED = {"stands", "bleachers", "scoreboard", "pergola", "canopy", "kiosk", "fountain", "planter", "planter_round",
         "electrical_box", "bus_shelter", "tent", "info_board", "lettering", "banner", "flagpole", "statue", "column",
         "dumpster", "playground", "gazebo", "concrete_block"}
STATUE_POSES = {"standing", "seated"}
STATUE_PEDESTALS = {"block", "rock"}
LAMP_HEADS = {"lamp": "cylinder", "light_post_tall": "bell"}
# banner fields (src/landscape/banners.ts): design id, mount, optional post where the data has no lamp
BANNER_DESIGNS = {"cmu_red", "cmu_mark", "cmu_tartan", "event_white", "we_cultivate", "doherty_entrance"}
BANNER_MOUNTS = {"pole", "blade", "wall"}
BANNER_POLES = {"lantern", "globe", "disc"}
# flagpole cloth (src/landscape/flags.ts): the US flag, none, or a plain '#rrggbb'
FLAG_KINDS = {"us", "none"}
# objects that carry a "text" field (rendered on their faces by src/render/text.ts)
SIGN_TYPES = {"sign", "info_board", "street_sign", "stop_sign", "plaque", "bus_stop_pole", "kiosk", "lettering",
              "traffic_signal"}
# sign and ground lettering share the faces of src/render/groundText.ts (sign text: src/render/text.ts)
GROUND_FONTS = {"sans", "sans-bold", "serif", "condensed", "mono", "block", "condensed-bold", "slab", "roman", "athletic"}
TEXT_FONTS = GROUND_FONTS
TEXT_EFFECTS = {"flat", "carved", "raised"}
GROUND_TEXT_KEYS = {"id", "text", "at", "heading", "height_m", "font", "colour", "opacity", "width_m", "tracking",
                    "align", "line_gap", "outline", "outline_m"}
TEXT_ALIGN = {"left", "center", "right"}
TEXT_KEYS = {"font", "colour", "align", "size", "background", "border", "effect", "glow", "tracking"}
# OSM name -> street-sign wording (Pittsburgh blades abbreviate the street type and the direction)
ABBREV = {"Avenue": "Ave", "Street": "St", "Road": "Rd", "Place": "Pl", "Boulevard": "Blvd", "Drive": "Dr",
          "Lane": "Ln", "Terrace": "Ter", "Court": "Ct", "North": "N", "South": "S", "East": "E", "West": "W"}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class Report:
    def __init__(self, area):
        self.area, self.errors, self.warnings = area, [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def _pts(v, n_min, rep, ctx):
    try:
        pts = [(float(p[0]), float(p[1])) for p in v]
    except Exception:
        rep.err(f"{ctx}: coordinates must be [[x,y],...]")
        return None
    if len(pts) < n_min:
        rep.err(f"{ctx}: needs at least {n_min} points")
        return None
    if not all(in_aoi(x, y, 40) for x, y in pts):
        rep.err(f"{ctx}: point outside the world (AOI + 40 m: x {aoi_rect(40)[0]:.0f}..{aoi_rect(40)[2]:.0f}, "
                f"y {aoi_rect(40)[1]:.0f}..{aoi_rect(40)[3]:.0f})")
    return pts


def _xy(v, rep, ctx):
    p = _pts([v] if v is not None else [], 1, rep, ctx)
    return None if p is None else p[0]


def _num(d, key, lo, hi, rep, ctx, default=None):
    if key not in d:
        return default
    try:
        v = float(d[key])
    except (TypeError, ValueError):
        rep.err(f"{ctx}: {key} must be a number")
        return default
    if not lo <= v <= hi:
        rep.err(f"{ctx}: {key} {v} outside {lo}..{hi}")
        return default
    return v


def _colour(d, rep, ctx):
    c = d.get("colour")
    if c is None:
        return None
    if not isinstance(c, str) or not HEX.match(c):
        rep.err(f"{ctx}: colour must be '#rrggbb'")
        return None
    return c.lower()


def principal_angle(poly):
    try:
        c = list(poly.minimum_rotated_rectangle.exterior.coords)
    except Exception:
        return 0.0
    best, ang = -1, 0.0
    for a, b in zip(c, c[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d > best:
            best, ang = d, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return round(ang % 180, 1)


def load_buildings():
    path = OUT / "buildings.json"
    if not path.exists():
        return None
    polys = []
    for b in json.loads(path.read_text())["buildings"]:
        for p in b["parts"]:
            try:
                polys.append(Polygon(p["outer"]))
            except Exception:
                pass
    u = shapely.union_all(polys)
    shapely.prepare(u)
    return u


def _r(v):
    return round(v, 2)


def sign_name(osm_name):
    """'South Craig Street' -> 'S Craig St' (street-sign wording)."""
    return " ".join(ABBREV.get(w, w) for w in osm_name.split())


def _text(o, rep, ctx):
    """Normalized sign text of an object spec: (text, style), or (None, None). text is a str or a list of str."""
    t = o.get("text")
    if t is None:
        if "font" in o or "align" in o:
            rep.warn(f"{ctx}: font/align without text")
        return None, None
    style = {}
    if isinstance(t, dict):
        style = {k: v for k, v in t.items() if k != "value"}
        t = t.get("value")
    for k in ("font", "align"):
        if k in o:
            style.setdefault(k, o[k])
    if not ((isinstance(t, str) and t.strip()) or (isinstance(t, list) and t and all(isinstance(v, str) for v in t))):
        rep.err(f"{ctx}: text must be a non-empty string, a list of strings or {{'value': ...}}")
        return None, None
    if o.get("type") not in SIGN_TYPES:
        rep.warn(f"{ctx}: text is only drawn on {sorted(SIGN_TYPES)}")
    bad = set(style) - TEXT_KEYS
    if bad:
        rep.err(f"{ctx}: unknown text keys {sorted(bad)}")
    if "font" in style and style["font"] not in TEXT_FONTS:
        rep.err(f"{ctx}: font {style['font']!r} not in {sorted(TEXT_FONTS)}")
    if "align" in style and style["align"] not in TEXT_ALIGN:
        rep.err(f"{ctx}: align {style['align']!r} not in {sorted(TEXT_ALIGN)}")
    for k in ("colour", "border"):
        if k in style and not (isinstance(style[k], str) and HEX.match(style[k])):
            rep.err(f"{ctx}: text {k} must be '#rrggbb'")
    bg = style.get("background")
    if bg is not None and not (bg == "none" or (isinstance(bg, str) and HEX.match(bg))):
        rep.err(f"{ctx}: text background must be '#rrggbb' or 'none'")
    if "size" in style:
        try:
            style["size"] = float(style["size"])
            if not 0.02 <= style["size"] <= 5:
                raise ValueError
        except (TypeError, ValueError):
            rep.err(f"{ctx}: text size must be 0.02..5 m")
    if "effect" in style and style["effect"] not in TEXT_EFFECTS:
        rep.err(f"{ctx}: text effect {style['effect']!r} not in {sorted(TEXT_EFFECTS)}")
    if "glow" in style and not isinstance(style["glow"], bool):
        rep.err(f"{ctx}: text glow must be true or false")
    if "tracking" in style and not (isinstance(style["tracking"], (int, float)) and -0.2 <= style["tracking"] <= 2):
        rep.err(f"{ctx}: text tracking must be -0.2..2 em")
    return t, style


def load_roads(out_dir=None):
    """Named OSM carriageways from streets.json (build_ground.py runs before this step in build_all)."""
    for d in (Path(out_dir) if out_dir else None, OUT):
        p = d / "streets.json" if d else None
        if p and p.exists():
            roads = json.loads(p.read_text())["roads"]
            return [(r["name"], LineString(r["path"])) for r in roads if r.get("name") and len(r.get("path", [])) >= 2]
    return []


LIES_ON_ROAD = {"flex_post", "manhole", "drain", "wheel_stop"}     # objects that belong on a carriageway


def load_carriageways(out_dir=None):
    """[(name, polygon)] of the streets.json roads."""
    for d in (Path(out_dir) if out_dir else None, OUT):
        p = d / "streets.json" if d else None
        if p and p.exists():
            return [(r["name"] or r["cls"], LineString(r["path"]).buffer(r["width"] / 2, cap_style="flat"))
                    for r in json.loads(p.read_text())["roads"] if len(r.get("path", [])) >= 2]
    return []


def warn_on_road(part, spec, carriageways, rep, inside=0.25):
    """Things that stand in a carriageway by more than `inside` m: a slip of the spec unless it says "on_road": true."""
    meant = {str(o.get("id")) for k in ("objects", "lines") for o in spec.get(k, []) if o.get("on_road")}
    own = lambda i: str(i).split(":")[-1].split(".")[0]
    tree = shapely.STRtree([g for _, g in carriageways]) if carriageways else None
    if tree is None:
        return
    for o in part["objects"]:
        if o["type"] in LIES_ON_ROAD or own(o["id"]) in meant:
            continue
        p = Point(o["x"], o["y"])
        for j in tree.query(p, predicate="intersects"):
            name, g = carriageways[j]
            d = g.boundary.distance(p)
            if d > inside:
                rep.warn(f"object {o['id']}: a {o['type']} {d:.1f} m inside the carriageway of {name} at ({p.x:.1f}, {p.y:.1f})")
                break
    for o in part["lines"]:
        if o["type"] in ("curb", "lawn_edge") or own(o["id"]) in meant or len(o["path"]) < 2:
            continue
        line = LineString(o["path"])
        for j in tree.query(line, predicate="intersects"):
            name, g = carriageways[j]
            n = line.intersection(g.buffer(-inside)).length
            if n > 1:
                rep.warn(f"line {o['id']}: {n:.1f} m of {o['type']} inside the carriageway of {name}")


def street_names(x, y, heading, roads, radius=35.0):
    """[blade 1, blade 2] for a street_sign at (x, y): the two nearest differently named roads within
    `radius`. Blade 1 lies along the object's X axis (compass heading + 90) and gets the road whose direction
    is closest to it."""
    pt = Point(x, y)
    best = {}
    for name, line in roads:
        d = line.distance(pt)
        if d <= radius and d < best.get(name, (1e9, 0))[0]:
            s = line.project(pt)
            a, b = line.interpolate(max(s - 3, 0)), line.interpolate(min(s + 3, line.length))
            best[name] = (d, math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 180)
    near = sorted(best.items(), key=lambda kv: kv[1][0])[:2]
    if len(near) < 2:
        return None
    axis = (heading + 90) % 180

    def diff(bearing):
        d = abs(bearing - axis)
        return min(d, 180 - d)

    (n1, (_, b1)), (n2, (_, b2)) = near
    if diff(b2) < diff(b1):
        n1, n2 = n2, n1
    return [sign_name(n1), sign_name(n2)]


def arm_street_name(x, y, heading, roads, radius=40.0, tol=30.0):
    """The street a signal's mast arm (pointing along `heading`) runs along: its blade names it."""
    pt = Point(x, y)
    best = None
    for name, line in roads:
        d = line.distance(pt)
        if d > radius:
            continue
        s = line.project(pt)
        a, b = line.interpolate(max(s - 3, 0)), line.interpolate(min(s + 3, line.length))
        diff = abs(math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 180 - heading % 180)
        if min(diff, 180 - diff) <= tol and (best is None or d < best[0]):
            best = (d, name)
    return sign_name(best[1]) if best else None


def validate(spec, buildings, rep, roads=None):
    out = {"surfaces": [], "lines": [], "steps": [], "ramps": [], "markings": [], "crosswalks": [], "objects": [],
           "groundText": []}
    ids = set()

    def uid(item, kind, k):
        i = item.get("id") or f"{kind}{k}"
        if i in ids:
            rep.err(f"duplicate id {i}")
        ids.add(i)
        return f"{spec['area']}:{i}"

    # ---------------------------------------------------------------- surfaces
    for k, s in enumerate(spec.get("surfaces", [])):
        ctx = f"surface {s.get('id', k)}"
        if s.get("type") not in SURFACE_TYPES:
            rep.err(f"{ctx}: type {s.get('type')!r} not in {sorted(SURFACE_TYPES)}")
            continue
        ring = _pts(s.get("polygon", []), 3, rep, ctx)
        holes = [_pts(h, 3, rep, ctx + " hole") for h in s.get("holes", [])]
        if ring is None or any(h is None for h in holes):
            continue
        poly = Polygon(ring, holes)
        if not poly.is_valid:
            rep.warn(f"{ctx}: self-intersecting polygon repaired")
            poly = poly.buffer(0)
        if poly.area < 0.2:
            rep.warn(f"{ctx}: tiny ({poly.area:.2f} m²)")
        opts = {}
        if "pattern" in s:
            if s["pattern"] not in PATTERNS:
                rep.err(f"{ctx}: pattern {s['pattern']!r} not in {sorted(PATTERNS)}")
            else:
                opts["pattern"] = s["pattern"]
        if "unit" in s:
            u = s["unit"]
            u = [u, u] if isinstance(u, (int, float)) else u
            try:
                u = [float(u[0]), float(u[1])]
                if not all(0.05 <= v <= 10 for v in u):
                    raise ValueError
                opts["unit"] = u
            except Exception:
                rep.err(f"{ctx}: unit must be m or [w, l] with 0.05..10 m")
        opts["angle"] = _num(s, "angle", -360, 360, rep, ctx, principal_angle(poly))
        c = _colour(s, rep, ctx)
        if c:
            opts["colour"] = c
        st = _num(s, "stripes", 0, 20, rep, ctx)
        if st is not None:
            opts["stripes"] = st
        d = _num(s, "density", 0, 20, rep, ctx)
        if d is not None:
            opts["density"] = d
        if "mix" in s:
            mix = s["mix"]
            if not isinstance(mix, dict) or not mix:
                rep.err(f"{ctx}: mix must be {{species: weight}}")
            else:
                bad = [m for m in mix if m not in PLANT_SPECIES]
                if bad:
                    rep.err(f"{ctx}: mix species {bad} not in {sorted(PLANT_SPECIES)}")
                else:
                    opts["mix"] = {m: float(w) for m, w in mix.items()}
        if ("mix" in s or "density" in s) and s["type"] not in PLANTED:
            rep.warn(f"{ctx}: density/mix only scatter plants on {sorted(PLANTED)}")
        if "seed" in s:
            opts["seed"] = int(s["seed"])
        rings = []
        for g in getattr(poly, "geoms", [poly]):
            rings.append([list(map(lambda c: [_r(c[0]), _r(c[1])], g.exterior.coords[:-1]))] +
                         [[[_r(x), _r(y)] for x, y in h.coords[:-1]] for h in g.interiors])
        for r in rings:
            out["surfaces"].append({"id": uid(s, "s", k), "type": s["type"], "rings": r, **opts})

    # ---------------------------------------------------------------- lines
    for k, l in enumerate(spec.get("lines", [])):
        ctx = f"line {l.get('id', k)}"
        if l.get("type") not in LINE_TYPES:
            rep.err(f"{ctx}: type {l.get('type')!r} not in {sorted(LINE_TYPES)}")
            continue
        path = _pts(l.get("path", []), 2, rep, ctx)
        if path is None:
            continue
        h, w = float(l.get("height", 0.9)), float(l.get("width", 0.4))
        max_h = 15 if l["type"] == "retaining_wall" else 6
        if not (0.01 <= h <= max_h) or not (0.02 <= w <= 4):
            rep.err(f"{ctx}: height {h} / width {w} out of range")
        if buildings is not None and LineString(path).within(buildings):
            rep.warn(f"{ctx}: entirely inside a building footprint")
        item = {"id": uid(l, "l", k), "type": l["type"], "path": [[_r(x), _r(y)] for x, y in path],
                "height": h, "width": w, "closed": bool(l.get("closed", False))}
        c = _colour(l, rep, ctx)
        if c:
            item["colour"] = c
        if "material" in l:
            if l["material"] not in LINE_MATERIALS:
                rep.err(f"{ctx}: material {l['material']!r} not in {sorted(LINE_MATERIALS)}")
            else:
                item["material"] = l["material"]
        if "cap" in l:
            item["cap"] = bool(l["cap"])
        if "top" in l:
            if l["type"] != "retaining_wall":
                rep.err(f"{ctx}: 'top' is for retaining_wall only")
            else:
                item["top"] = _r(float(l["top"]))
        out["lines"].append(item)

    # ---------------------------------------------------------------- steps + ramps
    def stair_like(s, ctx, kind, k):
        b, t = _pts(s.get("bottom", []), 2, rep, ctx + " bottom"), _pts(s.get("top", []), 2, rep, ctx + " top")
        if b is None or t is None:
            return None
        item = {"id": uid(s, kind, k), "bottom": [list(p) for p in b[:2]], "top": [list(p) for p in t[:2]],
                "material": s.get("material", "concrete")}
        if item["material"] not in STEP_MATERIALS:
            rep.err(f"{ctx}: material {item['material']!r} not in {sorted(STEP_MATERIALS)}")
        for key in ("zBottom", "zTop"):
            if key in s:
                item[key] = float(s[key])
        hr = s.get("handrails", "none")
        if hr not in HANDRAILS:
            rep.err(f"{ctx}: handrails {hr!r} not in {sorted(HANDRAILS)}")
        elif hr != "none":
            item["handrails"] = hr
        return item

    for k, s in enumerate(spec.get("steps", [])):
        ctx = f"steps {s.get('id', k)}"
        item = stair_like(s, ctx, "st", k)
        n = int(s.get("risers", 0))
        if item is None:
            continue
        if not 1 <= n <= 80:
            rep.err(f"{ctx}: risers must be 1..80")
            continue
        item["risers"] = n
        run = math.dist([(a + b) / 2 for a, b in zip(*item["bottom"])], [(a + b) / 2 for a, b in zip(*item["top"])])
        lands = []
        for L in s.get("landings", []):
            try:
                after, depth = int(L["after"]), float(L["depth"])
            except Exception:
                rep.err(f"{ctx}: landings need after (riser index) and depth (m)")
                continue
            if not 1 <= after < n or not 0.3 <= depth <= 30:
                rep.err(f"{ctx}: landing after={after} depth={depth} out of range")
                continue
            lands.append({"after": after, "depth": depth})
        if lands:
            item["landings"] = sorted(lands, key=lambda L: L["after"])
            tread = (run - sum(L["depth"] for L in lands)) / n
            if tread < 0.2:
                rep.err(f"{ctx}: landings leave {tread:.2f} m per tread (run {run:.1f} m)")
        elif run / n < 0.2 or run / n > 1.5:
            rep.warn(f"{ctx}: tread depth {run / n:.2f} m looks odd (run {run:.1f} m / {n} risers)")
        if s.get("cheeks"):
            item["cheeks"] = True
        out["steps"].append(item)

    for k, s in enumerate(spec.get("ramps", [])):
        ctx = f"ramp {s.get('id', k)}"
        item = stair_like(s, ctx, "rp", k)
        if item is None:
            continue
        if s.get("curbs"):
            item["curbs"] = True
        out["ramps"].append(item)

    # ---------------------------------------------------------------- markings / crosswalks / parking
    def add_marking(m, ctx, mid, path=None):
        path = path or _pts(m.get("path", []), 2, rep, ctx)
        if path is None:
            return
        style, colour = m.get("style", "solid"), m.get("colour", "white")
        if style not in MARK_STYLES:
            rep.err(f"{ctx}: style {style!r} not in {sorted(MARK_STYLES)}")
            return
        if colour not in MARK_COLOURS:
            rep.err(f"{ctx}: colour {colour!r} not in {sorted(MARK_COLOURS)}")
            return
        width = _num(m, "width", 0.03, 5, rep, ctx, 0.12)
        if m.get("closed"):
            path = path + [path[0]]
        if style in ("hatch", "fill", "kerb", "bike", "sharrow", "arrow"):
            item = {"id": mid, "path": [[_r(x), _r(y)] for x, y in path], "style": style, "colour": colour, "width": width}
            if style in ("hatch", "fill"):
                closed = len(path) >= 4 and path[0] == path[-1]
                if "band" in m:
                    item["band"] = _num(m, "band", 0.3, 20, rep, ctx, 1.5)
                elif not closed:
                    rep.err(f"{ctx}: a {style} needs a closed polygon (closed: true) or a band width (band: m) along the path")
                    return
                if style == "hatch":
                    for key, lo, hi in (("spacing", 0.3, 10), ("angle", 10, 170)):
                        v = _num(m, key, lo, hi, rep, ctx)
                        if v is not None:
                            item[key] = v
                    if m.get("outline") is False:
                        item["outline"] = False
            elif style in ("bike", "sharrow", "arrow"):
                if len(path) != 2:
                    rep.err(f"{ctx}: a {style} symbol's path is [tail, tip] (2 points: where it starts and the way it points)")
                    return
                if not 0.5 <= math.dist(*path) <= 12:
                    rep.err(f"{ctx}: symbol length {math.dist(*path):.1f} m outside 0.5..12")
                    return
                if style == "arrow":
                    kind = m.get("arrow", "straight")
                    if kind not in ARROWS:
                        rep.err(f"{ctx}: arrow {kind!r} not in {sorted(ARROWS)}")
                        return
                    item["arrow"] = kind
            out["markings"].append(item)
            return
        base = LineString(path)
        n, sp = int(m.get("repeat", 1)), float(m.get("spacing", 1.22))
        if not 1 <= n <= 60:
            rep.err(f"{ctx}: repeat must be 1..60")
            return
        for j in range(n):
            g = base if j == 0 else base.offset_curve(-sp * j, join_style="round")
            for piece in ([g] if g.geom_type == "LineString" else list(getattr(g, "geoms", []))):
                if piece.length < 0.05:
                    continue
                item = {"id": f"{mid}" + (f".{j}" if n > 1 else ""), "path": [[_r(x), _r(y)] for x, y in piece.coords],
                        "style": style, "colour": colour, "width": width}
                if "dash" in m:
                    try:
                        item["dash"] = [float(m["dash"][0]), float(m["dash"][1])]
                    except Exception:
                        rep.err(f"{ctx}: dash must be [on, off]")
                out["markings"].append(item)

    for k, m in enumerate(spec.get("markings", [])):
        add_marking(m, f"marking {m.get('id', k)}", uid(m, "m", k))

    for k, c in enumerate(spec.get("crosswalks", [])):
        ctx = f"crosswalk {c.get('id', k)}"
        a, b = _xy(c.get("from"), rep, ctx + " from"), _xy(c.get("to"), rep, ctx + " to")
        if a is None or b is None:
            continue
        style = c.get("style", "zebra")
        if style not in ("zebra", "ladder", "lines"):
            rep.err(f"{ctx}: style {style!r} not in zebra/ladder/lines")
            continue
        out["crosswalks"].append({"id": uid(c, "cw", k), "a": [_r(a[0]), _r(a[1])], "b": [_r(b[0]), _r(b[1])],
                                  "width": _num(c, "width", 1, 10, rep, ctx, 3.0), "style": style})

    for k, p in enumerate(spec.get("parking", [])):
        ctx = f"parking {p.get('id', k)}"
        pid = uid(p, "pk", k)
        path = _pts(p.get("along", []), 2, rep, ctx)
        if path is None:
            continue
        line = LineString(path)
        parallel = p.get("angle") in (0, 0.0)
        stall = _num(p, "stall", 1.8, 8, rep, ctx, 6.4 if parallel else 2.7)
        depth = _num(p, "depth", 2, 8, rep, ctx, 2.4 if parallel else 5.5)
        ang = math.radians(90.0 if parallel else _num(p, "angle", 20, 160, rep, ctx, 90.0))
        side = -1 if p.get("side", "left") == "right" else 1
        if parallel:
            # parallel stalls: the outer edge line `depth` m out from `along` (the kerb side) + a tick at every stall end
            edge = line.offset_curve(side * depth, join_style="round")
            for piece in ([edge] if edge.geom_type == "LineString" else list(getattr(edge, "geoms", []))):
                add_marking({"style": "solid", "colour": p.get("colour", "white"), "width": 0.1}, ctx, f"{pid}.edge",
                            list(piece.coords))
        count = int(p.get("count", max(int(line.length / (stall / math.sin(ang))), 1)))
        colour = p.get("colour", "white")
        spacing = stall / math.sin(ang)
        for j in range(count + 1):
            d = j * spacing
            if d > line.length + 0.01:
                break
            q0 = line.interpolate(d)
            q1 = line.interpolate(min(d + 0.1, line.length)) if d + 0.1 <= line.length else line.interpolate(d)
            q_ = line.interpolate(max(d - 0.1, 0))
            tx, ty = (q1.x - q_.x), (q1.y - q_.y)
            tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            nx, ny = -ty * side, tx * side  # toward the stalls
            dx = math.cos(ang) * tx + math.sin(ang) * nx
            dy = math.cos(ang) * ty + math.sin(ang) * ny
            end = (q0.x + dx * depth, q0.y + dy * depth)
            add_marking({"style": "solid", "colour": colour, "width": 0.1}, ctx, f"{pid}.{j}",
                        [(q0.x, q0.y), end])
            if p.get("wheel_stops") and j < count:
                mid_d = d + spacing / 2
                if mid_d <= line.length:
                    qm = line.interpolate(mid_d)
                    ws = (qm.x + dx * (depth - 0.8), qm.y + dy * (depth - 0.8))
                    out["objects"].append({"id": f"{pid}.ws{j}", "type": "wheel_stop", "x": _r(ws[0]), "y": _r(ws[1]),
                                           "heading": round(math.degrees(math.atan2(dx, dy)), 1)})

    # ---------------------------------------------------------------- objects
    def params(o, ctx):
        p = {}
        if "size" in o:
            try:
                sz = [float(v) for v in o["size"]]
                if len(sz) == 2:
                    sz.append(0)
                if len(sz) != 3 or not all(0 <= v <= 120 for v in sz):
                    raise ValueError
                p["size"] = sz
            except Exception:
                rep.err(f"{ctx}: size must be [w, d, h] m")
            if o["type"] not in SIZED:
                rep.warn(f"{ctx}: size is ignored for {o['type']} (only {sorted(SIZED)})")
        for key, lo, hi in (("rows", 1, 60), ("count", 1, 40), ("length", 1, 25), ("height", 0.3, 60)):
            v = _num(o, key, lo, hi, rep, ctx)
            if v is not None:
                p[key] = v
        c = _colour(o, rep, ctx)
        if c:
            p["colour"] = c
        if "blade" in o:
            if o["type"] != "traffic_signal" or not isinstance(o["blade"], bool):
                rep.err(f"{ctx}: blade must be true or false, and only on a traffic_signal")
            elif not o["blade"]:
                p["blade"] = False
        if "flag" in o:
            f = o["flag"]
            if o["type"] != "flagpole":
                rep.err(f"{ctx}: flag is only for a flagpole")
            elif f in FLAG_KINDS or (isinstance(f, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", f)):
                p["flag"] = f
            else:
                rep.err(f"{ctx}: flag {f!r} must be one of {sorted(FLAG_KINDS)} or '#rrggbb'")
        if "light" in o:
            if o["type"] != "utility_pole" or not isinstance(o["light"], bool):
                rep.err(f"{ctx}: light must be true or false, and only on a utility_pole")
            elif not o["light"]:
                p["light"] = False
        if "head" in o:
            if LAMP_HEADS.get(o["type"]) != o["head"]:
                rep.err(f"{ctx}: head {o['head']!r} does not go with {o['type']} (only {LAMP_HEADS})")
            else:
                p["head"] = o["head"]
        for key, allowed in (("pose", STATUE_POSES), ("pedestal", STATUE_PEDESTALS)):
            if key in o:
                if o["type"] != "statue":
                    rep.err(f"{ctx}: {key} is only for a statue")
                elif o[key] not in allowed:
                    rep.err(f"{ctx}: {key} {o[key]!r} not in {sorted(allowed)}")
                else:
                    p[key] = o[key]
        if o["type"] == "banner":
            for key, allowed in (("design", BANNER_DESIGNS), ("mount", BANNER_MOUNTS), ("pole", BANNER_POLES)):
                if key in o:
                    if o[key] in allowed:
                        p[key] = o[key]
                    else:
                        rep.err(f"{ctx}: banner {key} {o[key]!r} not in {sorted(allowed)}")
        return p

    for k, o in enumerate(spec.get("objects", [])):
        ctx = f"object {o.get('id', k)}"
        if o.get("type") not in OBJECT_TYPES:
            rep.err(f"{ctx}: type {o.get('type')!r} not in {sorted(OBJECT_TYPES)}")
            continue
        base = {"id": uid(o, "o", k), "type": o["type"], **params(o, ctx)}
        text, style = _text(o, rep, ctx)
        if text is not None:
            base["text"] = text
            if style:
                base["textStyle"] = style
        if "along" in o:
            path = _pts(o["along"], 2, rep, ctx)
            sp = float(o.get("spacing", 10))
            if path is None or sp <= 0.3:
                rep.err(f"{ctx}: needs along path and spacing > 0.3")
                continue
            line = LineString(path)
            off = float(o.get("offset", 0))
            d, j = sp / 2, 0
            while d <= line.length:
                p = line.interpolate(d)
                p2 = line.interpolate(min(d + 0.1, line.length))
                p1 = line.interpolate(max(d - 0.1, 0))
                hd = math.degrees(math.atan2(p2.x - p1.x, p2.y - p1.y))
                nx, ny = math.cos(math.radians(hd)), -math.sin(math.radians(hd))
                out["objects"].append({**base, "id": f"{base['id']}.{j}", "x": _r(p.x + nx * off),
                                       "y": _r(p.y + ny * off), "heading": round(hd + float(o.get("heading", 0)), 1)})
                d += sp
                j += 1
        else:
            try:
                x, y = float(o["x"]), float(o["y"])
            except Exception:
                rep.err(f"{ctx}: needs x, y (or along)")
                continue
            if buildings is not None and buildings.contains(Point(x, y)) and o["type"] not in ("sign", "lamp", "info_board", "lettering", "plaque", "banner"):
                rep.warn(f"{ctx}: inside a building footprint at ({x:.1f}, {y:.1f})")
            item = {**base, "x": _r(x), "y": _r(y), "heading": float(o.get("heading", 0))}
            if o["type"] == "street_sign" and "text" not in item and roads:
                names = street_names(x, y, item["heading"], roads)
                if names:
                    item["text"], item["textAuto"] = names, True
                else:
                    rep.warn(f"{ctx}: street_sign without text and no two named roads within 35 m")
            if o["type"] == "traffic_signal" and "text" not in item and item.get("blade", True) and roads:
                name = arm_street_name(x, y, item["heading"], roads)
                if name:
                    item["text"], item["textAuto"] = name, True
            out["objects"].append(item)

    # ---------------------------------------------------------------- ground text (painted lettering)
    for k, g in enumerate(spec.get("ground_text", [])):
        ctx = f"ground_text {g.get('id', k)}"
        bad = set(g) - GROUND_TEXT_KEYS
        if bad:
            rep.err(f"{ctx}: unknown keys {sorted(bad)}")
        t = g.get("text")
        if not isinstance(t, str) or not t.strip():
            rep.err(f"{ctx}: text must be a non-empty string")
            continue
        at = _xy(g.get("at"), rep, ctx + " at")
        if at is None:
            continue
        if "height_m" not in g:
            rep.err(f"{ctx}: needs height_m (cap height, m)")
            continue
        item = {"id": uid(g, "gt", k), "text": t, "x": _r(at[0]), "y": _r(at[1]),
                "heading": _num(g, "heading", -360, 360, rep, ctx, 0.0),
                "height": _num(g, "height_m", 0.05, 12, rep, ctx, 1.0)}
        font = g.get("font", "sans-bold")
        if font not in GROUND_FONTS:
            rep.err(f"{ctx}: font {font!r} not in {sorted(GROUND_FONTS)}")
        item["font"] = font
        item["colour"] = _colour(g, rep, ctx) or "#ffffff"
        for key, out_key, lo, hi in (("opacity", "opacity", 0.1, 1), ("width_m", "width", 0.1, 200),
                                     ("tracking", "tracking", -0.2, 2), ("line_gap", "lineGap", 0.8, 4),
                                     ("outline_m", "outlineWidth", 0.005, 2)):
            v = _num(g, key, lo, hi, rep, ctx)
            if v is not None:
                item[out_key] = v
        if "align" in g:
            if g["align"] not in TEXT_ALIGN:
                rep.err(f"{ctx}: align {g['align']!r} not in {sorted(TEXT_ALIGN)}")
            else:
                item["align"] = g["align"]
        if "outline" in g:
            oc = _colour({"colour": g["outline"]}, rep, ctx + " outline")
            if oc:
                item["outline"] = oc
        elif "outline_m" in g:
            rep.warn(f"{ctx}: outline_m without outline colour")
        out["groundText"].append(item)

    # ---------------------------------------------------------------- streets (applied by build_ground.py)
    st = spec.get("streets") or {}
    for k, r in enumerate(st.get("roads", [])):
        ctx = f"streets.roads[{k}]"
        if _xy(r.get("near"), rep, ctx + " near") is None:
            continue
        _num(r, "width", 3, 40, rep, ctx)
        _num(r, "radius", 1, 500, rep, ctx)
        if "shift" in r and _xy(r["shift"], rep, ctx + " shift") is None:
            continue
        for key in ("bike_lanes", "parking"):
            if key in r and r[key] not in ("none", "both", "north", "south", "east", "west"):
                rep.err(f"{ctx}: {key} must be none|both|north|south|east|west")
        if "bikeway" in r:
            b = r["bikeway"]
            if not isinstance(b, dict) or b.get("side") not in ("north", "south", "east", "west"):
                rep.err(f"{ctx}: bikeway needs side north|south|east|west, width and buffer (m)")
            else:
                _num(b, "width", 1.2, 5, rep, ctx)
                _num(b, "buffer", 0.3, 5, rep, ctx)
        if "centre" in r and r["centre"] not in ("double", "dashed", "none"):
            rep.err(f"{ctx}: centre must be double|dashed|none")
    for k, s in enumerate(st.get("split", [])):
        _xy(s.get("at"), rep, f"streets.split[{k}] at")
    for k, c in enumerate(st.get("corners", [])):
        _xy(c.get("at"), rep, f"streets.corners[{k}] at")
        if not 3.0 < float(c.get("r", 0)) <= 20.0:
            rep.err(f"streets.corners[{k}]: r must be between 3 and 20 m")
    for k, b in enumerate(st.get("bays", [])):
        _pts(b.get("polygon", []), 4, rep, f"streets.bays[{k}]")
    for k, s in enumerate(st.get("suppress", [])):
        ctx = f"streets.suppress[{k}]"
        _pts(s.get("polygon", []), 3, rep, ctx)
        bad = [w for w in s.get("what", []) if w not in ("markings", "crosswalks", "curbs", "fixtures")]
        if bad:
            rep.err(f"{ctx}: what {bad} not in markings/crosswalks/curbs/fixtures")
    # area identity survives the merge (additive field; the renderer can group / stream by area)
    for items in out.values():
        for item in items:
            item["area"] = spec["area"]
    return out


def tree_lights(v, rep, ctx):
    """Validated string-light options for a tree, None to clear, or False when invalid."""
    if v is None:
        return None
    if v is True:
        v = {}
    if not isinstance(v, dict):
        rep.err(f"{ctx}: lights must be an object {{style, colour, density}} or null")
        return False
    out = {"style": v.get("style", "wrap")}
    if out["style"] not in LIGHT_STYLES:
        rep.err(f"{ctx}: lights.style {out['style']!r} not in {sorted(LIGHT_STYLES)}")
        return False
    c = _colour(v, rep, f"{ctx} lights")
    if c:
        out["colour"] = c
    d = _num(v, "density", 0.3, 3, rep, f"{ctx} lights")
    if d is not None:
        out["density"] = d
    unknown = set(v) - {"style", "colour", "density"}
    if unknown:
        rep.warn(f"{ctx}: lights ignores {sorted(unknown)}")
    return out


def apply_tree_edits(trees, spec, rep):
    t = spec.get("trees", {})
    by_id = {tr["id"]: tr for tr in trees}
    removed = set()
    for r in t.get("remove", []):
        if isinstance(r, str):
            if r not in by_id:
                rep.warn(f"tree remove: unknown id {r}")
            removed.add(r)
        else:
            c = Point(float(r["x"]), float(r["y"]))
            rad = float(r.get("radius", 2))
            removed |= {tr["id"] for tr in trees if Point(tr["x"], tr["y"]).distance(c) <= rad}
    for e in t.get("edit", []):
        tr = by_id.get(e.get("id"))
        if tr is None:
            rep.warn(f"tree edit: unknown id {e.get('id')}")
            continue
        if "form" in e and e["form"] not in TREE_FORMS:
            rep.err(f"tree edit {e.get('id')}: form {e['form']!r} not in {sorted(TREE_FORMS)}")
        for key in ("h", "r", "kind", "species", "form"):
            if key in e:
                tr[key] = e[key]
        if "lights" in e:
            lights = tree_lights(e["lights"], rep, f"tree edit {e.get('id')}")
            if lights:
                tr["lights"] = lights
            elif lights is None:
                tr.pop("lights", None)
        tr["edited"] = spec["area"]
    out = [tr for tr in trees if tr["id"] not in removed]
    for k, a in enumerate(t.get("add", [])):
        kind = a.get("kind", "deciduous")
        if kind not in TREE_KINDS:
            rep.err(f"tree add {k}: kind {kind!r} not in {sorted(TREE_KINDS)}")
            continue
        if "form" in a and a["form"] not in TREE_FORMS:
            rep.err(f"tree add {k}: form {a['form']!r} not in {sorted(TREE_FORMS)}")
            continue
        tr = {"id": f"{spec['area']}:t{k}", "x": float(a["x"]), "y": float(a["y"]), "h": float(a.get("h", 8)),
              "r": float(a.get("r", 3)), "kind": kind, "species": a.get("species"), "added": spec["area"]}
        if "form" in a:
            tr["form"] = a["form"]
        if a.get("lights") is not None:
            lights = tree_lights(a["lights"], rep, f"tree add {k}")
            if lights:
                tr["lights"] = lights
        out.append(tr)
    return out, len(removed)


KEYS = ("surfaces", "lines", "steps", "ramps", "markings", "crosswalks", "objects", "groundText")


KERB_PAVING = {"concrete", "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "asphalt", "granite", "stone", "cobble",
               "setts"}


SPILL_KEEP = {"asphalt", "cobble", "setts", "sports", "crosswalk", "water"}   # paving of the roadway itself
SPILL_SHARE = 0.85   # a surface lying in the roadway by more than this is meant to


def clip_to_kerb(surfaces, out_dir):
    """The walks, lawns and beds of the specs end at the kerb. Many were traced beside an older carriageway and ran on
    over today's kerb, so paving (and the end of a crosswalk) lay on the roadway beyond it: cut there. Streets paved by a
    spec, and surfaces lying in the roadway on purpose, stay. Frew Street is left as it is. Returns (surfaces cut, m2)."""
    try:
        roads = json.loads((out_dir / "streets.json").read_text())["roads"]
    except FileNotFoundError:
        return 0, 0.0
    poly = lambda r: LineString(r["path"]).buffer(r["width"] / 2, cap_style="flat", join_style="round")
    rounded = lambda g, r: g.buffer(r).buffer(-r)
    major = unary_union([poly(r) for r in roads])
    tight = [Point(c["at"]).buffer(c["r"] + 4) for p in sorted(LANDSCAPE_DIR.glob("*.json"))    # corners of a measured radius
             for c in json.loads(p.read_text(encoding="utf-8")).get("streets", {}).get("corners", [])]
    major = unary_union([rounded(major, 3.0).difference(unary_union(tight)), rounded(major, 1.0)])   # CORNER_R of build_ground
    frew = [poly(r).buffer(3.0) for r in roads if r["name"] == "Frew Street"]
    major = major.difference(unary_union(frew)) if frew else major
    shapely.prepare(major)
    n, area, out = 0, 0.0, []
    for s in surfaces:
        g = Polygon(s["rings"][0], s["rings"][1:]).buffer(0)
        over = g.intersection(major).area if s["type"] not in SPILL_KEEP and major.intersects(g) else 0.0
        if over < 0.05 or over > SPILL_SHARE * g.area:
            out.append(s)
            continue
        n, area = n + 1, area + over
        rest = g.difference(major)
        parts = [p for p in getattr(rest, "geoms", [rest]) if p.geom_type == "Polygon" and p.area > 0.2]
        for i, p in enumerate(sorted(parts, key=lambda p: -p.area)):
            rings = [[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in (p.exterior, *p.interiors)]
            out.append({**s, "id": s["id"] + (f":{i}" if i else ""), "rings": rings})
    surfaces[:] = out
    return n, area


def lift_kerb_pads(surfaces, out_dir):
    """The tactile warning pads build_ground.py puts behind every crosswalk kerb drop are painted in ground.json, under
    the spec surfaces. Where a spec paves over one (its own walk reaching the kerb, with no pad of its own there: a spec
    that draws its pads suppresses the generated ones), the pad is added on top as a surface of area "kerb_ramps", so the
    dropped kerb keeps its warning pad whichever layer owns the paving."""
    try:
        ground = json.loads((out_dir / "ground.json").read_text())["features"]
    except FileNotFoundError:
        return 0
    polys = []
    for s in surfaces:
        try:
            polys.append((Polygon(s["rings"][0], s["rings"][1:]).buffer(0), s["type"]))
        except Exception:
            pass
    tree = shapely.STRtree([p for p, _ in polys]) if polys else None
    n = 0
    for f in ground:
        if f["cls"] != "tactile" or tree is None:
            continue
        pad = Polygon(f["rings"][0], f["rings"][1:]).buffer(0)
        hits = [polys[k] for k in tree.query(pad)]
        if any(t == "tactile" and p.intersects(pad) for p, t in hits):
            continue
        covered = sum(p.intersection(pad).area for p, t in hits if t in KERB_PAVING)
        if covered < 0.3 * pad.area:
            continue
        surfaces.append({"id": f"kerb_ramps:pad{n}", "type": "tactile", "rings": f["rings"], "angle": f.get("angle", 0.0),
                         "area": "kerb_ramps"})
        n += 1
    return n


def main(only=None, out_dir=None, raw_dir=None):
    """Validate every spec (or just area `only`, writing nothing) and merge them into `out_dir`."""
    out_dir = Path(out_dir or OUT)
    # lidar trees of this AOI: <raw>/<AOI tag>/trees.json (config.TREES_RAW honours $CMUSIM_RAW)
    raw_trees = Path(raw_dir) / AOI_TAG / "trees.json" if raw_dir else TREES_RAW
    trees = json.loads(raw_trees.read_text())["trees"] if raw_trees.exists() else []
    if only is None:
        # hand kind fixes for trees outside every spec area (data/tree_overrides.json); specs below still win
        from build_trees import apply_overrides
        trees = apply_overrides(trees)
    buildings = load_buildings()
    roads = load_roads(out_dir)
    carriageways = load_carriageways(out_dir)
    merged = {k: [] for k in KEYS}
    merged["areas"] = []
    failed = False
    specs = sorted(LANDSCAPE_DIR.glob("*.json")) if LANDSCAPE_DIR.exists() else []
    if only is not None:
        specs = [p for p in specs if p.stem == only or json.loads(p.read_text(encoding="utf-8")).get("area") == only]
        if not specs and only != "campus_paths":
            print(f"no spec for area {only!r} in {LANDSCAPE_DIR}")
            return False
    for path in specs:
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec.setdefault("area", path.stem)
        spec = bus_lanes.expand(spec)
        rep = Report(spec["area"])
        part = validate(spec, buildings, rep, roads)
        warn_on_road(part, spec, carriageways, rep)
        trees, nrem = apply_tree_edits(trees, spec, rep)
        for k in KEYS:
            merged[k] += part[k]
        merged["areas"].append({"area": spec["area"], "title": spec.get("title", ""), "boundary": spec.get("boundary", [])})
        print(f"[{spec['area']}] " + ", ".join(f"{len(part[k])} {k}" for k in KEYS) +
              f", trees -{nrem} +{len(spec.get('trees', {}).get('add', []))}")
        for w in rep.warnings:
            print(f"  warn: {w}")
        for e in rep.errors:
            print(f"  ERROR: {e}")
        failed |= bool(rep.errors)
    if only is None:
        try:
            generated = json.loads((out_dir / "streets.json").read_text())["crosswalks"]
        except FileNotFoundError:
            generated = []
        merged["markings"], n = bus_lanes.off_crosswalks(merged["markings"], generated + merged["crosswalks"])
        print(f"[crosswalks] {n} hand-placed lines cut where they ran through a crosswalk")
        n, spill = clip_to_kerb(merged["surfaces"], out_dir)
        print(f"[kerbs] {n} spec surfaces cut at the kerb ({spill:.0f} m2 lay in the roadway)")
        n = lift_kerb_pads(merged["surfaces"], out_dir)
        print(f"[kerb_ramps] {n} tactile pads lifted over spec paving")
    if only in (None, "campus_paths"):
        # the stairs and ramps of the campus walks outside the hand-landscaped areas: data/campus_paths.json's own,
        # and a flight for every OSM steps way there (pipeline/campus_paths.py flights())
        import campus_paths
        from osm import OsmData
        table = campus_paths.load_table()
        all_specs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(LANDSCAPE_DIR.glob("*.json"))]
        auto = campus_paths.flights(OsmData(), table, all_specs, buildings)
        rep = Report("campus_paths")
        part = validate({"area": "campus_paths", "steps": table["steps"] + auto, "ramps": table["ramps"]}, buildings, rep, roads)
        merged["steps"] += part["steps"]
        merged["ramps"] += part["ramps"]
        print(f"[campus_paths] {len(part['steps'])} steps ({len(auto)} from OSM steps ways), {len(part['ramps'])} ramps")
        for w in rep.warnings:
            print(f"  warn: {w}")
        for e in rep.errors:
            print(f"  ERROR: {e}")
        failed |= bool(rep.errors)
    if only is not None:
        print(f"check {only}: {'FAILED' if failed else 'ok'} (nothing written)")
        return not failed
    # trunks from the crown top to the ground they stand on, now the final paving is known (pipeline/tree_trunks.py)
    import tree_trunks
    trees, pits, tc, left = tree_trunks.place(trees, merged, out_dir, buildings)
    merged["surfaces"] += pits
    if tc:
        print(f"[tree_trunks] {tc['out_of_place']} trunks on paving, road, steps or at a door: {tc['soil']} moved to unpaved "
              f"ground (+{tc['soil_far']} up to {tree_trunks.FAR_REACH:g} m), {tc['grate']} to a tree grate, {tc['pit']} to a "
              f"kerb tree pit, {tc['left'] + tc['left_added'] + tc['left_edited']} left ({tc['left_added']} spec-added, "
              f"{tc['left_edited']} spec-edited at the paving's edge)")
        for it in left:
            print(f"  left: {it['id']} at ({it['x']}, {it['y']}) on {it['on']}" +
                  (f" ({it.get('added') or it.get('edited')})" if it.get("added") or it.get("edited") else ""))
        for t in tc["road_moved"]:
            print(f"  out of the road: {t['id']} {t['top']} -> ({t['x']}, {t['y']}) {t['trunk']}, "
                  f"{math.hypot(t['x'] - t['top'][0], t['y'] - t['top'][1]):.1f} m, r {t['r']}")
        for t in tc["road_removed"]:
            print(f"  removed, in the road with no spot in reach: {t['id']} at ({t['x']}, {t['y']})")
        for t in tc["in_road"]:
            print(f"  ERROR: tree {t['id']} stands in the road at ({t['x']}, {t['y']})")
        failed |= bool(tc["in_road"])
    # bare ground left between the pavings and at the kerbs, paved like the walk beside it (pipeline/walk_scraps.py)
    import walk_scraps
    fills, found = walk_scraps.pave(merged, trees, out_dir)
    merged["surfaces"] = fills + merged["surfaces"]
    print(f"[walk_scraps] {walk_scraps.summary(found)} paved")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "landscape.json").write_text(json.dumps(merged, separators=(",", ":")))
    (out_dir / "trees.json").write_text(json.dumps({"source": "lidar CHM + landscape specs", "trees": trees}, separators=(",", ":")))
    lit = sum(1 for tr in trees if tr.get("lights"))
    print(f"landscape: {len(specs)} spec(s); {len(trees)} trees after edits ({lit} with string lights) -> {out_dir}")
    return not failed


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Validate + merge data/landscape/*.json")
    ap.add_argument("--check", metavar="AREA", help="validate one area's spec only; write nothing")
    ap.add_argument("--out", metavar="DIR", help=f"output directory (default {OUT})")
    ap.add_argument("--raw", metavar="DIR", help="raw data directory holding <AOI tag>/trees.json (default data/raw or $CMUSIM_RAW)")
    a = ap.parse_args()
    sys.exit(0 if main(only=a.check, out_dir=a.out, raw_dir=a.raw) else 1)
