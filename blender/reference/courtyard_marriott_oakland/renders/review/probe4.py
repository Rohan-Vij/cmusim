# read-only: precise coplanar overlap (z-fight) between faces of different objects/materials (never saves)
import bpy, math
from collections import defaultdict
from mathutils import Vector
deps=bpy.context.evaluated_depsgraph_get()
faces=[]
for c in bpy.data.collections:
    if not c.name.startswith("COURTYARD"): continue
    for o in c.objects:
        if o.type!="MESH" or o.hide_render: continue
        ev=o.evaluated_get(deps); m=ev.to_mesh(); mw=o.matrix_world; R=mw.to_3x3()
        for p in m.polygons:
            if p.area<1e-3: continue
            vs=[mw@m.vertices[i].co for i in p.vertices]
            n=(R@p.normal).normalized()
            mat=o.material_slots[p.material_index].material.name if o.material_slots else ""
            faces.append((o.name,mat,n,n.dot(vs[0]),vs))
        ev.to_mesh_clear()
def basis(n):
    a=Vector((1,0,0)) if abs(n.x)<0.9 else Vector((0,1,0))
    u=n.cross(a).normalized(); return u,n.cross(u)
def inside(pt,poly2):
    # winding for convex/concave via crossing
    x,y=pt; c=False; n=len(poly2)
    for i in range(n):
        x1,y1=poly2[i]; x2,y2=poly2[(i+1)%n]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1+1e-12)+x1: c=not c
    return c
b=defaultdict(list)
for f in faces:
    key=(round(f[2].x,2),round(f[2].y,2),round(f[2].z,2),round(f[3]/0.004))
    b[key].append(f)
hits=defaultdict(float)
for k,L in b.items():
    if len(L)<2: continue
    n=L[0][2]; U,V=basis(n)
    P=[[(v.dot(U),v.dot(V)) for v in f[4]] for f in L]
    for i in range(len(L)):
        a=L[i]
        # sample points of a (fan triangulation)
        pa=P[i]; samples=[]
        for t in range(1,len(pa)-1):
            A,B,C=pa[0],pa[t],pa[t+1]
            for s1,s2 in ((1/3,1/3),(0.6,0.2),(0.2,0.6),(0.2,0.2)):
                samples.append((A[0]+(B[0]-A[0])*s1+(C[0]-A[0])*s2, A[1]+(B[1]-A[1])*s1+(C[1]-A[1])*s2))
        for j in range(len(L)):
            if i==j: continue
            c=L[j]
            if a[0]==c[0] and a[1]==c[1]: continue
            if any(inside(s,P[j]) for s in samples):
                key2=tuple(sorted([(a[0],a[1]),(c[0],c[1])]))
                cx=sum(v for v in a[4])/len(a[4]) if False else sum((v for v in a[4]),Vector())/len(a[4])
                hits[key2+((round(n.x,2),round(n.y,2),round(n.z,2)),)]+=1
                if hits[key2+((round(n.x,2),round(n.y,2),round(n.z,2)),)]<=2: print("EX",key2,tuple(round(x,2) for x in cx))
for k,v in sorted(hits.items(),key=lambda kv:-kv[1]): print("ZF",k,v)
