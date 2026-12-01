"""Shadow + collider proxy meshes for a hero-building model collection.

    SHADOW_<SLUG>    one joined opaque mesh, <= SHADOW_BUDGET triangles. Source: the <SLUG>_MASSING
                     collection when it has meshes (lidar-verified volumes are the ideal caster), else the
                     opaque render meshes (not all-glass) whose largest dimension is >= MIN_CASTER.
    COLLIDER_<SLUG>  <= COLLIDER_BUDGET triangles. Source: the render meshes minus detail — objects or
                     collections with custom property cm_collide = 0, and everything in a *_DETAIL collection.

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
COLLIDER_BUDGET = 8000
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
    objs = []
    for o in common.model_objects(coll, {"MESH"}):
        path = common.collections_of(o, coll)
        if _flag_off(o, path) or any(c.upper().endswith("_DETAIL") for c in path):
            continue
        objs.append(o)
    massing = common.child_collection(coll, "MASSING")
    keep = set(common.model_objects(massing, {"MESH"})) if massing is not None else set()
    return objs, keep, "render-minus-detail"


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
    for _ in range(4):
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


def build_all(coll, slug=None):
    """Build SHADOW_<SLUG> and COLLIDER_<SLUG> for the model collection. Returns (objects, {name: info})."""
    tag = (slug or coll.name).upper()
    out, report = [], {}
    for prefix, sources, budget, small in (("SHADOW", shadow_sources, SHADOW_BUDGET, "drop"),
                                           ("COLLIDER", collider_sources, COLLIDER_BUDGET, "box")):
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
