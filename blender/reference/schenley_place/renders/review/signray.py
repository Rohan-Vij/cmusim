# read-only: what lies in front of / behind the SIGN panels, and the parts of F_NW_Base_Wall proud of v 678.60 (never saves)
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH=math.radians(43.8); C,S=math.cos(TH),math.sin(TH)
def W(u,v): return (u*C-v*S, u*S+v*C)
def UV(x,y): return (x*C+y*S, -x*S+y*C)
deps=bpy.context.evaluated_depsgraph_get()
objs=[o for c in bpy.data.collections if c.name.startswith("SCHENLEY") for o in c.objects if o.type=="MESH" and not o.hide_render]
rv,rp,owner=[],[],[]
for o in objs:
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+=[o.matrix_world@v.co for v in m.vertices]
    for p in m.polygons: rp.append([b+i for i in p.vertices]); owner.append(o.name)
    ev.to_mesh_clear()
t=BVHTree.FromPolygons(rv,rp)
def shoot(nm,u,v,z,du,dv):
    x,y=W(u,v); d=Vector((*W(du,dv),0)).normalized(); o=Vector((x,y,z)); hits=[]
    for _ in range(4):
        h=t.ray_cast(o,d,20)
        if h[0] is None: break
        hits.append((owner[h[2]],tuple(round(a,3) for a in UV(h[0].x,h[0].y)))); o=h[0]+d*0.002
    print(nm,hits)
shoot("SIGN_1 centre",-305.15,684,20.25,0,-1)
shoot("SIGN_2",-300.55,684,18.2,0,-1)
shoot("SIGN_3",-309.75,684,18.2,0,-1)
o=bpy.data.objects["F_NW_Base_Wall"]
proud=[(round(UV(*(o.matrix_world@v.co).xy)[0],2),round((o.matrix_world@v.co).z,2)) for v in o.data.vertices if UV(*(o.matrix_world@v.co).xy)[1]>678.65]
print("proud verts",sorted(set(proud))[:40])
