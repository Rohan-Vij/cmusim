"""Read-only probe of the cross-material coplanar pairs in audit.txt (never saves).
    blender -b blender/alumni_house.blend --python blender/reference/alumni_house/renders/review/coplanar_probe.py
"""
import bpy, math
from mathutils import Vector
TH = math.radians(-11.76); C, S = math.cos(TH), math.sin(TH)
def G(p): return (round(p.x * C + p.y * S, 2), round(-p.x * S + p.y * C, 2), round(p.z, 2))
def faces(oname, mat=None):
    o = bpy.data.objects[oname]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if mat and mn != mat: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        n = (R @ p.normal).normalized()
        yield mn, n, n.dot(pts[0]), pts, p.area
def pairs(a, ma, b, mb, tol=0.004):
    A = list(faces(a, ma)); B = list(faces(b, mb))
    for fa in A:
        for fb in B:
            if fa[1].dot(fb[1]) > 0.999 and abs(fa[2] - fb[2]) < tol:
                ga = [G(p) for p in fa[3]]; gb = [G(p) for p in fb[3]]
                bb = lambda g: (min(x[0] for x in g), max(x[0] for x in g), min(x[1] for x in g), max(x[1] for x in g), min(x[2] for x in g), max(x[2] for x in g))
                print("PAIR", a, ma, b, mb, "n", tuple(round(c, 2) for c in fa[1]), "A", bb(ga), round(fa[4], 3), "B", bb(gb), round(fb[4], 3))
pairs("M_Roof_Wing_E", None, "F_Roof_detail", "MAT_WhitePanel")
pairs("M_Roof_Main_S_Upper", None, "F_Roof_detail", "MAT_WhitePanel")
pairs("M_Roof_Main_N_Lower", None, "F_Roof_detail", "MAT_WhitePanel")
pairs("F_Roof_detail", "MAT_CastStone", "F_Roof_detail", "MAT_RoofShingle", 0.006)
pairs("F_S_skin", "MAT_BuffBrick", "F_Porch_porch", "MAT_CastStone")
pairs("F_N_skin", "MAT_BuffBrick", "F_N_stair", "MAT_PaintRed")
pairs("F_N_skin", "MAT_BuffBrick", "F_N_skin", "MAT_CastStone")
