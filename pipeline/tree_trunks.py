"""Trunk placement for the lidar trees: from the crown's highest point to where the trunk stands.

build_trees.py puts each lidar tree at the top of the canopy-height model, the crown's highest point. A street tree
leans out over the road, and a one-sided crown's top is a metre or more off its trunk, so many crown tops land on a
sidewalk, a campus walk, a stair or the carriageway, and the trunk (drawn there, and a collider) blocks the walk.
build_landscape.py calls place() after the spec edits, when the final ground is known: ground.json (OSM ground cover
and the generated sidewalks, build_ground.py), every spec's surfaces drawn over it in order, and the spec and
campus_paths steps and ramps on top (the composition audit_streets.Ground makes).

A tree is out of place when its trunk stands on walkway paving (WALK), the road (ROAD: the painted carriageway, the
kerbed carriageway of streets.json, crosswalks, parking), a stair or ramp, or within DOOR_CLEAR of an OSM entrance.
In order:
  grate    a spec tree_grate object within GRATE_REACH m: the trunk goes to the grate's centre (one tree per grate)
  soil     the nearest point of unpaved ground within REACH m, MARGIN m inside its edge (NARROW_MARGIN in a strip
           too narrow for that): soft spec surfaces, OSM grass / forest / scrub / dirt, or bare terrain with no ground
           feature (not within BARE_CLEAR of a building: on a shopping street that is unmapped paving out to the
           facade), clear of buildings, steps and ramps, spec lines (walls, hedges, fences, kerbs), the kerbed
           carriageway and its kerbs, crosswalks, site objects and doors. A move keeps the crown CROWN_KEEP of its
           radius off each building footprint and the whole crown plus HERO_GAP off a hero's (or as far as the lidar top
           was, if that was nearer); pipeline/tree_hero_clash.py then checks the crowns against the hero models.
  pit      a street tree on or over a sidewalk with no unpaved ground in reach: a tree pit PIT_IN m behind the nearest
           kerb (within PIT_REACH) on the sidewalk side, slid along the kerb clear of crosswalks, kerb drops, tactile
           pads, objects, doors and other pits, leaving PIT_WALK m of sidewalk behind it (NARROW_PIT on a narrow
           sidewalk); drawn as a PIT_SIZE m soil square, a "mulch" surface of area "tree_pits" (Craig St's pits are
           bare soil and low planting at the kerb, Street View Sep 2026)
  far      unpaved ground up to FAR_REACH m (then bare ground right by a building too); for a street tree still in
           the walk or the road, a pit or that ground without the crown clearance: a trunk in the road is worse
           than a crown brushing a wall
  left     nothing in reach: left where it is and listed (a plaza tree, or a lidar artefact to check against imagery;
           artefacts are removed in data/tree_overrides.json or the owning spec's trees.remove. Most out-of-place
           returns with a narrow, sparse crown, r <= 1.6 m and under 4 pts/m², turned out to be poles: utility, light
           and signal poles at the kerb, and flagpoles)
Last, clear_roads() goes over every trunk again, moved, added and edited ones too: none may stand where cars drive
(Site.drivable(): the carriageways of streets.json, crosswalks, ground painted as road, a service drive's lane). It
takes the cheapest spot within ROAD_REACH on its own side of the street: unpaved ground or a kerb pit, clear of the other
trunks and of heroes. Where a facade stands too close for that (a sidewalk under 2 m) the tree gets a tight pit and a
crown that stops at the wall; with no spot at all it is dropped. build_landscape.py fails when a trunk is still there
(in_road()).
Trees a spec added (trees.add) stay where their author put them (a spec-added tree on paving only snaps to a grate in
reach); a tree a spec edited is left if its top is within EDITED_DEPTH of the paving's edge. Ids never change. A moved
tree keeps its lidar crown top in "top": [x, y] and how it moved in "trunk": "grate" | "soil" | "pit", so every move
can be audited (and reverted) from public/data/trees.json; build_landscape.py prints the counts and the trees left.
"""
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from config import aoi_rect
from rasters import PAD

