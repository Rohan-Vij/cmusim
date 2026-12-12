# read-only review probe: COLLIDER in memory, entrance walks, door rays, base vs DEM, glass vs grade (never saves)
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d=json.load(open(ROOT+"/blender/reference/park_mansions/ref.json"))["dem"]
TH=math.radians(-19.2); C,S=math.cos(TH),math.sin(TH)
def G(u,v): return (u*C-v*S, u*S+v*C)
def dem(x,y):
    fx=(x-d["x0"])/d["cell"]; fy=(y-d["y0"])/d["cell"]
    i=int(math.floor(fx)); j=int(math.floor(fy)); tx=fx-i; ty=fy-j
    def g(a,b):
        a=min(max(a,0),d["nx"]-1); b=min(max(b,0),d["ny"]-1); return d["z"][b*d["nx"]+a]
    return (g(i,j)*(1-tx)+g(i+1,j)*tx)*(1-ty)+(g(i,j+1)*(1-tx)+g(i+1,j+1)*tx)*ty
def demuv(u,v): return dem(*G(u,v))
coll=bpy.data.collections["PARK_MANSIONS"]
built,rep=proxies.build_all(coll,"park_mansions")
col=[o for o in built if o.name.startswith("COLLIDER")][0]
me=col.data
tree=BVHTree.FromPolygons([col.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_PARK_MANSIONS"]["tris"])
def top(u,v,zs):
    x,y=G(u,v); h=tree.ray_cast(Vector((x,y,zs)),Vector((0,0,-1)),30)
    return h[0].z if h[0] else None
def walk(name,p0,p1,step=0.05,start_z=None):
    L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]); n=int(L/step)
    z=start_z if start_z is not None else demuv(*p0); out=[]; maxrise=0; blocked=None; maxdrop=0
    for k in range(n+1):
        t=k/n; u=p0[0]+(p1[0]-p0[0])*t; v=p0[1]+(p1[1]-p0[1])*t
        tz=top(u,v,z+1.8); g=demuv(u,v); nz=max(g, tz if tz is not None else -99)
        if nz-z>0.35: blocked=(round(u,2),round(v,2),round(z,2),round(nz,2)); break
        maxrise=max(maxrise,nz-z); maxdrop=max(maxdrop,z-nz)
        if k%10==0: out.append(f"{u:.1f},{v:.1f}:{nz:.2f}{'c' if tz is not None and tz>=g else 'g'}")
        z=nz
    print("WALK",name,"maxrise",round(maxrise,3),"maxdrop",round(maxdrop,3),"blocked",blocked,"end z",round(z,2))
    print("   "," ".join(out))
# main E door: centre v -342.05, wall u 535.40; walk from the drive (u 542) west
for dv in (-0.8,-0.4,0,0.4,0.8):
    walk(f"mainE{dv:+}",(542.0,-342.05+dv),(534.6,-342.05+dv))
print("DEM E drive", " ".join(f"u{u}:{demuv(u,-342.05):.2f}" for u in (535.0,535.5,536,537,537.4,538,539,540,542,545)))
# W terrace door: v -337.85, vestibule face u 516.75 (outward -u); start on the terrace top
for dv in (-0.4,0,0.4):
    walk(f"wdoor{dv:+}",(514.8,-337.85+dv),(517.5,-337.85+dv),start_z=35.35)
# garage door: u 522.8, wall v -315.98 (outward +v)
for du in (-1.0,0,1.0):
    walk(f"garage{du:+}",(522.8+du,-309.0),(522.8+du,-316.6))
print("DEM N ramp", " ".join(f"v{v}:{demuv(522.8,v):.2f}" for v in (-316.5,-316,-315.5,-315,-314,-313,-311,-309,-306)))
# W terrace edges: check the drop off the E edge of the terrace into the recess, and DEM there
print("DEM W recess", " ".join(f"({u},{v}):{demuv(u,v):.2f}" for u,v in ((518,-341),(518,-344),(517.5,-345),(515,-345),(513,-340),(513,-335))))
for v in (-342.5,-341.0,-339.5):
    walk(f"terraceEedge v{v}",(515.5,v),(518.5,v),start_z=35.35)
