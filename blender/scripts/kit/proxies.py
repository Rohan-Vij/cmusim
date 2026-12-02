"""Shadow + collider proxy meshes for a hero-building model collection.

    SHADOW_<SLUG>    one joined opaque mesh, <= SHADOW_BUDGET triangles. Source: the <SLUG>_MASSING
                     collection when it has meshes (lidar-verified volumes are the ideal caster), else the
                     opaque render meshes (not all-glass) whose largest dimension is >= MIN_CASTER.
    COLLIDER_<SLUG>  <= COLLIDER_BUDGET triangles. Source: the render meshes minus detail — objects or
                     collections with custom property cm_collide = 0, and everything in a *_DETAIL collection.
                     Built per loose part (build_collider): facade relief (mullions, frames, trims: sticks thinner
                     than RELIEF_THIN and RELIEF_MID, under RELIEF_MAX long; never a panel such as a door, every vertex within RELIEF_SKIN of a larger surface, not glass or a door) is
                     dropped first; then the walk zone (WALK_ZONE over the local grade) stays exact while what is
                     above it is decimated; then small loose parts above the walk zone become boxes one by one.
                     Openings people walk through (doorways, arcades, sidewalks under canopies) are never filled.
                     Only if all that is still over budget do whole small objects become boxes (the old path).

Both are welded (1 cm), planar-decimated (coplanar faces dissolved, which never moves a surface) and
triangulated. If that is still over budget, the smallest source objects are simplified in steps (never the
massing): the shadow drops them, the collider replaces each by its Z-rotated min-area bounding box (12 triangles, so
windows/fins/canopies still block). As a last resort a collapse decimation fits the budget. The proxies are created in world space
(identity transform), without materials or UVs, linked to the scene collection; remove() deletes them again.
The runtime contract for these nodes is in ARCHITECTURE.md ("glb conventions").
"""
import math

import bmesh
import bpy
from mathutils import Vector, geometry

from . import common

SHADOW_BUDGET = 3000
COLLIDER_BUDGET = 16000   # raised from 8k: collapse-decimating the upper floors opened holes fliers passed through
MIN_CASTER = 0.8          # m: casters smaller than this never cast (ARCHITECTURE.md, C2)
WELD = 0.01               # m
PLANAR_DEG = 1.0          # dissolve faces within this angle of coplanar
DROP_STEPS = (0.8, 1.5, 3.0, 6.0, 12.0, 24.0, 48.0)  # m: drop source objects whose largest dimension is below this


def _flag_off(obj, colls):
    if obj.get("cm_collide", 1) in (0, False, "0"):
        return True
    return any(bpy.data.collections[c].get("cm_collide", 1) in (0, False, "0") for c in colls)


def _all_glass(obj):
    mats = [s.material for s in obj.material_slots if s.material]
    return bool(mats) and all("glass" in m.name.lower() and "spandrel" not in m.name.lower() for m in mats)


def _max_dim(obj):
    return max(obj.dimensions) if obj.type == "MESH" else 0.0


def shadow_sources(coll):
    massing = common.child_collection(coll, "MASSING")
    if massing is not None:
        objs = common.model_objects(massing, {"MESH"})
        if objs:
            return objs, set(objs), "massing"
    objs = [o for o in common.model_objects(coll, {"MESH"}) if not _all_glass(o) and _max_dim(o) >= MIN_CASTER]
    return objs, set(), "opaque"


def collider_sources(coll):
    """(objects, keep, method, detail): every render mesh. Objects flagged cm_collide = 0 or in a *_DETAIL
    collection are `detail`: their sticks that hug a larger surface are dropped like facade relief (even glass
    mullions), but detail that stands out or is a panel (a projecting bay, a box window, a fin, a door) collides."""
    objs, detail = [], set()
    for o in common.model_objects(coll, {"MESH"}):
        path = common.collections_of(o, coll)
        if _flag_off(o, path) or any(c.upper().endswith("_DETAIL") for c in path):
            detail.add(o)
        objs.append(o)
    massing = common.child_collection(coll, "MASSING")
    keep = set(common.model_objects(massing, {"MESH"})) if massing is not None else set()
    return objs, keep, "render", detail


BOX_FACES = ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))


