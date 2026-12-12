# read-only: coplanar overlapping faces between different objects (z-fight candidates), flipped normals (never saves)
import bpy, math
from collections import defaultdict
deps=bpy.context.evaluated_depsgraph_get()
faces=[]
for c in bpy.data.collections:
    if not c.name.startswith("CRAWFORD"): continue
    for o in c.objects:
        if o.type!="MESH" or o.hide_render: continue
        ev=o.evaluated_get(deps); m=ev.to_mesh(); mw=o.matrix_world
        for p in m.polygons:
            vs=[mw@m.vertices[i].co for i in p.vertices]
            n=(mw.to_3x3()@p.normal).normalized()
            if p.area<1e-4: continue
            d=n.dot(vs[0])
            mn=[min(v[k] for v in vs) for k in range(3)]; mx=[max(v[k] for v in vs) for k in range(3)]
            mat=o.material_slots[p.material_index].material.name if o.material_slots else ""
            faces.append((o.name,tuple(round(x,2) for x in n),round(d,2),mn,mx,p.area,mat))
        ev.to_mesh_clear()
b=defaultdict(list)
for f in faces: b[(f[1],f[2])].append(f)
hits=defaultdict(float)
for k,L in b.items():
    if len(L)<2: continue
    for i in range(len(L)):
        for j in range(i+1,len(L)):
            a,c=L[i],L[j]
            if a[0]==c[0] and a[6]==c[6]: continue
            ov=1.0; dims=0
            for q in range(3):
                lo=max(a[3][q],c[3][q]); hi=min(a[4][q],c[4][q])
                if hi<lo-1e-4: ov=0; break
                if hi-lo>1e-3: ov*=hi-lo; dims+=1
            if ov>0 and dims>=2 and ov>0.01:
                hits[(a[0],a[6],c[0],c[6],k[0])]+=ov
for k,v in sorted(hits.items(),key=lambda kv:-kv[1])[:30]:
    print("ZF",k,round(v,2))
print("ZFTOTAL",len(hits))
