# read-only: list faces near given points (never saves)
import bpy
from mathutils import Vector
deps=bpy.context.evaluated_depsgraph_get()
PTS=[Vector((-417.21,-75.66,16.86)),Vector((-417.48,-75.73,16.17)),Vector((-459.56,-7.79,8.8)),Vector((-438.44,-80.51,17.09)),Vector((-417.38,-31.39,9.68))]
for c in bpy.data.collections:
    if not c.name.startswith("PPS"): continue
    for o in c.objects:
        if o.type!="MESH": continue
        ev=o.evaluated_get(deps); m=ev.to_mesh(); mw=o.matrix_world
        for p in m.polygons:
            cc=mw@p.center
            for i,P in enumerate(PTS):
                if (cc-P).length<0.45:
                    n=(mw.to_3x3()@p.normal).normalized()
                    print(i,o.name[-16:],o.material_slots[p.material_index].material.name,"c",tuple(round(a,3) for a in cc),"n",tuple(round(a,2) for a in n),"d",round(n.dot(cc),4),"area",round(p.area,3))
        ev.to_mesh_clear()
