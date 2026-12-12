# read-only review probe: build COLLIDER in memory, walk the entrance approaches, check base vs DEM (never saves)
#   blender -b blender/schenley_place.blend --python blender/reference/schenley_place/renders/review/walk.py
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH=math.radians(43.8); C,S=math.cos(TH),math.sin(TH)
def W(u,v): return (u*C-v*S, u*S+v*C)
def UV(x,y): return (x*C+y*S, -x*S+y*C)
d=json.load(open(ROOT+"/blender/reference/schenley_place/ref.json"))["dem"]
def dem(x,y):
    fx=(x-d["x0"])/d["cell"]; fy=(y-d["y0"])/d["cell"]
    i=int(math.floor(fx)); j=int(math.floor(fy)); tx=fx-i; ty=fy-j
    def g(a,b):
        a=min(max(a,0),d["nx"]-1); b=min(max(b,0),d["ny"]-1); return d["z"][b*d["nx"]+a]
    return (g(i,j)*(1-tx)+g(i+1,j)*tx)*(1-ty)+(g(i,j+1)*(1-tx)+g(i+1,j+1)*tx)*ty
coll=bpy.data.collections["SCHENLEY_PLACE"]
built,rep=proxies.build_all(coll,"schenley_place")
col=[o for o in built if o.name.startswith("COLLIDER")][0]
me=col.data
tree=BVHTree.FromPolygons([col.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_SCHENLEY_PLACE"]["tris"])
def top(x,y,zs):
    h=tree.ray_cast(Vector((x,y,zs)),Vector((0,0,-1)),30)
    return h[0].z if h[0] else None
def walk(name,a,b,step=0.1):
    (u0,v0),(u1,v1)=a,b
    L=math.hypot(u1-u0,v1-v0); n=int(L/step)
    x,y=W(u0,v0); z=dem(x,y); out=[]; maxrise=0; blocked=None
    for k in range(n+1):
        u=u0+(u1-u0)*k/n; v=v0+(v1-v0)*k/n; x,y=W(u,v)
        t=top(x,y,z+1.8); g=dem(x,y)
        nz=max(g, t if t is not None else -99)
        if nz-z>0.35:
            blocked=(round(u,2),round(v,2),round(z,2),round(nz,2)); break
        # horizontal block at knee/chest
        dv=Vector((*W(u1-u0,v1-v0),0)).normalized()
        hb=[tree.ray_cast(Vector((x,y,nz+hz)),dv,0.15) for hz in (0.4,1.0,1.7)]
        if any(h[0] is not None for h in hb):
            hh=[h for h in hb if h[0] is not None][0]
            blocked=("wall",round(u,2),round(v,2),round(nz,2),UV(hh[0].x,hh[0].y)); break
        if nz-z>maxrise: maxrise=nz-z
        if k%10==0: out.append(f"{u:.1f},{v:.1f}:{nz:.2f}{'c' if t is not None and t>=g else 'g'}")
        z=nz
    print("WALK",name,"maxrise",round(maxrise,3),"blocked",blocked,"end z",round(z,2))
    print("   "," ".join(out))
# main entrance: axis u -305.15, sidewalk ~v 686
walk("main_axis",(-305.15,688),(-305.15,676.0))
walk("main_left",(-307.6,688),(-307.6,676.0))
walk("main_right",(-302.4,688),(-302.4,676.0))
walk("main_diag_from_E",(-296,686),(-304,677.5))
walk("main_diag_from_W",(-315,686),(-306,677.5))
# garage / service door on Ruskin (SW face u -325.8)
for nm,(x,y) in (("garageNW",(-677.91,236.21)),("garageSE",(-675.42,233.61)),("service",(-680.13,238.52)),("louvre",(-673.03,231.12))):
    u,v=UV(x,y); print("ENT",nm,"u,v",round(u,2),round(v,2),"dem",round(dem(x,y),2))
    walk(nm,(u-6,v),(u+1.0,v))
# horizontal scan along the SW face at z = dem+0.8 to list what the collider hits
print("SW scan (v: hit u)")
v=630.0
row=[]
while v<=680:
    x,y=W(-330,v); z=dem(*W(-326.3,v))+0.8
    h=tree.ray_cast(Vector((x,y,z)),Vector((*W(1,0),0)).normalized(),10)
    row.append(f"{v:.1f}:{(UV(h[0].x,h[0].y)[0] if h[0] else float('nan')):.2f}")
    v+=0.5
print(" ".join(row))
print("NW scan (u: hit v) at dem+1.0")
u=-327; row=[]
while u<=-283:
    x,y=W(u,684); z=dem(*W(u,679))+1.0
    h=tree.ray_cast(Vector((x,y,z)),Vector((*W(0,-1),0)).normalized(),12)
    row.append(f"{u:.1f}:{(UV(h[0].x,h[0].y)[1] if h[0] else float('nan')):.2f}")
    u+=0.5
print(" ".join(row))
# render mesh BVH for base-vs-DEM gaps
deps=bpy.context.evaluated_depsgraph_get()
rv,rp=[],[]
for o in common.model_objects(coll,{"MESH"}):
    if o.hide_render: continue
    ev=o.evaluated_get(deps); m=ev.to_mesh(); b=len(rv)
    rv+= [o.matrix_world@v.co for v in m.vertices]; rp+=[[b+i for i in p.vertices] for p in m.polygons]; ev.to_mesh_clear()
rt=BVHTree.FromPolygons(rv,rp)
gaps=[]
def face(nm,a0,a1,line,dirn,dz=0.05):
    a=a0
    while a<=a1:
        if dirn in "NS": u,v=a,line+(1.0 if dirn=="N" else -1.0); tu,tv=a,line
        else: u,v=line+(1.0 if dirn=="E" else -1.0),a; tu,tv=line,a
        x,y=W(u,v); tx,ty=W(tu,tv); g=dem(tx,ty)
        dv=Vector((tx-x,ty-y,0)).normalized()
        h=rt.ray_cast(Vector((x,y,g+dz)),dv,2.5)
        if h[0] is None: gaps.append((nm,round(a,1),round(g,2)))
        a+=1.0
face("NWbase",-323.5,-287,678.6,"N"); face("SE",-325.5,-284.5,630.85,"S")
face("NE",631,678,-284.2,"E"); face("SW",631,678,-325.8,"W")
print("BASEGAPS",len(gaps),gaps[:60])
# lowest wall z vs dem along each face
for nm,line,dirn,rng in (("SW",-325.8,"W",(631,678.5)),("NE",-284.2,"E",(631,678.5)),("SE",630.85,"S",(-325.5,-284.5)),("NW",678.6,"N",(-325.5,-284.5))):
    a=rng[0]; s=[]
    while a<=rng[1]:
        if dirn in "NS": x,y=W(a,line)
        else: x,y=W(line,a)
        s.append(f"{a:.0f}:{dem(x,y):.2f}"); a+=3
    print("DEM",nm," ".join(s))
proxies.remove(built)
