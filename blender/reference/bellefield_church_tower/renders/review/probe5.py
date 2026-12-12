import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(20.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -539.40, 203.00
def UV(p): dx, dy = p.x - OX, p.y - OY; return (round(dx * C + dy * S, 2), round(-dx * S + dy * C, 2), round(p.z, 2))
def NUV(n): return (round(n.x * C + n.y * S, 2), round(-n.x * S + n.y * C, 2), round(n.z, 2))
o = bpy.data.objects["M_Shaft"]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.normal_update()
t = BVHTree.FromBMesh(bm)
def parity(p, d):
    n = 0; q = p.copy()
    for _ in range(200):
        loc, nn, idx, dist = t.ray_cast(q, d)
        if loc is None: break
        n += 1; q = loc + d * 1e-4
    return n
flipped = []
for f in bm.faces:
    a = f.calc_area()
    if a < 1e-5: continue
    c = f.calc_center_median(); n = f.normal
    # several jittered directions around the normal to avoid edge grazing
    votes = 0
    for j in (Vector((0.013, 0.007, 0.011)), Vector((-0.009, 0.012, -0.005)), Vector((0.004, -0.011, 0.008))):
        d = (n + j).normalized()
        votes += parity(c + d * 2e-3, d) % 2
    if votes >= 2:
        flipped.append((round(a, 3), UV(c), NUV(n), o.material_slots[f.material_index].material.name))
print("M_Shaft faces", len(bm.faces), "inward-facing (parity)", len(flipped), "area", round(sum(x[0] for x in flipped), 2))
for x in sorted(flipped, key=lambda x: -x[0])[:40]: print(x)
degen = [(UV(f.calc_center_median()), o.material_slots[f.material_index].material.name) for f in bm.faces if f.calc_area() < 1e-5]
print("degenerate", len(degen), degen[:11])
