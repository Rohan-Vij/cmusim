# Read-only check of the export-pass fixes (no save): rear roof manifold + plan, stair / stringer / sill planes.
import bpy, bmesh, math
OX, OY, TH = -314.244, 8.835, 4.875
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def uv(x, y):
    dx, dy = x - OX, y - OY
    return round(dx * c + dy * s, 3), round(-dx * s + dy * c, 3)
o = bpy.data.objects["M_Roof_Rear"]
bm = bmesh.new(); bm.from_mesh(o.data)
print("ROOF verts", sorted({(*uv(v.co.x, v.co.y), round(v.co.z, 3)) for v in bm.verts}))
print("ROOF nonmanifold", sum(1 for e in bm.edges if not e.is_manifold), "faces", len(bm.faces))
nb = [f for f in bm.faces if f.normal.z < -0.9]
print("ROOF soffit normals down", len(nb))
bm.free()
for n in ("SIGN_3",):
    ob = bpy.data.objects[n]
    zs = [ (ob.matrix_world @ v.co).z for v in ob.data.vertices]
    print(n, round(min(zs), 3), round(max(zs), 3), sorted({uv(*(ob.matrix_world @ v.co).xy)[0] for v in ob.data.vertices}))
