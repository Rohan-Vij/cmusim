# read-only review probe for warwick_plaza (never saves): inventory, collider walks, door rays, base gaps, glass at grade
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d = json.load(open(ROOT + "/blender/reference/warwick_plaza/ref.json"))["dem"]
def G(th, u, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return (u * c - v * s, u * s + v * c)
def UV(th, x, y):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return (x * c + y * s, -x * s + y * c)
def dem(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i = int(math.floor(fx)); j = int(math.floor(fy)); tx = fx - i; ty = fy - j
    def g(a, b):
        a = min(max(a, 0), d["nx"] - 1); b = min(max(b, 0), d["ny"] - 1); return d["z"][b * d["nx"] + a]
    return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty
coll = bpy.data.collections["WARWICK_PLAZA"]
print("== inventory")
for o in common.model_objects(coll, {"MESH"}):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
    print(f"OBJ {o.name:22s} coll={o.users_collection[0].name:32s} tris={sum(len(p.vertices)-2 for p in o.data.polygons):5d} "
          f"x {min(xs):.2f}..{max(xs):.2f} y {min(ys):.2f}..{max(ys):.2f} z {min(zs):.2f}..{max(zs):.2f} "
          f"mats={[m.name for m in o.data.materials]} props={ {k: o[k] for k in o.keys() if not k.startswith('_')} } hide_r={o.hide_render}")
built, rep = proxies.build_all(coll, "warwick_plaza")
col = [o for o in built if o.name.startswith("COLLIDER")][0]
me = col.data
tree = BVHTree.FromPolygons([col.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_WARWICK_PLAZA"]["tris"])
def top(x, y, zs):
    h = tree.ray_cast(Vector((x, y, zs)), Vector((0, 0, -1)), 30); return h[0].z if h[0] else None
def walk(name, p0, p1, step=0.05, start_z=None):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); n = int(L / step)
    z = start_z if start_z is not None else dem(*p0); out = []; maxrise = 0; blocked = None; maxdrop = 0
    for k in range(n + 1):
        t = k / n; x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        tz = top(x, y, z + 1.8); g = dem(x, y); nz = max(g, tz if tz is not None else -99)
        if nz - z > 0.35: blocked = (round(x, 2), round(y, 2), round(z, 2), round(nz, 2)); break
        maxrise = max(maxrise, nz - z); maxdrop = max(maxdrop, z - nz)
        if k % 10 == 0: out.append(f"{x:.1f},{y:.1f}:{nz:.2f}{'c' if tz is not None and tz >= g else 'g'}")
        z = nz
    print("WALK", name, "maxrise", round(maxrise, 3), "maxdrop", round(maxdrop, 3), "blocked", blocked, "end z", round(z, 2))
    print("   ", " ".join(out))
def hray(nm, p, dirv, z, t=None, maxd=12):
    dv = Vector((dirv[0], dirv[1], 0)).normalized()
    h = (t or tree).ray_cast(Vector((p[0], p[1], z)), dv, maxd)
    if h[0] is None: print("RAY", nm, "z", z, "no hit"); return None
    return h
# lobby door: grid A u 427.15..429.75 on v 313.19, outward +v (north)
print("== lobby")
for du in (-0.4, 0.0, 0.4):
    u = 427.75 + du
    walk(f"lobby{du:+}", G(-6, u, 322.0), G(-6, u, 312.6))
print("DEM lobby line", " ".join(f"v{v}:{dem(*G(-6,427.75,v)):.2f}" for v in (312.5, 313.3, 314, 315, 316, 317, 318, 320, 322, 324)))
for z in (15.7, 16.4, 17.3):
    h = hray("lobby", G(-6, 427.75, 318.0), (G(-6, 0, -1)[0], G(-6, 0, -1)[1]), z)
    if h: print("RAY lobby z", z, "hit uv", [round(a, 3) for a in UV(-6, h[0].x, h[0].y)])
print("== E door")
for du in (-0.3, 0.25):
    u = 546.9 + du
    walk(f"edoor{du:+}", G(17.3, u, 121.0), G(17.3, u, 111.5))
print("DEM E door line", " ".join(f"v{v}:{dem(*G(17.3,546.9,v)):.2f}" for v in (111.5, 112.2, 113, 114, 115, 116, 118, 120)))
for z in (15.7, 16.4, 17.3):
    h = hray("edoor", G(17.3, 546.9, 117.0), G(17.3, 0, -1), z)
    if h: print("RAY edoor z", z, "hit uv", [round(a, 3) for a in UV(17.3, h[0].x, h[0].y)])
print("== garage")
for dv in (-1.0, 0.0, 1.0):
    v = 103.25 + dv
    walk(f"garage{dv:+}", G(17.3, 560.0, v), G(17.3, 552.3, v))
print("DEM garage line", " ".join(f"u{u}:{dem(*G(17.3,u,103.25)):.2f}" for u in (552.5, 553, 553.5, 554, 555, 556, 558, 560)))
for z in (16.0, 17.0, 18.0):
    h = hray("garage", G(17.3, 557.0, 103.25), G(17.3, -1, 0), z)
    if h: print("RAY garage z", z, "hit uv", [round(a, 3) for a in UV(17.3, h[0].x, h[0].y)])
# drive under the canopy: walk along it from W end bay to E end bay at v_A 314.5 / kink / v_B 113.5
print("== covered drive")
walk("drive W->E", G(-6, 427.8, 314.6), G(-6, 444, 314.6))
walk("drive kink", G(-6, 440, 313.0), G(17.3, 535, 111.5))
walk("drive E", G(17.3, 534, 113.6), G(17.3, 547.2, 113.6))
# render-mesh BVH for first-hit material + base gaps + glass at grade
deps = bpy.context.evaluated_depsgraph_get()
rv, rp, rm = [], [], []
for o in common.model_objects(coll, {"MESH"}):
    if o.hide_render: continue
    ev = o.evaluated_get(deps); m = ev.to_mesh(); b = len(rv)
    rv += [o.matrix_world @ v.co for v in m.vertices]; rp += [[b + i for i in p.vertices] for p in m.polygons]
    rm += [(o.name, o.material_slots[p.material_index].material.name if o.material_slots else "") for p in m.polygons]
    ev.to_mesh_clear()
rt = BVHTree.FromPolygons(rv, rp)
def rhit(nm, p, dirv, z):
    h = hray(nm, p, dirv, z, rt)
    if h: print("RHIT", nm, "z", z, "xy", round(h[0].x, 2), round(h[0].y, 2), "dist", round(h[3], 2), rm[h[2]])
for z in (15.7, 16.6, 17.5): rhit("lobby", G(-6, 427.75, 318.0), G(-6, 0, -1), z)
for z in (15.7, 16.6, 17.5): rhit("edoor", G(17.3, 546.9, 117.0), G(17.3, 0, -1), z)
for z in (16.0, 17.0, 18.0): rhit("garage", G(17.3, 557.0, 103.25), G(17.3, -1, 0), z)
for z in (18.2, 18.3, 18.4): rhit("sign", G(-6, 435.4, 318.0), G(-6, 0, -1), z)
# wall faces to check: brick lines of M_Upper/M_Base per edge: scan the base ring
B = [o for o in coll.all_objects if o.name == "M_Base"][0]
ring = []
bm = B.data
zs = sorted({round(v.co.z, 2) for v in bm.vertices})
print("M_Base z levels", zs[:4], zs[-3:])
lo = [Vector((v.co.x, v.co.y)) for v in bm.vertices if abs(v.co.z - zs[0]) < 0.01]
print("M_Base base verts", len(lo))
# outward-ray base-gap scan along the BASE polygon edges using face normals at the bottom
for p in bm.polygons:
    if abs(p.normal.z) > 0.5: continue
    vs = [bm.vertices[i].co for i in p.vertices]
    a = min(vs, key=lambda c: (c.z, c.x)); 
    xy = sorted({(round(c.x, 3), round(c.y, 3)) for c in vs})
    if len(xy) < 2: continue
    (x0, y0), (x1, y1) = xy[0], xy[-1]
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.3: continue
    n = p.normal
    gaps = []; low = []; s = 0.2
    while s < L - 0.2:
        x = x0 + (x1 - x0) * s / L; y = y0 + (y1 - y0) * s / L
        g = dem(x + n.x * 0.5, y + n.y * 0.5)
        o = Vector((x + n.x * 1.5, y + n.y * 1.5, g + 0.05))
        h = rt.ray_cast(o, Vector((-n.x, -n.y, 0)), 2.5)
        if h[0] is None: gaps.append((round(x, 1), round(y, 1), round(g, 2)))
        for k in range(-3, 4):
            o.z = g + k * 0.1
            h = rt.ray_cast(o, Vector((-n.x, -n.y, 0)), 2.5)
            if h[0] is not None and "Glass" in rm[h[2]][1]:
                low.append((round(x, 1), round(y, 1), round(g, 2), round(o.z, 2), rm[h[2]][0])); break
        s += 0.5
    print(f"BASEFACE n=({n.x:.2f},{n.y:.2f}) ({x0:.1f},{y0:.1f})->({x1:.1f},{y1:.1f}) L={L:.1f} gaps {len(gaps)} {gaps[:5]} glasslow {len(low)} {low[:4]}")
# DEM vs base bottom: M_Base bottom 12.86; check DEM inside footprint near rear to make sure the wing isn't floating/buried
print("DEM rear", " ".join(f"({x},{y}):{dem(x,y):.2f}" for x, y in ((466, 233), (476, 233), (486, 234), (489, 240), (449.5, 251), (464, 248), (500.5, 255), (494, 275), (452, 271), (451, 260))))
proxies.remove(built)
