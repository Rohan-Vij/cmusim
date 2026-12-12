# read-only review probe: inventory per object in grid G (never saves)
import bpy, math
TH=math.radians(-19.2); c,s=math.cos(TH),math.sin(TH)
def uv(x,y): return (x*c+y*s, -x*s+y*c)
for col in bpy.data.collections:
    if not col.name.startswith("PARK"): continue
    for o in col.objects:
        if o.type!="MESH": print(col.name,o.name,o.type); continue
        ws=[o.matrix_world@v.co for v in o.data.vertices]
        if not ws: print(col.name,o.name,"EMPTY"); continue
        us=[uv(v.x,v.y) for v in ws]
        mats=sorted({sl.material.name for sl in o.material_slots if sl.material})
        props={k:o[k] for k in o.keys() if not k.startswith("_")}
        print(f"{col.name:34s} {o.name:24s} hr={int(o.hide_render)} tris={sum(len(p.vertices)-2 for p in o.data.polygons):6d} u[{min(a for a,b in us):.2f},{max(a for a,b in us):.2f}] v[{min(b for a,b in us):.2f},{max(b for a,b in us):.2f}] z[{min(v.z for v in ws):.2f},{max(v.z for v in ws):.2f}] {mats} {props}")
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, tuple(round(x,3) for x in m.diffuse_color), "cull", m.use_backface_culling)
