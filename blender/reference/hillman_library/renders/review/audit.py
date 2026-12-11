"""Review audit for hillman_library (read-only: never saves the .blend).

    blender -b blender/hillman_library.blend --python blender/reference/hillman_library/renders/review/audit.py

Plan frame (NOTES.md): TH 18.95 deg, x = u cos - v sin, y = u sin + v cos (no offset).
Prints: objects with plan/z extents, massing closure, coplanar overlaps, buried glass, and walk probes over the
collider that kit/proxies.py builds at export (built here in memory, never saved): the player is a 0.3 m capsule that
climbs risers <= 0.36 m.
"""
import bpy, bmesh, math, json, collections, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies  # noqa: E402

SLUG, TOPN = "hillman_library", "HILLMAN_LIBRARY"
TH = math.radians(18.95); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
def gzw(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
def gz(u, v): return gzw(*W(u, v))

def mname(me, i):
    if not me.materials or i >= len(me.materials) or me.materials[i] is None: return "NONE"
    return me.materials[i].name
top = bpy.data.collections[TOPN]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = []
for c in walk(top):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render: objs.append((c.name, o))
print("NOBJ", len(objs))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "users", m.users, "cull", m.use_backface_culling, tuple(round(v, 2) for v in m.diffuse_color))
for cn, o in sorted(objs, key=lambda t: t[0]):
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    gu = [G(v.x, v.y) for v in vs]
    us = [p[0] for p in gu]; vv = [p[1] for p in gu]
    mats = sorted({mname(me, p.material_index) for p in me.polygons})
    tri = sum(len(p.vertices) - 2 for p in me.polygons)
    slots = [s.material.name if s.material else None for s in o.material_slots]
    print("OBJ", o.name, cn, tri, "u", round(min(us), 2), round(max(us), 2), "v", round(min(vv), 2), round(max(vv), 2),
          "z", round(min(v.z for v in vs), 2), round(max(v.z for v in vs), 2), "collide", o.get("cm_collide"),
          "text", o.get("text"), ",".join(mats), "NONESLOT" if None in slots else "")
for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.transform(o.matrix_world)
    print("MASS", o.name, "nonmanifold", nm, "vol", round(bm.calc_volume(signed=True), 1))
    bm.free()
for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# ---- buried glass (bottom edge below grade 0.6 m outward)
bur = collections.Counter(); bex = {}
for cn, o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        if "Glass" not in mname(me, p.material_index): continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3 or p.area < 0.05: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        cen = sum(pts, Vector()) / len(pts)
        g = gzw(cen.x + n.x * 0.6, cen.y + n.y * 0.6)
        if g > zb + 0.15:
            bur[o.name] += 1
            bex.setdefault(o.name, []).append((tuple(round(c, 1) for c in G(cen.x, cen.y)), round(zb, 2), round(zt, 2), round(g, 2)))
for k, n in bur.most_common():
    print("BURIED", k, n, bex[k][:6])

# ---- coplanar overlaps across objects / materials
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.02: continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        faces.append((o.name, n, n.dot(pts[0]), pts, mname(me, p.material_index)))
buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]; buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)
def proj(pts, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); t2 = n.cross(t1)
    return [(p.dot(t1), p.dot(t2)) for p in pts]
