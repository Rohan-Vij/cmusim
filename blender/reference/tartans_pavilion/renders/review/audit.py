# Review audit (never saves): mesh checks, ground contact, Resnik junction probes.
import json, math, bmesh, bpy
from mathutils import Vector
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-15.9); CR, SR = math.cos(TH), math.sin(TH)
W = lambda u, v: (u * CR - v * SR, u * SR + v * CR)
ref = json.load(open(ROOT + "/blender/reference/tartans_pavilion/ref.json")); d = ref["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
gzR = lambda u, v: gz(*W(u, v))
top = bpy.data.collections["TARTANS_PAVILION"]
def objs(c):
    o = list(c.objects)
    for ch in c.children: o += objs(ch)
    return o
print("== objects")
for o in objs(top):
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    vol = bm.calc_volume(signed=True) if nm == 0 else None
    print(f"{o.name:30s} faces {len(bm.faces):5d} nonmanifold {nm:4d} zeroarea {zero:3d} vol {vol if vol is None else round(vol,2)} collide {o.get('cm_collide')} text {o.get('text')!r}")
    bm.free()
print("== ground")
for u in [495.6 + k for k in range(0, 36, 2)]:
    vo = -120.65 if u < 511.3 else -119.3
    print(f"u {u:6.1f} DEM at glass line {gzR(u, vo):.2f}  +0.5 out {gzR(u, vo + 0.5):.2f}  +1.5 out {gzR(u, vo + 1.5):.2f}")
print("west door DEM", gzR(495.1, -123.8), "pier", gzR(494.6, -125.6), "link door", gzR(531.5, -121.15))
print("== Resnik west pavilion N face probe at u 491.3 (ray from v -124 toward -v)")
with bpy.data.libraries.load(ROOT + "/blender/resnik_house.blend", link=True) as (src, dst):
    dst.collections = ["RESNIK_HOUSE"]
bpy.context.scene.collection.children.link(dst.collections[0])
dg = bpy.context.evaluated_depsgraph_get()
hide = set(o.name for o in objs(top)) | set(o.name for o in bpy.data.collections["REF"].objects)
for o in objs(top): o.hide_viewport = True
for o in bpy.data.collections["REF"].objects: o.hide_viewport = True
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene
for u in (489.5, 491.3, 493.0):
    prev = None
    for k in range(0, 60):
        z = 20.0 + k * 0.05
        p = Vector((*W(u, -124.0), z)); dirn = Vector((*W(0, -1), 0)) - Vector((*W(0, 0), 0))
        hit, loc, n, i, ob, m = sc.ray_cast(dg, p, dirn.normalized())
        vv = None
        if hit:
            vv = round(-loc.x * SR + loc.y * CR, 3)
            name = ob.name
        else:
            name = None
        if (vv, name) != prev:
            print(f"u {u} z {z:.2f} hit v {vv} {name}")
            prev = (vv, name)
print("== Resnik near the pavilion west face: rays from u 494 toward +u at v -126.0..-120 (z 18.5)")
for v in (-126.3, -126.0, -125.0):
    p = Vector((*W(493.0, v), 18.5)); dirn = (Vector((*W(1, 0), 0)) - Vector((*W(0, 0), 0))).normalized()
    hit, loc, n, i, ob, m = sc.ray_cast(dg, p, dirn)
    print("v", v, hit and round(loc.x * CR + loc.y * SR, 3), hit and ob.name)