WALK = {"path", "sidewalk", "tactile", "pavers_light", "pavers_dark", "pavers_red", "cobble", "paved_area", "brick_pavers",
        "wood_deck", "concrete", "stone", "granite", "aggregate"}
ROAD = {"road", "asphalt", "parking", "crosswalk", "setts"}
STEPS = {"_steps"}
SOFT = {"grass", "forest", "scrub", "dirt", "lawn", "planting", "mulch", "groundcover", "meadow", "flower_bed", "rain_garden"}
# everything else (gravel, sand, turf, pitch, sports, track, rubber, water) is neither: a tree on it stays, and no tree
# is moved onto it

REACH = 3.0           # m: the farthest a trunk moves to unpaved ground before a kerb pit is tried
FAR_REACH = 5.0       # m: ... and after it (a tree behind a sidewalk too narrow for a pit)
EDITED_DEPTH = 0.3    # m: a tree a spec edited moves only this far or more inside the paving
MARGIN = 0.5          # m: trunk centre inside the unpaved ground's edge ...
NARROW_MARGIN = 0.3   # ... or this, in a strip (a narrow tree lawn) too narrow for MARGIN
GRATE_REACH = 3.0     # m: a tree_grate this near takes the tree
PIT_REACH = 6.0       # m: a kerb this near (sidewalk width) makes an out-of-reach tree a street tree
PIT_IN = 0.85         # m: pit centre behind the kerb face
PIT_SIZE = 1.2        # m: the soil square
PIT_WALK = 1.0        # m: sidewalk left clear behind the pit
# a sidewalk too narrow for that gets a small pit hard by the kerb (Oakland's 1.5-2 m residential sidewalks)
NARROW_PIT = (0.6, 0.9, 0.6)   # (centre behind the kerb, square, walk left clear) m
PIT_SLIDE = 4.0       # m: how far along the kerb a pit may slide to find a clear spot
PIT_SPACING = 4.0     # m: between pit centres
DOOR_CLEAR = 1.5      # m: a trunk this near an OSM entrance blocks the door
BUILDING_CLEAR = 1.0  # m: trunk centre from a building footprint
CROWN_KEEP = 0.6      # a moved trunk stays this fraction of its crown's drawn radius (src/landscape/trees.ts) ...
CROWN_CLEAR = 0.3     # ... plus this many m from every building footprint (a hero: the whole radius plus this)
HERO_GAP = 1.0        # m: a moved crown this clear of a hero's footprint (its model reaches past it), or no nearer
                      # than the lidar crown top was
BARE_CLEAR = 3.0      # m: bare terrain this near a building is no trunk spot (a storefront's unmapped forecourt: the
                      # generated sidewalk band is often narrower than the real paving out to the facade)
STEP_CLEAR = 0.5      # m: from a stair or ramp
LINE_CLEAR = 0.35     # m: beyond half a wall / hedge / fence / kerb line's width
KERB_CLEAR = 0.4      # m: from the kerbed carriageway and the streets.json kerbs
OBJECT_CLEAR = 0.7    # m: from a site object (bench, lamp, sign ...)
CW_CLEAR = 2.0        # m: a pit this far from a crosswalk (its landing and kerb drop)
ROAD_REACH = 14.0     # m: how far a trunk may move to get out of the road
ROAD_PIT_REACH = 9.0  # m: ... and how far from it the kerb of its pit may be
ROAD_EDGE = 0.3       # m: a trunk this near a carriageway is moved too, if there is a spot within ROAD_EDGE_MOVE
ROAD_EDGE_MOVE = 2.0  # m
MID_ROAD = 1.2        # m: a crown top this near a street's centreline may belong to either side
WALL_CLEAR = 0.9      # m: a trunk in a tight pit from a building footprint, and the least drawn crown it leaves room for
HERO_WALL_CLEAR = 1.5 # m: ... and from a hero's footprint, which its model reaches past
# kerb pits of clear_roads(), the tight one where nothing roomier fits: (centre behind the kerb, square, walk left clear) m
ROOMY_PIT = (PIT_IN, PIT_SIZE, PIT_WALK)
TIGHT_PIT = (0.55, 0.8, 0.3)
DRIVE_HALF = 1.5      # m: paving this near the centreline of an OSM service road or aisle is its driving lane
TRUNK_GAP = 2.0       # m: a trunk moved out of the road stays this far from the others
FLAT_OBJECTS = {"manhole", "drain", "lettering", "banner", "tree_grate", "wheel_stop"}


