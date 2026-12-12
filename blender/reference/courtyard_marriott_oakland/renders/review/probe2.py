# read-only review probe: build COLLIDER in memory, walk the entrance approaches, check base vs DEM (never saves)
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH=math.radians(43.43); C,S=math.cos(TH),math.sin(TH); OX,OY=-776.0,132.0
def W(u,v): return (OX+u*C-v*S, OY+u*S+v*C)
def UV(x,y): x-=OX; y-=OY; return (x*C+y*S, -x*S+y*C)
d=json.load(open(ROOT+"/blender/reference/courtyard_marriott_oakland/ref.json"))["dem"]
def dem(x,y):
    fx=(x-d["x0"])/d["cell"]; fy=(y-d["y0"])/d["cell"]
    i=int(math.floor(fx)); j=int(math.floor(fy)); tx=fx-i; ty=fy-j
    def g(a,b):
        a=min(max(a,0),d["nx"]-1); b=min(max(b,0),d["ny"]-1); return d["z"][b*d["nx"]+a]
    return (g(i,j)*(1-tx)+g(i+1,j)*tx)*(1-ty)+(g(i,j+1)*(1-tx)+g(i+1,j+1)*tx)*ty
coll=bpy.data.collections["COURTYARD_MARRIOTT_OAKLAND"]
built,rep=proxies.build_all(coll,"courtyard_marriott_oakland")
col=[o for o in built if o.name.startswith("COLLIDER")][0]
me=col.data
tree=BVHTree.FromPolygons([col.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_COURTYARD_MARRIOTT_OAKLAND"]["tris"])
def top(x,y,zs):
    h=tree.ray_cast(Vector((x,y,zs)),Vector((0,0,-1)),30)
    return h[0].z if h[0] else None
def ceil(x,y,z):
    h=tree.ray_cast(Vector((x,y,z+0.05)),Vector((0,0,1)),30)
    return h[0].z-z if h[0] else None
def walk(name,pts,step=0.1):
    (u0,v0),(u1,v1)=pts
    L=math.hypot(u1-u0,v1-v0); n=int(L/step)
    x,y=W(u0,v0); z=dem(x,y); out=[]; maxrise=0; blocked=None; minhead=99
    for k in range(n+1):
        u=u0+(u1-u0)*k/n; v=v0+(v1-v0)*k/n; x,y=W(u,v)
        t=top(x,y,z+1.8); g=dem(x,y)
        nz=max(g, t if t is not None else -99)
        if nz-z>0.35:
            blocked=(round(u,2),round(v,2),round(z,2),round(nz,2)); break
        maxrise=max(maxrise,nz-z)
        hc=ceil(x,y,nz)
        if hc is not None: minhead=min(minhead,hc)
        if k%10==0: out.append(f"{u:.1f},{v:.1f}:{nz:.2f}{'c' if t is not None and t>=g else 'g'}")
        z=nz
    print("WALK",name,"maxrise",round(maxrise,3),"blocked",blocked,"end z",round(z,2),"min headroom",round(minhead,2))
    print("   "," ".join(out))
walk("lobby_door",((-8.5,9.6),(-8.5,2.0)))
walk("lobby_door_from_lytton",((-30,3.5),(-8.5,3.5)))
walk("lane_SE",((-35,6.0),(20,6.0)))
walk("lane_NW",((-35,9.2),(20,9.2)))
walk("medical_front",((-24,12.2),(-12,12.2)))
walk("restaurant",((-42,-22),(-28,-22)))
walk("patio_edge_SE",((-42,-45),(-28,-45)))
walk("patio_edge_NW",((-42,-12),(-28,-12)))
walk("ne_side_door",((11.8,6),(11.8,-5)))
walk("slab_SE_door_a",((-7,-66),(-7,-56)))
walk("slab_SE_door_b",((-3.6,-66),(-3.6,-56)))
walk("nepod_SE_steel",((13.5,-66),(13.5,-55)))
walk("nepod_SE_rollup",((9,-66),(9,-55)))
walk("swpod_SE_door",((-21.5,-56),(-21.5,-47)))
walk("wing_W_door",((-38,31),(-27,31)))
walk("upper_grade_to_wing",((-5,13.0),(-5,19)))
walk("slot_SWpod_slab",((-18.1,-60),(-18.1,-5)))
# door rays at sill+1
def hray(nm,u,v,tu,tv,z):
    x,y=W(u,v); tx,ty=W(tu,tv)
    dv=Vector((tx-x,ty-y,0)).normalized()
    h=tree.ray_cast(Vector((x,y,z)),dv,25)
    if h[0] is not None:
        hu,hv=UV(h[0].x,h[0].y); print("RAY",nm,"hit u,v",round(hu,2),round(hv,2),"z",round(h[0].z,2))
    else: print("RAY",nm,"no hit")
hray("lobby",-8.5,6,-8.5,0,12.4)
hray("medical",-24,12.2,-10,12.2,12.4)
hray("restaurant",-40,-22,-25,-22,12.3)
hray("wingW",-38,31,-25,31,15.2)
# base vs DEM: horizontal rays at DEM+0.05 inward through each outer face (render meshes)
deps=bpy.context.evaluated_depsgraph_get()
rv,rp=[],[]
for o in common.model_objects(coll,{"MESH"}):
    if o.hide_render: continue
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+= [o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]; ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
gaps=[]
def face(nm,a,b,fix,axis,out):
    s=a
    while s<=b:
        if axis=="u": u,v=fix+out*0.8,s; tu,tv=fix-out*3,s
        else: u,v=s,fix+out*0.8; tu,tv=s,fix-out*3
        x,y=W(u,v); tx,ty=W(tu,tv); g=dem(x,y)
        dv=Vector((tx-x,ty-y,0)).normalized()
        h=rt.ray_cast(Vector((x,y,g+0.05)),dv,2.6)
        if h[0] is None: gaps.append((nm,round(s,1),round(g,2)))
        s+=1.0
face("slabSE",-16.5,2.5,-58.25,"v",-1)
face("slab_SW_S",-58,-50,-16.85,"u",-1)
face("slab_SW_N",-9.5,2.3,-16.5,"u",-1)
face("slab_NE_N",-0.1,2.3,3.8,"u",1)
face("nepodNE",-57.5,-3.5,16.65,"u",1)
face("nepodSE",3,16.5,-57.75,"v",-1)
face("nepodNW",7,16.5,-3.3,"v",1)
face("swpodSW_canopyzone",-49,-10,-34.2,"u",-1)
face("swpodSE",-29,-19.5,-49.35,"v",-1)
face("wingN",-29,29,45.9,"v",1)
face("wingE",18.5,45.7,29.35,"u",1)
face("wingW",18.5,45.7,-29.15,"u",-1)
face("wingS_W",-29,-14.5,18.25,"v",-1)
face("wingS_E",-0.1,29,18.25,"v",-1)
face("retwallS",-33,33,13.4,"v",-1)
face("retwallN",-33,-14.5,14.8,"v",1)
face("retwallN_E",2,33,14.8,"v",1)
face("linkSW",11,18,-13.3,"u",-1)
print("BASEGAPS",len(gaps),gaps[:60])
for (u,v) in ((-25,16.5),(0,16.5),(20,16.5),(-25,12),(0,12),(20,12),(-8,-61),(9,-61),(-21.5,-52),(-36,-45),(-36,-30),(-36,-12),(-8,6),(-25,6),(10,6),(10,-1),(25,-30),(-35,31),(0,48)):
    x,y=W(u,v); print("DEM",u,v,round(dem(x,y),2))
proxies.remove(built)
