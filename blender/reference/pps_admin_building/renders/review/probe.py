# read-only review probe: inventory per object (never saves)
import bpy, math
TH=math.radians(5.5); OX,OY=-445.0,-35.0
def uv(x,y):
    x-=OX; y-=OY
    return (x*math.cos(TH)+y*math.sin(TH), -x*math.sin(TH)+y*math.cos(TH))
for c in bpy.data.collections:
    if not c.name.startswith("PPS"): continue
    print("COLL", c.name, {k:c[k] for k in c.keys() if not k.startswith("_")})
    for o in c.objects:
        if o.type!="MESH": print(c.name,o.name,o.type); continue
        ws=[o.matrix_world@v.co for v in o.data.vertices]
        if not ws: print(c.name,o.name,"EMPTY"); continue
        xs=[v.x for v in ws]; ys=[v.y for v in ws]; zs=[v.z for v in ws]
        mats=sorted({s.material.name for s in o.material_slots if s.material})
        props={k:o[k] for k in o.keys() if not k.startswith("_")}
        print(f"{c.name:34s} {o.name:28s} hr={int(o.hide_render)} tris={sum(len(p.vertices)-2 for p in o.data.polygons):6d} x[{min(xs):.2f},{max(xs):.2f}] y[{min(ys):.2f},{max(ys):.2f}] z[{min(zs):.2f},{max(zs):.2f}] {mats} {props}")
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, tuple(round(c,3) for c in m.diffuse_color))
