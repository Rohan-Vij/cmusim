"""Review probe (read-only): soffit normals, NE strip pane z-ranges, canopy columns, bridge windows."""
import bpy, math, collections
TH = math.radians(42.9); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for nm in ("F_BridgeSoffit", "M_WingB_North", "M_Bridge"):
    o = bpy.data.objects[nm]; R = o.matrix_world.to_3x3()
    for p in o.data.polygons:
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.9: print("NORM", nm, o.data.materials[p.material_index].name, "nz", round(n.z, 2), "z", round((o.matrix_world @ p.center).z, 2))
def zbands(nm, mat, umin=None):
    o = bpy.data.objects[nm]; M = o.matrix_world; me = o.data; out = collections.Counter()
    for p in me.polygons:
        if me.materials[p.material_index].name != mat: continue
        zs = [(M @ me.vertices[i].co).z for i in p.vertices]
        out[(round(min(zs), 2), round(max(zs), 2))] += 1
    print("ZB", nm, mat, sorted(out.items())[:14])
zbands("F_Bar_NE", "MAT_SpandrelGlassNavy"); zbands("F_Bar_NE", "MAT_GlassGrey"); zbands("F_Bar_SW", "MAT_GlassGrey")
zbands("F_Bridge_NE", "MAT_GlassDark")
o = bpy.data.objects["F_CanopyColumns"]; M = o.matrix_world
pts = [G(*(M @ v.co).xy) for v in o.data.vertices]
print("COLS u", sorted({round(p[0], 1) for p in pts}), "v", sorted({round(p[1], 1) for p in pts}))
o = bpy.data.objects["F_Bridge_NE"]; M = o.matrix_world; me = o.data
vs = sorted({round(G(*(M @ me.vertices[i].co).xy)[1], 1) for p in me.polygons if me.materials[p.material_index].name == "MAT_GlassDark" for i in p.vertices})
print("BRIDGE glass v", vs)
