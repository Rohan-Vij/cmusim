"""Baker Hall: read-only checks for the review fixes (never saves). Headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/baker_hall.blend \
        --python blender/reference/baker_hall/src/probe_fixes.py

On the evaluated (arrayed) meshes:
  - bracket gap: every MAT_CorniceGreen bracket in a *_Bands object, ray up from its top to the next surface (< 0.05 m)
  - band/glass overlap: glass faces whose G-frame box overlaps a frieze (TerraCottaBand) or a plinth/belt (CastStone)
    piece of a *_Bands object
  - hidden glass: glass face centres 0.25 m out along the normal that fall inside a convex massing solid
"""
import json
import math
from collections import defaultdict

import bpy
from mathutils import Vector

TH = math.radians(-15.04)
C_, S_ = math.cos(TH), math.sin(TH)


def G(p):
    return (p.x * C_ + p.y * S_, -p.x * S_ + p.y * C_, p.z)


dg = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene
root = bpy.data.collections["BAKER_HALL"]


def objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += objs(ch)
    return out


ALL = [o for o in objs(root) if o.type == "MESH" and not o.hide_render]


def comps(ob, matname):
    """connected components (by shared vertex) of faces with material matname, as lists of world verts."""
    e = ob.evaluated_get(dg)
    me = e.data
    mw = e.matrix_world
    idx = [i for i, m in enumerate(me.materials) if m is not None and m.name == matname]
    if not idx:
        return []
    par = {}

    def f(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    polys = [p for p in me.polygons if p.material_index in idx]
    for p in polys:
        vs = list(p.vertices)
        for v in vs[1:]:
            par[f(vs[0])] = f(v)
        f(vs[0])
    grp = defaultdict(set)
    for p in polys:
        for v in p.vertices:
            grp[f(v)].add(v)
    return [[mw @ me.vertices[v].co for v in g] for g in grp.values()]


def gbox(pts):
    g = [G(p) for p in pts]
    return tuple((min(q[k] for q in g), max(q[k] for q in g)) for k in range(3))


# ---- bracket gaps
gaps = {}
for ob in ALL:
    if not ob.name.endswith("_Bands"):
        continue
    bad = []
    n = 0
    for cpts in comps(ob, "MAT_CorniceGreen"):
        n += 1
        top = max(p.z for p in cpts)
        cx = sum(p.x for p in cpts) / len(cpts)
        cy = sum(p.y for p in cpts) / len(cpts)
        hit, loc, *_ = scene.ray_cast(dg, Vector((cx, cy, top - 0.05)), Vector((0, 0, 1)), distance=20)
        gap = (loc.z - top) if hit else 99
        if gap > 0.05:
            bad.append(round(gap, 2))
    if n:
        gaps[ob.name] = (n, len(bad), max(bad) if bad else 0)

# ---- band pieces
pieces = []
for ob in ALL:
    if not ob.name.endswith("_Bands"):
        continue
    for m in ("MAT_TerraCottaBand", "MAT_CastStone"):
        for cpts in comps(ob, m):
            pieces.append((ob.name, m, gbox(cpts)))

# ---- glass faces
glass = []
for ob in ALL:
    e = ob.evaluated_get(dg)
    me = e.data
    gi = [i for i, m in enumerate(me.materials) if m is not None and "Glass" in m.name]
    if not gi:
        continue
    mw = e.matrix_world
    nm = mw.to_3x3().inverted().transposed()
    for p in me.polygons:
        if p.material_index in gi:
            pts = [mw @ me.vertices[v].co for v in p.vertices]
            glass.append((ob.name, gbox(pts), mw @ p.center, (nm @ p.normal).normalized()))


def ov(a, b, t=0.01):
    return all(min(a[k][1], b[k][1]) - max(a[k][0], b[k][0]) > (t if k == 2 else -0.005) for k in range(3))


over = defaultdict(list)
for gn, gb, *_ in glass:
    for bn, m, bb in pieces:
        if ov(gb, bb):
            over[(gn, bn, m)].append(round(min(gb[2][1], bb[2][1]) - max(gb[2][0], bb[2][0]), 2))

# ---- hidden glass (inside a convex massing solid)
solids = []
for ob in bpy.data.collections["BAKER_HALL_MASSING"].objects:
    e = ob.evaluated_get(dg)
    mw = e.matrix_world
    nm = mw.to_3x3().inverted().transposed()
    solids.append((ob.name, [(mw @ p.center, (nm @ p.normal).normalized()) for p in e.data.polygons]))
hidden = []
for gn, gb, c, n in glass:
    q = c + n * 0.25
    for sn, fs in solids:
        if all((q - fc).dot(fn) < -0.01 for fc, fn in fs):
            hidden.append((gn, sn))
            break

print("PROBE", json.dumps(dict(
    brackets={k: v for k, v in gaps.items()},
    brackets_bad=sum(v[1] for v in gaps.values()), brackets_total=sum(v[0] for v in gaps.values()),
    overlaps={"%s|%s|%s" % k: (len(v), max(v)) for k, v in over.items()},
    glass_faces=len(glass), hidden=hidden[:20], hidden_n=len(hidden))))
