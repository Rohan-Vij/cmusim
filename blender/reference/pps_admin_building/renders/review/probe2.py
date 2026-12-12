# read-only review probe: COLLIDER in memory, entrance walks, door rays, base vs DEM, glass vs grade (never saves)
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d=json.load(open(ROOT+"/blender/reference/pps_admin_building/ref.json"))["dem"]
def dem(x,y):
    fx=(x-d["x0"])/d["cell"]; fy=(y-d["y0"])/d["cell"]
    i=int(math.floor(fx)); j=int(math.floor(fy)); tx=fx-i; ty=fy-j
    def g(a,b):
        a=min(max(a,0),d["nx"]-1); b=min(max(b,0),d["ny"]-1); return d["z"][b*d["nx"]+a]
    return (g(i,j)*(1-tx)+g(i+1,j)*tx)*(1-ty)+(g(i,j+1)*(1-tx)+g(i+1,j+1)*tx)*ty
coll=bpy.data.collections["PPS_ADMIN_BUILDING"]
built,rep=proxies.build_all(coll,"pps_admin_building")
col=[o for o in built if o.name.startswith("COLLIDER")][0]
me=col.data
tree=BVHTree.FromPolygons([col.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_PPS_ADMIN_BUILDING"]["tris"])
# wall frames: (start corner, end corner) of the outer wall face; outward = clockwise normal
WALLS={"S":((-442.92,-81.49),(-413.26,-75.00)),"E":((-413.26,-75.00),(-421.42,10.25)),
       "N":((-421.42,10.25),(-472.89,5.16)),"W":((-472.89,5.16),(-442.92,-81.49))}
def frame(side):
    (ax,ay),(bx,by)=WALLS[side]; L=math.hypot(bx-ax,by-ay); tx,ty=(bx-ax)/L,(by-ay)/L
    return (ax,ay),(tx,ty),(ty,-tx),L
def P(side,s,w):
    (ax,ay),(tx,ty),(nx,ny),L=frame(side); return (ax+tx*s+nx*w, ay+ty*s+ny*w)
def top(x,y,zs):
    h=tree.ray_cast(Vector((x,y,zs)),Vector((0,0,-1)),30)
    return h[0].z if h[0] else None
def walk(name,side,s,w0,w1,step=0.05):
    n=int(abs(w1-w0)/step); x,y=P(side,s,w0); z=dem(x,y); out=[]; maxrise=0; blocked=None
    for k in range(n+1):
        w=w0+(w1-w0)*k/n; x,y=P(side,s,w)
        t=top(x,y,z+1.8); g=dem(x,y); nz=max(g, t if t is not None else -99)
        if nz-z>0.35: blocked=(round(w,2),round(z,2),round(nz,2)); break
        if nz-z>maxrise: maxrise=nz-z
        if k%10==0: out.append(f"{w:.1f}:{nz:.2f}{'c' if t is not None and t>=g else 'g'}")
        z=nz
    print("WALK",name,f"s={s}","maxrise",round(maxrise,3),"blocked",blocked,"end z",round(z,2))
    print("   "," ".join(out))
for ds in (-1.0,-0.5,0,0.5,1.0):
    walk(f"mainW{ds:+}", "W", 45.68+ds, 6.0, -0.6)
for ds in (-1.2,-0.6,0,0.6,1.2):
    walk(f"sideE{ds:+}", "E", 45.65+ds, 6.0, -0.6)
# DEM along the approaches
for side,s in (("W",45.68),("E",45.65)):
    print("DEM",side," ".join(f"w{w}:{dem(*P(side,s,w)):.2f}" for w in (0,0.5,1,1.5,2,2.5,3,4,5,6)))
# door rays: horizontal rays from 3 m out at sill+1.0, toward the wall
for nm,side,s,sill in (("mainW","W",45.68,3.76),("sideE","E",45.65,6.78)):
    (_,_),(tx,ty),(nx,ny),L=frame(side)
    for z in (sill+0.3,sill+1.0,sill+2.0):
        x,y=P(side,s,3.0); h=tree.ray_cast(Vector((x,y,z)),Vector((-nx,-ny,0)),10)
        print("DOOR",nm,"z",round(z,2),"hit w" if h[0] else "no hit", round(3.0-h[3],3) if h[0] else "")
# base vs DEM: horizontal rays at DEM+0.05 from 1.5 m out toward each face (render meshes)
deps=bpy.context.evaluated_depsgraph_get()
rv,rp,rm=[],[],[]
for o in common.model_objects(coll,{"MESH"}):
    if o.hide_render: continue
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+= [o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]
    rm+=[(o.name, o.material_slots[p.material_index].material.name if o.material_slots else "") for p in m.polygons]
    ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
for side in "SENW":
    (_,_),(tx,ty),(nx,ny),L=frame(side); gaps=[]; s=0.5
    while s<L-0.4:
        x,y=P(side,s,1.5); g=dem(*P(side,s,0.0))
        h=rt.ray_cast(Vector((x,y,g+0.05)),Vector((-nx,-ny,0)),2.5)
        if h[0] is None: gaps.append((round(s,1),round(g,2)))
        s+=1.0
    print("BASEGAPS",side,round(L,2),len(gaps),gaps[:30])
# glass and doors vs grade: for each outer side, lowest glass point per 0.5 m along s vs DEM there
for side in "SENW":
    (_,_),(tx,ty),(nx,ny),L=frame(side); low=[]
    s=0.25
    while s<L:
        x,y=P(side,s,0.6); g=dem(*P(side,s,0.3))
        # cast rays at heights from g-1 up to g+2.5 in 0.1 steps; report first glass hit height
        for k in range(-10,26):
            z=g+k*0.1
            h=rt.ray_cast(Vector((x,y,z)),Vector((-nx,-ny,0)),1.2)
            if h[0] is not None and "Glass" in rm[h[2]][1]:
                if k<3: low.append((round(s,2),round(g,2),round(z,2),rm[h[2]][0]))
                break
        s+=0.5
    print("GLASSLOW",side,len(low),low[:30])
# DEM sampling along each side, every 5 m
for side in "SENW":
    L=frame(side)[3]
    print("DEMSIDE",side," ".join(f"{s:.0f}:{dem(*P(side,s,1.0)):.2f}" for s in [i*5 for i in range(int(L/5)+1)]+[L]))
# courtyard DEM
for (x,y) in ((-445,-35),(-440,-55),(-430,-50),(-450,-10),(-438,-62)):
    print("DEMCOURT",(x,y),round(dem(x,y),2), "dsm?")
proxies.remove(built)