walk("terraceS edge",(515.5,-340.0),(515.5,-345.0),start_z=35.35)
walk("terraceW edge",(515.5,-337.0),(512.5,-337.0),start_z=35.35)
# door rays: horizontal rays at sill+0.3/1.0/2.0 toward the door
def ray(nm,u,v,du,dv,z):
    x,y=G(u,v); x2,y2=G(u+du,v+dv); dx,dy=x2-x,y2-y; L=math.hypot(dx,dy)
    h=tree.ray_cast(Vector((x,y,z)),Vector((dx/L,dy/L,0)),10)
    if h[0] is None: print("RAY",nm,"z",z,"no hit"); return
    from math import cos
    hu=h[0].x*C+h[0].y*S; hv=-h[0].x*S+h[0].y*C
    print("RAY",nm,"z",round(z,2),"hit u,v",round(hu,3),round(hv,3))
for z in (35.65,36.35,37.35): ray("mainE",540.0,-342.05,-1,0,z)
for z in (36.0,36.7,37.7): ray("wdoor",515.0,-337.85,1,0,z)
for z in (32.3,33.0,34.0): ray("garage",522.8,-312.0,0,-1,z)
# base vs DEM and glass vs grade with render meshes
deps=bpy.context.evaluated_depsgraph_get()
rv,rp,rm=[],[],[]
for o in common.model_objects(coll,{"MESH"}):
    if o.hide_render: continue
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+=[o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]
    rm+=[(o.name, o.material_slots[p.material_index].material.name if o.material_slots else "") for p in m.polygons]
    ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
OUTLINE = [
    (514.70, -367.40), (519.85, -367.40), (519.85, -366.02), (532.10, -366.02), (532.10, -367.30),
    (537.38, -367.30), (537.38, -356.60), (536.30, -356.60), (536.30, -352.10), (533.03, -352.10),
    (533.03, -330.10), (536.00, -330.10), (536.00, -325.60), (536.90, -325.60), (536.90, -314.72),
    (531.70, -314.72), (531.70, -315.98), (519.40, -315.98), (519.40, -314.85), (514.28, -314.85),
    (514.28, -330.20), (516.75, -330.20), (516.75, -336.10), (519.65, -336.10), (519.65, -346.30),
    (516.80, -346.30), (516.80, -352.15), (514.70, -352.15)]
for e in range(len(OUTLINE)):
    a=OUTLINE[e]; b=OUTLINE[(e+1)%len(OUTLINE)]
    L=math.hypot(b[0]-a[0],b[1]-a[1]); du,dv=(b[0]-a[0])/L,(b[1]-a[1])/L; nu,nv=dv,-du
    gaps=[]; low=[]; s=0.3
    while s<L-0.25:
        u,v=a[0]+du*s,a[1]+dv*s
        g=demuv(u+nu*0.3,v+nv*0.3)
        x,y=G(u+nu*1.5,v+nv*1.5); x2,y2=G(u,v); dx,dy=x2-x,y2-y; LL=math.hypot(dx,dy)
        h=rt.ray_cast(Vector((x,y,g+0.05)),Vector((dx/LL,dy/LL,0)),2.5)
        if h[0] is None: gaps.append((round(s,1),round(g,2)))
        for k in range(-5,4):
            z=g+k*0.1
            h=rt.ray_cast(Vector((x,y,z)),Vector((dx/LL,dy/LL,0)),2.5)
            if h[0] is not None and "Glass" in rm[h[2]][1]:
                low.append((round(s,1),round(g,2),round(z,2),rm[h[2]][0])); break
        s+=0.5
    print(f"EDGE {e:2d} L={L:5.2f} gmin={min(demuv(a[0]+du*t+nu,a[1]+dv*t+nv) for t in [L*i/8 for i in range(9)]):.2f} gmax={max(demuv(a[0]+du*t+nu,a[1]+dv*t+nv) for t in [L*i/8 for i in range(9)]):.2f} BASEGAPS {len(gaps)} {gaps[:8]} GLASSLOW {len(low)} {low[:6]}")
proxies.remove(built)