def entrances():
    """OSM entrance nodes (doors) as local points."""
    try:
        from osm import OsmData
        osm = OsmData()
    except Exception:
        return []
    out = []
    for nid, n in osm.nodes.items():
        if "entrance" in n.get("tags", {}):
            x, y = osm.xy(nid)
            out.append(Point(x, y))
    return out


def service_drives():
    """OSM service roads, driveways and parking aisles as local lines."""
    try:
        from osm import OsmData
        osm = OsmData()
    except Exception:
        return []
    lines = [osm.way_line(w) for w in osm.ways.values() if w.get("tags", {}).get("highway") == "service"
             and w["tags"].get("tunnel") in (None, "no")]
    return [ln for ln in lines if ln is not None]


class Site:
    """The final ground and what a trunk must keep clear of."""

    def __init__(self, ground_fc, landscape, streets, buildings, buildings_json=None):
        from audit_streets import Ground, major_carriage
        self.ground = Ground(ground_fc, landscape)
        self.kerbed = major_carriage(streets) if streets.get("roads") else Polygon()
        shapely.prepare(self.kerbed)
        # every street carriageway by plain distance to its path (bridges too), which is how in_road() measures it
        self.street_lines = [LineString(r["path"]) for r in streets.get("roads", [])]
        self.streets = [ln.buffer(r["width"] / 2) for ln, r in zip(self.street_lines, streets.get("roads", []))]
        self.street_tree = shapely.STRtree(self.streets)
        self.drives = [ln.buffer(DRIVE_HALF) for ln in service_drives()]
        self.drive_tree = shapely.STRtree(self.drives)
        cws = [LineString([c["a"], c["b"]]).buffer(c.get("width", 3.0) / 2, cap_style="flat")
               for c in streets.get("crosswalks", []) + landscape.get("crosswalks", [])]
        self.crosswalks = unary_union(cws) if cws else Polygon()
        shapely.prepare(self.crosswalks)
        self.kerbs = [(LineString(c["path"]), c.get("drops", [])) for c in streets.get("curbs", []) if len(c["path"]) >= 2]
        self.kerb_tree = shapely.STRtree([k for k, _ in self.kerbs]) if self.kerbs else None
        self.buildings = buildings if buildings is not None else Polygon()
        self.blocks = [g for g in getattr(self.buildings, "geoms", [self.buildings]) if not g.is_empty]
        self.block_tree = shapely.STRtree(self.blocks)
        # the hand-built heroes: their models overhang the footprint (canopies, cornices, loggias), and
        # pipeline/tree_hero_clash.py checks every crown against them
        self.heroes = [Polygon(part["outer"]).buffer(0) for b in buildings_json.get("buildings", [])
                       if b.get("hero") or b.get("model") for part in b.get("parts", [])] if buildings_json else []
        self.heroes = [h for h in self.heroes if not h.is_empty]
        self.hero_tree = shapely.STRtree(self.heroes)
        steps = []
        for st in landscape.get("steps", []) + landscape.get("ramps", []):
            try:
                steps.append(Polygon(st["bottom"] + st["top"][::-1]).buffer(0))
            except Exception:
                pass
        self.steps = unary_union(steps) if steps else Polygon()
        shapely.prepare(self.steps)
        self.doors = entrances()
        lines = [LineString(l["path"]).buffer(l.get("width", 0.2) / 2 + LINE_CLEAR)
                 for l in landscape.get("lines", []) if len(l.get("path", [])) >= 2 and l["type"] != "lawn_edge"]
        self.objects = [Point(o["x"], o["y"]) for o in landscape.get("objects", [])
                        if "x" in o and o["type"] not in FLAT_OBJECTS]
        obstacles = [self.buildings.buffer(BUILDING_CLEAR), self.steps.buffer(STEP_CLEAR), self.kerbed.buffer(KERB_CLEAR),
                     self.crosswalks.buffer(KERB_CLEAR)]
        obstacles += lines
        obstacles += [k.buffer(KERB_CLEAR) for k, _ in self.kerbs]
        obstacles += [p.buffer(OBJECT_CLEAR, 8) for p in self.objects]
        obstacles += [p.buffer(DOOR_CLEAR + 0.5, 8) for p in self.doors]
        self.obstacles = unary_union([g for g in obstacles if not g.is_empty])
        # unpaved ground: soft classes on top, plus bare terrain (no ground feature at all)
        soft = self.ground.layer(lambda c: c in SOFT)
        everything = unary_union([g for g in self.ground.geoms if not g.is_empty])
        bare = box(*aoi_rect(PAD)).difference(everything).difference(self.buildings.buffer(BARE_CLEAR))
        self.soft = shapely.make_valid(unary_union([soft, bare]))
        # the last resort: bare ground right up to a building too (a front yard, a strip beside a wall)
        loose = shapely.make_valid(unary_union([soft, box(*aoi_rect(PAD)).difference(everything)]))
        self.valid = {}
        for key, ground, m in ((MARGIN, self.soft, MARGIN), (NARROW_MARGIN, self.soft, NARROW_MARGIN), ("loose", loose, NARROW_MARGIN)):
            v = ground.buffer(-m).difference(self.obstacles)
            parts = [g for g in getattr(v, "geoms", [v]) if g.geom_type == "Polygon" and not g.is_empty]
            self.valid[key] = (parts, shapely.STRtree(parts))

    def top(self, pts):
        return [c for c, _ in self.ground.top(pts)]

    def blocked(self, x, y, cls=None):
        """Why a trunk at (x, y) is out of place ("walk" | "road" | "steps" | "door"), or None."""
        p = Point(x, y)
        cls = cls or self.top([(x, y)])[0]
        if cls in STEPS or self.steps.contains(p):
            return "steps"
        if cls in ROAD or self.kerbed.contains(p) or self.crosswalks.contains(p):
            return "road"
        if cls in WALK:
            return "walk"
        if any(d.distance(p) < DOOR_CLEAR for d in self.doors):
            return "door"
        return None

    def drivable(self, x, y, cls=None, edge=0.0):
        """Whether cars drive over (x, y), or within `edge` m of it on a street."""
        p = Point(x, y)
        if len(self.street_tree.query(p, predicate="dwithin", distance=max(edge, 1e-9))):
            return True
        if self.kerbed.contains(p) or self.crosswalks.contains(p):
            return True
        cls = cls or self.top([(x, y)])[0]
        return cls in ("road", "crosswalk") or (cls in ROAD and len(self.drive_tree.query(p, predicate="within")) > 0)

    def far_side(self, x, y):
        """The other side of the street that (x, y) is on, as a polygon (or None)."""
        p = Point(x, y)
        near = self.street_tree.query(p, predicate="dwithin", distance=ROAD_EDGE)
        if not len(near):
            return None
        line = min((self.street_lines[k] for k in near), key=lambda ln: ln.distance(p))
        if line.distance(p) < MID_ROAD:
            return None
        a, b = np.array(line.coords[0]), np.array(line.coords[1])
        c, d = np.array(line.coords[-2]), np.array(line.coords[-1])
        ends = [a + (a - b) / np.hypot(*(a - b)) * ROAD_REACH, d + (d - c) / np.hypot(*(d - c)) * ROAD_REACH]
        line = LineString([ends[0], *line.coords, ends[1]])
        for side in (1, -1):
            half = line.buffer(side * 2 * ROAD_REACH, single_sided=True)
            if not half.contains(p):
                return half
        return None

    def crown_keep(self, x, y, crown, last=False, reach=FAR_REACH):
        """Where a moved trunk may not go, as a polygon (or None). Near a plain building: within CROWN_KEEP of the
        crown's drawn radius plus CROWN_CLEAR of it, or the lidar crown top's own distance if that was nearer (a street
        tree's crown may brush a storefront, as on Craig St). Near a hero: the whole drawn crown plus CROWN_CLEAR and
        HERO_GAP clear of its footprint (a hero's model reaches past it), or no nearer than the lidar crown top was.
        `last` (the last resort for a tree in the road): the hero rule only. The hero models themselves are checked
        by pipeline/tree_hero_clash.py."""
        p = Point(x, y)
        zones = []
        if not last:
            want = CROWN_KEEP * crown + CROWN_CLEAR
            for k in self.block_tree.query(p.buffer(reach + want + 1.0)):
                d = min(want, self.blocks[k].distance(p))
                if d > BUILDING_CLEAR:
                    zones.append(self.blocks[k].buffer(d, 8))
        want = crown + CROWN_CLEAR + HERO_GAP
        for k in self.hero_tree.query(p.buffer(reach + want + 1.0)):
            d = min(want, self.heroes[k].distance(p))
            if d > BUILDING_CLEAR:
                zones.append(self.heroes[k].buffer(d, 8))
        return unary_union(zones) if zones else None

    def nearest_soil(self, x, y, reach=REACH, tiers=(MARGIN, NARROW_MARGIN), keep=None):
        """Nearest trunk position on unpaved ground within reach and outside `keep` (crown_keep()): (x, y, distance)
        or None. A narrow strip (NARROW_MARGIN) is taken over a roomier spot only when it is nearer by more than a metre."""
        p = Point(x, y)
        found = []
        near = keep
        for m in tiers:
            parts, tree = self.valid[m]
            best = None
            idx = tree.query(p.buffer(reach))
            for k in idx:
                part = parts[k]
                if near is not None and not near.is_empty and part.intersects(near):
                    part = part.difference(near)
                    if part.is_empty:
                        continue
                d = part.distance(p)
                if d <= reach and (best is None or d < best[2] - 1e-6):
                    q = nearest_points(part, p)[0]
                    # a hair inside, so the point is in the polygon, not on its edge
                    dx, dy = q.x - x, q.y - y
                    n = math.hypot(dx, dy) or 1.0
                    best = (q.x + dx / n * 0.02, q.y + dy / n * 0.02, d)
            found.append(best)
        found = [f for f in found if f is not None]
        if not found:
            return None
        pick = found[0]
        for f in found[1:]:
            if f[2] < pick[2] - 1.0:
                pick = f
        return pick

    def depth(self, x, y):
        """How far inside the paving a point is (distance to the nearest unpaved ground)."""
        return self.soft.distance(Point(x, y))

    def kerb_pit(self, x, y, pits, pit_in=PIT_IN, size=PIT_SIZE, walk=PIT_WALK, keep=None, reach=PIT_REACH, slide=PIT_SLIDE,
                 wall=None):
        """A tree pit for a street tree at (x, y): (x, y, kerb heading deg, distance) PIT_IN m behind the nearest kerb on
        its sidewalk side, or None (no kerb in reach, no sidewalk behind it, or nowhere clear along it)."""
        if self.kerb_tree is None:
            return None
        p = Point(x, y)
        cands = sorted(((self.kerbs[k][0].distance(p), k) for k in self.kerb_tree.query(p.buffer(reach))))
        for d, k in cands[:3]:
            if d > reach:
                break
            line, drops = self.kerbs[k]
            s0 = line.project(p)
            for off in sorted(np.arange(-slide, slide + 0.01, 0.5), key=abs):
                s = s0 + off
                if not 0.5 <= s <= line.length - 0.5:
                    continue
                if any(a - 1.0 <= s <= b + 1.0 for a, b, *_ in drops):
                    continue   # a crosswalk or driveway kerb drop
                a, b = line.interpolate(max(s - 0.5, 0)), line.interpolate(min(s + 0.5, line.length))
                ux, uy = b.x - a.x, b.y - a.y
                n = math.hypot(ux, uy) or 1.0
                ux, uy = ux / n, uy / n
                q = line.interpolate(s)
                for side in (1, -1):
                    nx, ny = -uy * side, ux * side
                    c = (q.x + nx * pit_in, q.y + ny * pit_in)
                    if self.kerbed.contains(Point(c)):
                        continue   # the road side
                    h = size / 2
                    square = [(c[0] + ux * i * h + nx * j * h, c[1] + uy * i * h + ny * j * h) for i in (-1, 0, 1) for j in (-1, 0, 1)]
                    # the pit square on sidewalk paving, and a walking width behind it
                    clear = [(q.x + nx * (pit_in + h + w), q.y + ny * (pit_in + h + w)) for w in (0.3, walk)]
                    cls = self.top(square + clear)
                    if any(cl not in WALK or cl == "tactile" for cl in cls):
                        continue
                    pc = Point(c)
                    if (self.crosswalks.distance(pc) < CW_CLEAR or self.buildings.distance(pc) < (BUILDING_CLEAR + h if wall is None else wall)
                            or (keep is not None and keep.contains(pc))
                            or self.steps.distance(pc) < STEP_CLEAR + h
                            or any(o.distance(pc) < OBJECT_CLEAR + h for o in self.objects)
                            or any(dr.distance(pc) < DOOR_CLEAR + h for dr in self.doors)
                            or any(math.hypot(px - c[0], py - c[1]) < PIT_SPACING for px, py, *_ in pits)):
                        continue
                    heading = math.degrees(math.atan2(ux, uy)) % 360
                    return (c[0], c[1], heading, size)
        return None


