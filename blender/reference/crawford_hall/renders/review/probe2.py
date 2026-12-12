# read-only review probe: build COLLIDER in memory, walk the entrance approaches, check base vs DEM (never saves)
import bpy, math, json, sys
from pathlib import Path
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH=math.radians(43.45); C,S=math.cos(TH),math.sin(TH); OX,OY=-738.0,216.0
def W(u,v): return (OX+u*C-v*S, OY+u*S+v*C)
d=json.load(open(ROOT+"/blender/reference/crawford_hall/ref.json"))["dem"]
def dem(x,y):
    fx=(x-d["x0"])/d["cell"]; fy=(y-d["y0"])/d["cell"]
    i=int(math.floor(fx)); j=int(math.floor(fy)); tx=fx-i; ty=fy-j
    def g(a,b):
        a=min(max(a,0),d["nx"]-1); b=min(max(b,0),d["ny"]-1); return d["z"][b*d["nx"]+a]
    return (g(i,j)*(1-tx)+g(i+1,j)*tx)*(1-ty)+(g(i,j+1)*(1-tx)+g(i+1,j+1)*tx)*ty
coll=bpy.data.collections["CRAWFORD_HALL"]
built,rep=proxies.build_all(coll,"crawford_hall")
col=[o for o in built if o.name.startswith("COLLIDER")][0]
me=col.data
tree=BVHTree.FromPolygons([col.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_CRAWFORD_HALL"]["tris"])
def top(x,y,zs):
    h=tree.ray_cast(Vector((x,y,zs)),Vector((0,0,-1)),30)
    return h[0].z if h[0] else None
def walk(name,pts,step=0.1):
    (u0,v0),(u1,v1)=pts
    L=math.hypot(u1-u0,v1-v0); n=int(L/step)
    x,y=W(u0,v0); z=dem(x,y); out=[]; maxrise=0; blocked=None
    for k in range(n+1):
        u=u0+(u1-u0)*k/n; v=v0+(v1-v0)*k/n; x,y=W(u,v)
        t=top(x,y,z+1.8); g=dem(x,y)
        nz=max(g, t if t is not None else -99)
        if nz-z>0.35:
            blocked=(round(u,2),round(v,2),round(z,2),round(nz,2)); break
        if nz-z>maxrise: maxrise=nz-z
        if k%5==0: out.append(f"{u:.1f},{v:.1f}:{nz:.2f}{'c' if t is not None and t>=g else 'g'}")
        z=nz
    print("WALK",name,"maxrise",round(maxrise,3),"blocked",blocked,"end z",round(z,2))
    print("   "," ".join(out))
walk("stairA",((-23.1,-20),(-23.1,-8.3)))
walk("stairB",((-20.2,-20),(-20.2,-8.3)))
walk("stairMidLane",((-22.6,-20),(-22.6,-8.3)))
walk("rampUp",((8,-10.2),(-20,-10.2)))
walk("rampUpNearWall",((8,-9.4),(-20,-9.4)))
walk("landing_to_doorB",((-15,-10.3),(-19.9,-10.3)))
walk("neStoop",((37,-1.55),(29.0,-1.55)))
walk("neStoopNW",((37,-1.0),(29.0,-1.0)))
walk("tennysonToSW",((-40,-3),(-31,-3)))
walk("court_to_planter",((-5,-18),(-5,-8.5)))
# door check: horizontal ray at sill+1 into the doors
for nm,(u,v) in (("doorA",(-23.1,-12)),("doorB",(-19.9,-12)),("neDoor",(34,-1.55))):
    x,y=W(u,v); z=16.0+1.0
    dirv=Vector(W(u,v+5) if nm!="neDoor" else W(u-5,v))-Vector((x,y)) if False else None
    tu,tv=((u,v+5) if nm!="neDoor" else (u-5,v)); tx,ty=W(tu,tv)
    dv=Vector((tx-x,ty-y,0)).normalized()
    h=tree.ray_cast(Vector((x,y,z)),dv,20)
    if h[0] is not None:
        hx,hy=h[0].x-OX,h[0].y-OY
        print("DOOR",nm,"collider hit at u,v",round(hx*C+hy*S,2),round(-hx*S+hy*C,2),"z",round(h[0].z,2))
    else: print("DOOR",nm,"no hit")
# base vs DEM: horizontal rays at DEM+0.05 toward each face (render meshes)
deps=bpy.context.evaluated_depsgraph_get()
rv,rp=[],[]
for o in common.model_objects(coll,{"MESH"}):
    if o.hide_render: continue
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+= [o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]; ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
gaps=[]
def face(nm,ua,ub,vout,dirn):
    u=ua
    while u<=ub:
        if dirn in "NS": x,y=W(u,vout)
        else: x,y=W(vout,u)
        g=dem(x,y)
        if dirn=="N": tx,ty=W(u,vout-3)
        elif dirn=="S": tx,ty=W(u,vout+3)
        elif dirn=="E": tx,ty=W(vout-3,u)
        else: tx,ty=W(vout+3,u)
        dv=Vector((tx-x,ty-y,0)).normalized()
        h=rt.ray_cast(Vector((x,y,g+0.05)),dv,2.5)
        if h[0] is None: gaps.append((nm,round(u,1),round(g,2)))
        u+=1.0
face("NW",-31,30,10.6,"N"); face("SE",-31,14,-9.6,"S"); face("NE",-8.5,9.5,30.6,"E"); face("SW",-8.5,9.5,-32.0,"W")
face("linkNE",-15.5,-9.2,29.8,"E")
print("BASEGAPS",len(gaps),gaps[:40])
# DEM profile along the SE ground, at planter and stair foot
for u in (-30,-26,-24,-22,-20,-18,-14,-10,-5,0,2.5,4.4,8,12):
    print("DEMSE u",u," ".join(f"v{v}:{dem(*W(u,v)):.2f}" for v in (-9.5,-10.2,-11.9,-13,-14,-16.2,-17,-18)))
proxies.remove(built)
