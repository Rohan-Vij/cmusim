from grid import *
import spec
Q=Puv()
zm=spec.roof(Q[:,0],Q[:,1])
inb=(Q[:,0]>3)&(Q[:,0]<73)&(Q[:,1]>-203)&(Q[:,1]<-150)
h=Q[:,2]-zm
sel=inb&(h>1.0)&~np.isnan(zm)
q=Q[sel]; hh=h[sel]
# grid cluster at 0.5 m
cells={}
for (u,v,z),d in zip(q,hh):
    k=(int(np.floor(u/0.5)),int(np.floor(v/0.5))); cells.setdefault(k,[]).append((u,v,z,d))
# connected components
seen=set(); comps=[]
for k in cells:
    if k in seen: continue
    st=[k]; comp=[]; seen.add(k)
    while st:
        c=st.pop(); comp.append(c)
        for di in (-1,0,1):
            for dj in (-1,0,1):
                n=(c[0]+di,c[1]+dj)
                if n in cells and n not in seen: seen.add(n); st.append(n)
    pts=np.array([p for c in comp for p in cells[c]])
    if len(pts)>=8: comps.append(pts)
for p in sorted(comps,key=lambda p:p[:,0].mean()):
    print('u %.1f..%.1f v %.1f..%.1f  n %3d ztop %.2f  above %.2f  base(model) %.2f'%(p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max(),len(p),np.percentile(p[:,2],95),np.percentile(p[:,3],95), np.median(p[:,2]-p[:,3])))