def drawn_crown(t):
    conifer = t.get("kind") == "conifer" or t.get("form") == "conifer"
    return max(t["r"], 1.2) * (1.0 if conifer or t.get("kind") == "ornamental" else 1.12)


def in_road(trees, site):
    """The trees whose trunk stands where cars drive."""
    tops = site.top([(t["x"], t["y"]) for t in trees])
    return [t for t, c in zip(trees, tops) if site.drivable(t["x"], t["y"], c)]


def clear_roads(trees, site, pits):
    """Move every trunk out of the road (module docstring). Appends to pits; returns (kept trees, moved, removed)."""
    tops = site.top([(t["x"], t["y"]) for t in trees])
    moved, removed = [], []
    for t, c in zip(trees, tops):
        inside = site.drivable(t["x"], t["y"], c)
        if not inside and (t.get("trunk") in ("grate", "pit") or not site.drivable(t["x"], t["y"], c, ROAD_EDGE)):
            continue
        x, y = t.get("top", [t["x"], t["y"]])
        p, area = Point(x, y), Point(x, y).buffer(ROAD_REACH + 1)
        crown = drawn_crown(t)
        avoid = [site.streets[k].buffer(KERB_CLEAR) for k in site.street_tree.query(area)]
        avoid += [site.drives[k] for k in site.drive_tree.query(area)]
        avoid += [Point(o["x"], o["y"]).buffer(TRUNK_GAP) for o in trees
                  if o is not t and math.hypot(o["x"] - x, o["y"] - y) < ROAD_REACH + TRUNK_GAP]
        far = site.far_side(t["x"], t["y"])
        if far is not None:
            avoid.append(far)
        best = None   # (cost, x, y, pit or None, r)

        def offer(cost, qx, qy, pit, r):
            nonlocal best
            if ((best is None or cost < best[0]) and not site.drivable(qx, qy)
                    and LineString([(x, y), (qx, qy)]).intersection(site.buildings).length < 0.3):
                best = (cost, qx, qy, pit, r)

        # cost in metres of moving further: a spot that keeps the crown off plain buildings is worth 3 m
        for extra, last in ((0.0, False), (3.0, True)):
            crowns = site.crown_keep(x, y, crown, last, ROAD_REACH)
            keep = unary_union(avoid + ([crowns] if crowns is not None else []))
            s = site.nearest_soil(x, y, ROAD_REACH, (MARGIN, NARROW_MARGIN, "loose"), keep)
            if s is not None:
                offer(s[2] + extra, s[0], s[1], None, t["r"])
            for k, shape in enumerate((ROOMY_PIT, NARROW_PIT)):
                pit = site.kerb_pit(x, y, pits, *shape, keep=keep, reach=ROAD_PIT_REACH, slide=2 * PIT_SLIDE)
                if pit is not None:
                    offer(math.hypot(pit[0] - x, pit[1] - y) + extra + 0.5 * k, pit[0], pit[1], pit, t["r"])
        if inside and best is None:
            near = [site.heroes[k].buffer(HERO_WALL_CLEAR) for k in site.hero_tree.query(area)]
            pit = site.kerb_pit(x, y, pits, *TIGHT_PIT, keep=unary_union(avoid + near), reach=ROAD_PIT_REACH,
                                slide=2 * PIT_SLIDE, wall=WALL_CLEAR)
            if pit is not None:
                room = site.buildings.distance(Point(pit[0], pit[1])) / (crown / max(t["r"], 1.2))
                offer(0.0, pit[0], pit[1], pit, round(min(t["r"], max(room, 1.2)), 1))
        if not inside and (best is None or math.hypot(best[1] - x, best[2] - y) > ROAD_EDGE_MOVE):
            continue   # beside the road, and nowhere better near
        if best is None:
            removed.append(t)
            continue
        t["top"] = [x, y]
        t["x"], t["y"], t["trunk"] = round(best[1], 2), round(best[2], 2), "pit" if best[3] else "soil"
        t["r"] = best[4]
        if best[3]:
            pits.append(best[3])
        moved.append(t)
    gone = {t["id"] for t in removed}
    return [t for t in trees if t["id"] not in gone], moved, removed


