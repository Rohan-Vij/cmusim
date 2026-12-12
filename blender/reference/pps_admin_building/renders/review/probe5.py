# read-only: what does a horizontal ray hit at given wall frame points (never saves)
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
WALLS={"S":((-442.92,-81.49),(-413.26,-75.00)),"E":((-413.26,-75.00),(-421.42,10.25)),
       "N":((-421.42,10.25),(-472.89,5.16)),"W":((-472.89,5.16),(-442.92,-81.49))}
def fr(side):
    (ax,ay),(bx,by)=WALLS[side]; L=math.hypot(bx-ax,by-ay); tx,ty=(bx-ax)/L,(by-ay)/L; return ax,ay,tx,ty,ty,-tx
deps=bpy.context.evaluated_depsgraph_get()
rv,rp,rm=[],[],[]
for c in bpy.data.collections:
    if not c.name.startswith("PPS"): continue
    for o in c.objects:
        if o.type!="MESH" or o.hide_render: continue
        ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
        rv+=[o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]
        rm+=[(o.name,o.material_slots[p.material_index].material.name, tuple(round(a,2) for a in (o.matrix_world.to_3x3()@p.normal).normalized())) for p in m.polygons]
        ev.to_mesh_clear()
t=BVHTree.FromPolygons(rv,rp)
import sys
pts=[("W",s+0.3,z) for s in (20.8,26.1,31.4,36.7,54.7,60.0,65.3) for z in (8.8,5.4)]+[("S",s+0.3,z) for s in (4.0,9.6,26.4) for z in (8.8,5.4,16.4,12.8)]+[("E",s+0.3,z) for s in (4.0,10.2,81.6) for z in (8.8,5.4)]
for side,s,z in pts:
    ax,ay,tx,ty,nx,ny=fr(side); x,y=ax+tx*s+nx*2,ay+ty*s+ny*2
    o=Vector((x,y,z)); hits=[]
    for k in range(4):
        h=t.ray_cast(o,Vector((-nx,-ny,0)),3)
        if h[0] is None: break
        hits.append((rm[h[2]][0][-14:],rm[h[2]][1],rm[h[2]][2],round(2-((h[0]-Vector((x,y,z))).length),3)))
        o=h[0]+Vector((-nx,-ny,0))*0.002
    print(side,s,z,hits)