def bbox(P): return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
hits = collections.Counter(); ex = {}
for key, idx in buck.items():
    if len(idx) < 2 or len(idx) > 3000: continue
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[0] == fb[0] and fa[4] == fb[4]: continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005: continue
            A, B = bbox(proj(fa[3], fa[1])), bbox(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.02 and oy > 0.02:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                if k not in ex:
                    cen = sum(fa[3], Vector()) / len(fa[3])
                    ex[k] = (round(ox, 2), round(oy, 2), tuple(round(c, 2) for c in G(cen.x, cen.y)), round(cen.z, 2), tuple(round(c, 2) for c in fa[1]))
for k, n in hits.most_common(80): print("COPLANAR", n, k, ex[k])

# ---- collider (in memory) + walk probes
built, report = proxies.build_all(top, SLUG)
for k, v in report.items(): print("PROXY", k, v.get("tris"), v.get("ok"))
col = bpy.data.objects["COLLIDER_" + TOPN]
me = col.data; Mw = col.matrix_world
verts = [Mw @ v.co for v in me.vertices]
bvh = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
STEP, RAD = 0.36, 0.3

def ground(x, y, zref):
    """highest walkable surface at or below zref + STEP: max(DEM, collider top)"""
    g = gzw(x, y)
    hit = bvh.ray_cast(Vector((x, y, zref + STEP + 0.01)), Vector((0, 0, -1)), 50)
    if hit[0] is not None and hit[1].z > 0.6 and hit[0].z > g:
        return hit[0].z, "col"
    return g, "dem"

def walkpath(name, pts, dstep=0.1, z0=None):
    """pts in (u, v); start z = ground. Reports rises, drops, blocks."""
    u0, v0 = pts[0]
    x, y = W(u0, v0)
    z, src = ground(x, y, gzw(x, y) if z0 is None else z0)
    log = [f"WALK {name} start ({u0:.1f},{v0:.1f}) z {z:.2f} {src}"]
    maxrise = 0.0; maxdrop = 0.0; trace = []
    for (ua, va), (ub, vb) in zip(pts, pts[1:]):
        L = math.hypot(ub - ua, vb - va); n = max(1, int(L / dstep))
        du, dv = (ub - ua) / L, (vb - va) / L
        dx, dy = du * C - dv * S, du * S + dv * C
        for i in range(1, n + 1):
            u, v = ua + (ub - ua) * i / n, va + (vb - va) * i / n
            x, y = W(u, v)
            # block test: horizontal rays from the previous point at knee/chest/head over the current feet
            blocked = None
            for hz in [STEP + 0.04 + 0.02 * k for k in range(72)]:
                o = Vector((*W(u - du * dstep, v - dv * dstep), z + hz))
                h = bvh.ray_cast(o, Vector((dx, dy, 0)), dstep + RAD)
                if h[0] is not None:
                    blocked = (hz, h[2]); break
            if blocked:
                log.append(f"  BLOCK at ({u:.2f},{v:.2f}) feet {z:.2f} ray h+{blocked[0]:.2f}")
                trace.append((round(u, 2), round(v, 2), round(z, 2)))
                print("\n".join(log)); print("  TRACE", trace[::10][-12:]); return
            nz, src = ground(x, y, z)
            if nz - z > maxrise: maxrise = nz - z
            if z - nz > maxdrop: maxdrop = z - nz
            if z - nz > 0.36: log.append(f"  DROP {z - nz:.2f} at ({u:.2f},{v:.2f}) {z:.2f}->{nz:.2f}")
            if nz - z > 0.2: log.append(f"  RISE {nz - z:.2f} at ({u:.2f},{v:.2f}) {z:.2f}->{nz:.2f} {src}")
            z = nz
            trace.append((round(u, 2), round(v, 2), round(z, 2)))
    log.append(f"  END ({pts[-1][0]:.1f},{pts[-1][1]:.1f}) z {z:.2f} maxrise {maxrise:.2f} maxdrop {maxdrop:.2f}")
    print("\n".join(log)); print("  TRACE", trace[::25])

# main entrance: from the Schenley Dr curb (u -716) west to the doors (glass at u -733.47)
walkpath("main", [(-716.5, 1.0), (-733.6, 1.0)])
walkpath("main_s", [(-716.5, -2.0), (-733.6, -2.0)])
# NE corner doors: from the Forbes sidewalk south to the doors (u -736.6, v 18.6)
walkpath("ne", [(-736.6, 25.0), (-736.6, 18.5)])
# Forbes ramp: sidewalk west of the planter-free strip, to the ramp foot, up the ramp, across the terrace to the doors
walkpath("ramp", [(-826.0, 22.0), (-826.0, 16.6), (-800.0, 16.6), (-775.15, 16.6), (-775.15, 8.3)])
walkpath("ramp_direct", [(-821.0, 22.0), (-821.0, 16.6)])
walkpath("ramp_from_sidewalk_mid", [(-810.0, 22.0), (-810.0, 16.6)])
# Forbes sidewalk along the podium wall: the walk past the building
walkpath("forbes_sidewalk", [(-830.0, 21.0), (-725.0, 21.0)])
# east terrace: can a player reach it? (plaza -> parapet / E2 edge)
walkpath("east_terrace", [(-725.0, -25.0), (-745.0, -25.0)])
walkpath("east_terrace_s", [(-725.0, -45.0), (-745.0, -45.0)])
# west stair-tower door on the west terrace (door at u -820.8, v -26.1)
walkpath("west_door", [(-830.0, -26.1), (-820.7, -26.1)])
walkpath("west_terrace_from_ramp", z0=4.7, pts=[(-805.0, 16.6), (-805.0, 12.0), (-818.0, 12.0), (-818.0, -26.1), (-820.6, -26.1)])
walkpath("west_terrace_from_north", z0=5.6, pts=[(-795.0, 16.6), (-795.0, 12.0), (-822.0, 12.0), (-822.0, -26.1), (-821.0, -26.1)])
walkpath("terrace_loop_s", z0=5.6, pts=[(-822.0, -26.1), (-822.0, -55.0), (-745.0, -55.0), (-745.0, -20.0)])
walkpath("ramp_guard_u821", [(-821.0, 22.0), (-821.0, 16.6)])
walkpath("ramp_guard_u815", [(-815.0, 22.0), (-815.0, 16.6)])
walkpath("terrace_to_addition", z0=5.6, pts=[(-775.0, 16.6), (-765.0, 16.6)])
walkpath("terrace_edge_n", z0=5.6, pts=[(-785.0, 15.0), (-785.0, 21.0)])
walkpath("terrace_edge_e2", z0=5.2, pts=[(-745.0, -25.0), (-736.0, -25.0)])
walkpath("terrace_edge_w", z0=5.6, pts=[(-821.5, -40.0), (-826.0, -40.0)])
walkpath("forbes_wall_to_terrace", [(-785.0, 22.0), (-785.0, 16.0)])
# export lane: east (Schenley Plaza) arcade under the terraces (review defect 4): enter at grade, stop at the glazing
walkpath("arcade_e", [(-725.0, -48.2), (-745.0, -48.2)])
walkpath("arcade_e_mid", [(-725.0, -38.0), (-745.0, -38.0)])
walkpath("arcade_e2", [(-725.0, -25.0), (-748.0, -25.0)])
walkpath("arcade_along", [(-738.5, -50.0), (-738.5, -33.0), (-742.4, -31.0), (-742.4, -18.0)])
# NE corner doors after the landing trim, approached diagonally from the corner plaza
walkpath("ne_diag", [(-728.0, 24.0), (-736.6, 19.6), (-736.6, 18.5)])
walkpath("main_diag", [(-722.0, 12.0), (-733.6, 2.0)])

# sills vs grade for every door object
for nm in ("F_Main_Doors", "F_NE_Doors", "F_Forbes_TerraceDoors", "F_StairW_Door"):
    o = bpy.data.objects.get(nm)
    if not o: continue
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    zb = min(v.z for v in vs)
    cx = sum(v.x for v in vs) / len(vs); cy = sum(v.y for v in vs) / len(vs)
    print("DOOR", nm, "uv", tuple(round(c, 2) for c in G(cx, cy)), "sill", round(zb, 2), "dem_here", round(gzw(cx, cy), 2))
proxies.remove(built)