def place(trees, landscape, out_dir, buildings):
    """Move out-of-place trunks (see the module docstring). Returns (trees, pit surfaces, summary counts, left list)."""
    out_dir = Path(out_dir)
    try:
        ground_fc = json.loads((out_dir / "ground.json").read_text())
        streets = json.loads((out_dir / "streets.json").read_text())
    except FileNotFoundError:
        return trees, [], {}, []
    try:
        buildings_json = json.loads((out_dir / "buildings.json").read_text())
    except FileNotFoundError:
        buildings_json = None
    site = Site(ground_fc, landscape, streets, buildings, buildings_json)
    grates = [(o["x"], o["y"], o.get("area", "")) for o in landscape.get("objects", []) if o["type"] == "tree_grate"]
    tops = site.top([(t["x"], t["y"]) for t in trees])
    flagged = []
    for t, c in zip(trees, tops):
        why = site.blocked(t["x"], t["y"], c)
        if why:
            flagged.append((t, why, c))
    counts = {"out_of_place": len(flagged), "grate": 0, "soil": 0, "pit": 0, "soil_far": 0, "left": 0, "left_added": 0, "left_edited": 0}
    left = []
    # grates first: each takes the nearest out-of-place tree in reach
    taken = set()
    for gx, gy, _ in grates:
        best = None
        for t, why, _ in flagged:
            d = math.hypot(t["x"] - gx, t["y"] - gy)
            if d <= GRATE_REACH and t["id"] not in taken and (best is None or d < best[0]):
                best = (d, t)
        if best:
            t = best[1]
            taken.add(t["id"])
            t["top"] = [t["x"], t["y"]]
            t["x"], t["y"], t["trunk"] = round(gx, 2), round(gy, 2), "grate"
            counts["grate"] += 1
    pits = []
    pit_surfaces = []
    for t, why, cls in flagged:
        if t["id"] in taken:
            continue
        if t.get("added"):
            counts["left_added"] += 1
            left.append({"id": t["id"], "x": t["x"], "y": t["y"], "why": why, "on": cls, "added": t["added"]})
            continue
        x, y = t["x"], t["y"]
        if t.get("edited") and why in ("walk", "road") and site.depth(x, y) < EDITED_DEPTH:
            counts["left_edited"] += 1
            left.append({"id": t["id"], "x": x, "y": y, "why": why, "on": cls, "edited": t["edited"], "depth": round(site.depth(x, y), 2)})
            continue
        crown = drawn_crown(t)
        keep = site.crown_keep(x, y, crown)
        s = site.nearest_soil(x, y, keep=keep)
        if s is not None:
            t["top"] = [x, y]
            t["x"], t["y"], t["trunk"] = round(s[0], 2), round(s[1], 2), "soil"
            counts["soil"] += 1
            continue
        pit = None
        if why in ("walk", "road"):
            pit = site.kerb_pit(x, y, pits, keep=keep) or site.kerb_pit(x, y, pits, *NARROW_PIT, keep=keep)
        if pit is not None:
            pits.append(pit)
            t["top"] = [x, y]
            t["x"], t["y"], t["trunk"] = round(pit[0], 2), round(pit[1], 2), "pit"
            counts["pit"] += 1
            continue
        s = (site.nearest_soil(x, y, reach=FAR_REACH, keep=keep)
             or site.nearest_soil(x, y, reach=FAR_REACH, tiers=("loose",), keep=keep))
        if s is not None:
            t["top"] = [x, y]
            t["x"], t["y"], t["trunk"] = round(s[0], 2), round(s[1], 2), "soil"
            counts["soil_far"] += 1
            continue
        if why in ("walk", "road"):
            # last resort for a street tree: a trunk in the walk or the road is worse than a crown brushing a wall
            last = site.crown_keep(x, y, crown, last=True)
            pit = site.kerb_pit(x, y, pits, keep=last) or site.kerb_pit(x, y, pits, *NARROW_PIT, keep=last)
            if pit is not None:
                pits.append(pit)
                t["top"] = [x, y]
                t["x"], t["y"], t["trunk"] = round(pit[0], 2), round(pit[1], 2), "pit"
                counts["pit"] += 1
                continue
            s = site.nearest_soil(x, y, reach=FAR_REACH, tiers=(MARGIN, NARROW_MARGIN, "loose"), keep=last)
            if s is not None:
                t["top"] = [x, y]
                t["x"], t["y"], t["trunk"] = round(s[0], 2), round(s[1], 2), "soil"
                counts["soil_far"] += 1
                continue
        counts["left"] += 1
        left.append({"id": t["id"], "x": x, "y": y, "why": why, "on": cls, "h": t["h"], "r": t["r"],
                     "soil": None if (s2 := site.nearest_soil(x, y, reach=10)) is None else round(s2[2], 1),
                     "depth": round(site.depth(x, y), 1), **({"edited": t["edited"]} if t.get("edited") else {})})
    trees, moved, removed = clear_roads(trees, site, pits)
    done = {t["id"] for t in moved + removed}
    left = [it for it in left if it["id"] not in done]
    counts["left"] = sum(1 for it in left if "soil" in it)
    counts["left_added"] = sum(1 for it in left if it.get("added"))
    counts["left_edited"] = sum(1 for it in left if "edited" in it and "soil" not in it)
    counts["road_moved"], counts["road_removed"] = moved, removed
    counts["in_road"] = in_road(trees, site)
    for k, (px, py, hd, size) in enumerate(pits):
        a = math.radians(hd)
        ux, uy = math.sin(a), math.cos(a)
        h = size / 2
        ring = [[round(px + ux * i * h - uy * j * h, 2), round(py + uy * i * h + ux * j * h, 2)]
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        pit_surfaces.append({"id": f"tree_pits:pit{k}", "type": "mulch", "rings": [ring], "pattern": "none",
                             "angle": round((90 - hd) % 180, 1), "density": 0, "area": "tree_pits"})
    return trees, pit_surfaces, counts, left
