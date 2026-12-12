# read-only review probe: inventory per object in grid G (never saves)
#   blender -b blender/schenley_place.blend --python blender/reference/schenley_place/renders/review/probe.py
import bpy, math
TH=math.radians(43.8); C,S=math.cos(TH),math.sin(TH)
def uv(x,y): return (x*C+y*S, -x*S+y*C)
for c in bpy.data.collections:
    if not c.name.startswith("SCHENLEY"): continue
    for o in c.objects:
        if o.type!="MESH": print(c.name,o.name,o.type); continue
        ws=[o.matrix_world@v.co for v in o.data.vertices]
        if not ws: print(c.name,o.name,"EMPTY"); continue
        zs=[v.z for v in ws]; us=[uv(v.x,v.y) for v in ws]
        mats=sorted({s.material.name for s in o.material_slots if s.material})
        props={k:o[k] for k in o.keys() if not k.startswith("_")}
        print(f"{c.name[15:]:16s} {o.name:22s} hr={int(o.hide_render)} tris={sum(len(p.vertices)-2 for p in o.data.polygons):5d} u[{min(a for a,b in us):.2f},{max(a for a,b in us):.2f}] v[{min(b for a,b in us):.2f},{max(b for a,b in us):.2f}] z[{min(zs):.2f},{max(zs):.2f}] {mats} {props}")
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, tuple(round(c,3) for c in m.diffuse_color))
