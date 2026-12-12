# read-only: first render-mesh hit (object, material, depth) of horizontal rays into each door (never saves)
import bpy, math, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH=math.radians(-19.2); C,S=math.cos(TH),math.sin(TH)
def G(u,v): return (u*C-v*S, u*S+v*C)
def UV(x,y): return (x*C+y*S, -x*S+y*C)
coll=bpy.data.collections["PARK_MANSIONS"]
deps=bpy.context.evaluated_depsgraph_get()
rv,rp,rm=[],[],[]
for o in common.model_objects(coll,{"MESH"}):
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+=[o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]
    rm+=[(o.name, o.material_slots[p.material_index].material.name if o.material_slots else "") for p in m.polygons]
    ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
def ray(nm,u,v,du,dv,z):
    x,y=G(u,v); x2,y2=G(u+du,v+dv); dx,dy=x2-x,y2-y; L=math.hypot(dx,dy)
    h=rt.ray_cast(Vector((x,y,z)),Vector((dx/L,dy/L,0)),10)
    if h[0] is None: print(nm,"z",z,"no hit"); return
    hu,hv=UV(h[0].x,h[0].y); print(nm,f"z {z:.2f} hit ({hu:.3f},{hv:.3f})",rm[h[2]])
for dv in (-1.2,-0.5,0,0.5,1.2,1.8):
    for z in (35.6,36.6,37.6,38.6,40.5,43.5): ray(f"mainE dv{dv:+}",540,-342.05+dv,-1,0,z)
for dv in (-0.6,0,0.6):
    for z in (35.9,36.8,37.8,39.5): ray(f"wdoor dv{dv:+}",515.0,-337.85+dv,1,0,z)
for du in (-1.2,0,1.2):
    for z in (32.3,33.3,34.2): ray(f"garage du{du:+}",522.8+du,-312,0,-1,z)
# floor-1 windows on S middle at the shrub bed and the two-storey windows
for u in (522.91,529.04):
    for z in (36.9,38.0,40.0,42.0,44.0,45.0): ray(f"Smid u{u}",u,-372,0,1,z)
