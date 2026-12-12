# read-only review probe: inventory per object (never saves)
import bpy, math
TH=math.radians(43.43); OX,OY=-776.0,132.0
def uv(x,y):
    x-=OX; y-=OY
    return (x*math.cos(TH)+y*math.sin(TH), -x*math.sin(TH)+y*math.cos(TH))
for c in bpy.data.collections:
    if not c.name.startswith("COURTYARD"): continue
    for o in c.objects:
        if o.type!="MESH": continue
        ws=[o.matrix_world@v.co for v in o.data.vertices]
        if not ws: print(c.name,o.name,"EMPTY"); continue
        xs=[v.x for v in ws]; ys=[v.y for v in ws]; zs=[v.z for v in ws]
        us=[uv(v.x,v.y) for v in ws]
        mats=sorted({s.material.name for s in o.material_slots if s.material})
        props={k:o[k] for k in o.keys() if not k.startswith("_")}
        print(f"{c.name:28s} {o.name:24s} hr={int(o.hide_render)} tris={sum(len(p.vertices)-2 for p in o.data.polygons):5d} x[{min(xs):.2f},{max(xs):.2f}] y[{min(ys):.2f},{max(ys):.2f}] z[{min(zs):.2f},{max(zs):.2f}] u[{min(a for a,b in us):.2f},{max(a for a,b in us):.2f}] v[{min(b for a,b in us):.2f},{max(b for a,b in us):.2f}] {mats} {props}")
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, tuple(round(c,3) for c in m.diffuse_color))