def _yaw_box(o, deps):
    """8 world-space corners (bound_box order) of the smallest-footprint box around o, rotated about Z only.

    Buildings are vertical: a min-area rectangle of the 2D convex hull (one edge flush with a hull edge)
    keeps a diagonal facade a thin slab instead of the axis-aligned box of its whole diagonal.
    """
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [o.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return _box_of_points(pts)


def _box_of_points(pts):
    """8 corners (bound_box order) of the min-footprint yaw-rotated box around world points, or None."""
    if len(pts) < 3:
        return None
    hull = [pts[i] for i in geometry.convex_hull_2d([(p.x, p.y) for p in pts])]
    if len(hull) < 2:
        return None
    best = None
    for i in range(len(hull)):
        a, b = hull[i], hull[(i + 1) % len(hull)]
        ang = math.atan2(b.y - a.y, b.x - a.x)
        c, s = math.cos(ang), math.sin(ang)
        us = [p.x * c + p.y * s for p in hull]
        vs = [-p.x * s + p.y * c for p in hull]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or area < best[0]:
            best = (area, c, s, min(us), max(us), min(vs), max(vs))
    _, c, s, u0, u1, v0, v1 = best
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    w = lambda u, v, z: Vector((u * c - v * s, u * s + v * c, z))  # noqa: E731
    return [w(u0, v0, z0), w(u0, v0, z1), w(u0, v1, z1), w(u0, v1, z0),
            w(u1, v0, z0), w(u1, v0, z1), w(u1, v1, z1), w(u1, v1, z0)]


def _joined(objs, deps, boxed=()):
    """One bmesh in world space: full evaluated meshes for objs, oriented bounding boxes for boxed."""
    bm = bmesh.new()
    for o in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        bm.from_mesh(me)
        ev.to_mesh_clear()
    for o in boxed:
        box = _yaw_box(o, deps)
        if box is None:
            continue
        corners = [bm.verts.new(c) for c in box]
        for f in BOX_FACES:
            try:
                bm.faces.new([corners[i] for i in f])
            except ValueError:  # degenerate (flat) box: duplicate face
                pass
    if boxed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _simplify(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(PLANAR_DEG), use_dissolve_boundaries=False,
                             verts=bm.verts, edges=bm.edges, delimit=set())
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return len(bm.faces)


def _to_object(name, bm):
    old = bpy.data.objects.get(name)
    if old is not None:
        remove([old])
    me = bpy.data.meshes.new(name)
    for layer in list(bm.faces.layers.int.values()):
        bm.faces.layers.int.remove(layer)
    bm.to_mesh(me)
    bm.free()
    for layer in list(me.uv_layers):
        me.uv_layers.remove(layer)
    for attr in list(me.color_attributes):
        me.color_attributes.remove(attr)
    me.materials.clear()
    ob = bpy.data.objects.new(name, me)
    ob["cm_proxy"] = name.split("_", 1)[0].lower()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _collapse(ob, budget, tris):
    """Collapse-decimate ob in place until it fits the budget; returns the triangle count."""
    ratio = budget / max(tris, 1) * 0.97
    for _ in range(10):
        mod = ob.modifiers.new("cm_fit", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        deps = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
        ob.modifiers.remove(mod)
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        n = len(bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        if n <= budget:
            return n
        ratio *= budget / n * 0.95
    return n


def build(name, objs, keep, budget, method, small="drop"):
    """Join + simplify objs into object `name` within budget. Returns (object, info dict).

    small = "drop" | "box": what happens to source objects below each DROP_STEPS size while over budget.
    """
    deps = bpy.context.evaluated_depsgraph_get()
    info = {"name": name, "budget": budget, "source": method, "sourceObjects": len(objs), "smallObjects": small,
            "smallBelowM": 0.0}
    if not objs:
        info.update(tris=0, ok=False, error="no source meshes")
        return None, info
    src, boxed = list(objs), []
    bm = _joined(src, deps)
    tris = _simplify(bm)
    info["planarTris"] = tris
    for step in DROP_STEPS:
        if tris <= budget:
            break
        big = [o for o in src if o in keep or _max_dim(o) >= step]
        if len(big) == len(src):
            continue
        if not big and small == "drop":
            break
        if small == "box":
            boxed += [o for o in src if o not in big]
        bm.free()
        src = big
        bm = _joined(src, deps, boxed)
        tris = _simplify(bm)
        info["smallBelowM"] = step
        info.setdefault("steps", []).append([step, tris])
    info["usedObjects"] = len(src)
    info["boxedObjects"] = len(boxed)
    ob = _to_object(name, bm)
    if tris > budget:
        tris = _collapse(ob, budget, tris)
        info["collapsed"] = True
    info.update(tris=tris, ok=tris <= budget)
    return ob, info


RELIEF_THIN = 0.2     # m: a part thinner than this ...
RELIEF_MID = 0.35     # m: ... and narrower than this (a stick: mullion, frame, trim; panels such as doors stay) ...
RELIEF_MAX = 8.0      # m: ... and shorter than this ...
RELIEF_NEAR = 0.45    # m: ... whose centre is this close to a larger surface ...
RELIEF_SKIN = 0.3     # m: ... and that stands out no further than this from it is facade relief (dropped)
KEEP_MATS = ("glass", "door", "rail", "gate")


def _loose_parts(bm):
    """Connected face sets of a bmesh (through shared vertices)."""
    bm.faces.index_update()
    bm.faces.ensure_lookup_table()
    seen, parts = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, part = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            part.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        parts.append(part)
    return parts


def _extents(pts):
    """(thin, middle, long) extents of a point set: min-area yaw rectangle in plan plus the height."""
    if len(pts) < 2:
        return 0.0, 0.0, 0.0
    hull = [pts[i] for i in geometry.convex_hull_2d([(p.x, p.y) for p in pts])]
    best = None
    for i in range(max(1, len(hull))):
        a, b = hull[i], hull[(i + 1) % len(hull)]
        ang = math.atan2(b.y - a.y, b.x - a.x) if len(hull) > 1 else 0.0
        c, s = math.cos(ang), math.sin(ang)
        us = [p.x * c + p.y * s for p in pts]
        vs = [-p.x * s + p.y * c for p in pts]
        w, d = max(us) - min(us), max(vs) - min(vs)
        if best is None or w * d < best[0]:
            best = (w * d, w, d)
    h = max(p.z for p in pts) - min(p.z for p in pts)
    e = sorted((best[1], best[2], h))
    return e[0], e[1], e[2]


def collider_parts(objs, deps, detail=frozenset()):
    """One world-space bmesh of objs without facade relief, and a report. See the module docstring."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    flags = bm.faces.layers.int.new("cm_flags")   # 1 = glass / door (never relief), 2 = detail object
    for o in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        names = [(s.material.name.lower() if s.material else "") for s in o.material_slots]
        n0 = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            nm = names[f.material_index] if f.material_index < len(names) else ""
            f[flags] = (1 if any(k in nm for k in KEEP_MATS) and "spandrel" not in nm else 0) | (2 if o in detail else 0)
        ev.to_mesh_clear()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD)
    bm.faces.index_update()
    parts = _loose_parts(bm)
    info = []
    for part in parts:
        pts = list({v.index: v.co.copy() for f in part for v in f.verts}.values())
        thin, mid, long = _extents(pts)
        if mid >= RELIEF_MID:
            thin = RELIEF_THIN  # a panel (door, louvre, cladding): never relief
        keep = any(f[flags] & 1 for f in part)
        info.append((part, pts, thin, long, keep, all(f[flags] & 2 for f in part)))
    big = [p for p in info if not (p[2] < RELIEF_THIN and p[3] < RELIEF_MAX) and not p[5]]
    verts, polys = [], []
    for part, _pts, _t, _l, _k, _d in big:
        for f in part:
            base = len(verts)
            verts += [v.co.copy() for v in f.verts]
            polys.append(list(range(base, base + len(f.verts))))
    tree = BVHTree.FromPolygons(verts, polys) if polys else None
    drop = []
    for part, pts, thin, long, keep, det in info:
        if tree is None or (keep and not det) or not (thin < RELIEF_THIN and long < RELIEF_MAX):
            continue
        c = sum(pts, Vector()) / len(pts)
        if tree.find_nearest(c, RELIEF_NEAR)[0] is None:
            continue
        # a rail on a roof or a fin standing off a wall is thin and near, but stands out: it stays
        if all(tree.find_nearest(p, RELIEF_SKIN)[0] is not None for p in pts):
            drop += part
    if drop:
        bmesh.ops.delete(bm, geom=list({f.index: f for f in drop}.values()), context="FACES")
    report = {"parts": len(parts), "reliefParts": sum(1 for p in info if p[2] < RELIEF_THIN and p[3] < RELIEF_MAX),
              "droppedFaces": len(drop)}
    return bm, report


PART_STEPS = (0.6, 1.2, 2.5, 5.0, 10.0)  # m: box loose parts shorter than this (each part alone, so openings stay)


def _box_parts(bm, below):
    """Replace every loose part longer-side < `below` (and more than 12 faces) by its yaw box, in place. Parts in
    the walk zone are never boxed (a box of a door surround or a pergola fills the opening people walk through)."""
    local_base = _base_fn(bm)
    parts = _loose_parts(bm)
    boxes, gone = [], []
    for part in parts:
        if len(part) <= 12:
            continue
        pts = list({v.index: v.co.copy() for f in part for v in f.verts}.values())
        if _extents(pts)[2] >= below:
            continue
        low = min(pts, key=lambda p: p.z)
        if low.z < local_base(low.x, low.y) + WALK_ZONE:
            continue
        box = _box_of_points(pts)
        if box is None:
            continue
        boxes.append(box)
        gone += part
    if gone:
        bmesh.ops.delete(bm, geom=list({f.index: f for f in gone}.values()), context="FACES")
    for box in boxes:
        corners = [bm.verts.new(c) for c in box]
        for f in BOX_FACES:
            try:
                bm.faces.new([corners[i] for i in f])
            except ValueError:
                pass
    return len(boxes)


WALK_ZONE = 4.5   # m above the local grade (lidar terrain): faces below stay exact (doorways, arcades, steps)
WALK_ZONES = (WALK_ZONE, 3.2, 2.6)  # tried in turn while the exact zone alone is over budget (2.6 = body + jump)
UPPER_SPECK = 2.6  # m: over budget, loose pieces above the walk zone shorter than this are dropped
BASE_CELL = 2.0   # m: grid of the lowest geometry, min-filtered over BASE_REACH cells, as the local grade


def _base_fn(bm):
    """local_base(x, y): the local grade. The lidar terrain (REF_terrain, from the reference) when the .blend has
    it; else the lowest model geometry within BASE_CELL * 3 m."""
    ref = bpy.data.objects.get("REF_terrain")
    if ref is not None and ref.type == "MESH" and len(ref.data.polygons):
        from mathutils.bvhtree import BVHTree
        mw = ref.matrix_world
        tree = BVHTree.FromPolygons([mw @ v.co for v in ref.data.vertices], [list(p.vertices) for p in ref.data.polygons])
        down = Vector((0.0, 0.0, -1.0))
        fallback = _grid_base(bm)

        def terrain_base(x, y):
            hit = tree.ray_cast(Vector((x, y, 1.0e4)), down, 2.0e4)
            return hit[0].z if hit[0] is not None else fallback(x, y)
        return terrain_base
    return _grid_base(bm)


def _grid_base(bm):
    """local_base(x, y) from the model itself: the lowest geometry within BASE_CELL * 3 m."""
    base = {}
    for v in bm.verts:
        k = (math.floor(v.co.x / BASE_CELL), math.floor(v.co.y / BASE_CELL))
        if k not in base or v.co.z < base[k]:
            base[k] = v.co.z
    reach = 3

    def local_base(x, y):
        i, j = math.floor(x / BASE_CELL), math.floor(y / BASE_CELL)
        best = None
        for di in range(-reach, reach + 1):
            for dj in range(-reach, reach + 1):
                z = base.get((i + di, j + dj))
                if z is not None and (best is None or z < best):
                    best = z
        return best if best is not None else -1e9
    return local_base


def _split_walk_zone(bm, zone=WALK_ZONE):
    """Split bm into (low, high) bmeshes: faces reaching below `zone` over the local base, and the rest."""
    local_base = _base_fn(bm)
    low, high = bmesh.new(), bmesh.new()
    for f in bm.faces:
        c = f.calc_center_median()
        zmin = min(v.co.z for v in f.verts)
        dst = low if zmin < local_base(c.x, c.y) + zone else high
        vs = [dst.verts.new(v.co) for v in f.verts]
        try:
            dst.faces.new(vs)
        except ValueError:
            pass
    for b in (low, high):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=WELD)
    return low, high


def _fit_upper(name, bm, budget, zone=WALK_ZONE):
    """Walk zone exact, everything above collapse-decimated to fit. Returns (object, low tris, high tris) or None."""
    low, high = _split_walk_zone(bm, zone)
    bmesh.ops.triangulate(low, faces=low.faces)
    bmesh.ops.triangulate(high, faces=high.faces)
    if len(low.faces) + len(high.faces) > budget:
        # above the walk zone, pieces under UPPER_SPECK m (finials, brackets, vents) don't matter and no collapse
        # can merge separate pieces: drop them
        specks = [f for part in _loose_parts(high)
                  if _extents(list({v.index: v.co for f in part for v in f.verts}.values()))[2] < UPPER_SPECK for f in part]
        if specks:
            bmesh.ops.delete(high, geom=specks, context="FACES")
    nl, nh = len(low.faces), len(high.faces)
    room = int((budget - nl) * 0.97)
    if room < 200 or nh == 0:
        low.free(); high.free()
        return None
    hi = _to_object(name + "_HI", high)
    if nh > room:
        nh = _collapse(hi, room, nh)
    merged = bmesh.new()
    merged.from_mesh(hi.data)
    remove([hi])
    me = bpy.data.meshes.new(name + "_LO")
    low.to_mesh(me)
    low.free()
    merged.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(merged, faces=merged.faces)
    n = len(merged.faces)
    return _to_object(name, merged), nl, n - nl


def build_collider(name, objs, keep, budget, method, detail=frozenset()):
    """COLLIDER_<SLUG>, in order of preference while over budget:
    1. render minus detail, facade relief dropped (exact surfaces everywhere);
    2. the walk zone (WALK_ZONE over the local base) exact, everything above collapse-decimated;
    3. small loose parts boxed one by one (PART_STEPS), then step 2 again;
    4. the old path: whole small objects boxed, then collapse (build())."""
    deps = bpy.context.evaluated_depsgraph_get()
    if not objs:
        return None, {"name": name, "budget": budget, "source": method, "tris": 0, "ok": False, "error": "no source meshes"}
    base, rep = collider_parts(objs, deps, detail)
    common_info = {"name": name, "budget": budget, "source": method + "-minus-relief", "sourceObjects": len(objs),
                   "usedObjects": len(objs), "boxedObjects": 0, **rep}
    bm = base.copy()
    tris = _simplify(bm)
    rep["trisAfterRelief"] = common_info["trisAfterRelief"] = tris
    if tris <= budget:
        base.free()
        return _to_object(name, bm), {**common_info, "smallObjects": "relief-dropped", "planarTris": tris, "tris": tris, "ok": True}
    steps = []
    for step in (0.0,) + PART_STEPS:
        if step > 0:
            bm.free()
            bm = base.copy()
            n = _box_parts(bm, step)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            tris = _simplify(bm)
            steps.append([step, n, tris])
            if tris <= budget:
                base.free()
                return _to_object(name, bm), {**common_info, "smallObjects": "parts-boxed", "planarTris": tris,
                                              "partSteps": steps, "tris": tris, "ok": True}
        for zone in WALK_ZONES:
            fit = _fit_upper(name, bm, budget, zone)
            if fit is None:
                continue
            ob, nl, nh = fit
            if nl + nh <= budget:
                bm.free(); base.free()
                return ob, {**common_info, "smallObjects": "upper decimated" + (", parts boxed" if step else ""),
                            "planarTris": tris, "partSteps": steps, "walkZoneTris": nl, "upperTris": nh,
                            "walkZoneM": zone, "tris": nl + nh, "ok": True}
            remove([ob])
    bm.free(); base.free()
    ob, info = build(name, [o for o in objs if o not in detail], keep, budget, method + "-minus-detail", "box")
    info["relief"] = {**rep, "partSteps": steps}
    return ob, info


def build_all(coll, slug=None):
    """Build SHADOW_<SLUG> and COLLIDER_<SLUG> for the model collection. Returns (objects, {name: info})."""
    tag = (slug or coll.name).upper()
    out, report = [], {}
    for prefix, sources, budget, small in (("SHADOW", shadow_sources, SHADOW_BUDGET, "drop"),
                                           ("COLLIDER", collider_sources, COLLIDER_BUDGET, "box")):
        if prefix == "COLLIDER":
            objs, keep, method, detail = sources(coll)
            ob, info = build_collider(f"{prefix}_{tag}", objs, keep, budget, method, detail)
        else:
            objs, keep, method = sources(coll)
            ob, info = build(f"{prefix}_{tag}", objs, keep, budget, method, small)
        if ob is not None:
            out.append(ob)
        report[info["name"]] = info
    return out, report


def remove(objs):
    for ob in objs:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
