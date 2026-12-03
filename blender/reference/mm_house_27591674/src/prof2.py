# Wall-return lines, parapet ring and rooftop items (grid G). Run from repo root after an.py.
import numpy as np, json
SLUG='mm_house_27591674'
A=np.load(f'blender/reference/{SLUG}/src/_uv.npy'); U,V,Z=A.T
def pc(x): return np.round(np.percentile(x,[0,5,25,50,75,95,100]),2) if len(x) else None
# wall returns: below roof (26-33) within narrow bands
W=(U>314.8)&(U<316.2)&(V>-620)&(V<-606.5)&(Z>26)&(Z<33.2); print('W wall u',W.sum(),pc(U[W]),'z',pc(Z[W]))
E=(U>330)&(U<331.5)&(V>-620)&(V<-606.5)&(Z>26)&(Z<33.2); print('E wall u',E.sum(),pc(U[E]),'z',pc(Z[E]))
N=(V>-606.3)&(V<-604.5)&(U>317)&(U<329)&(Z>26)&(Z<33.2); print('N wall v',N.sum(),pc(V[N]),'z',pc(Z[N]))
S=(V>-622)&(V<-620.3)&(U>317)&(U<329)&(Z>26)&(Z<33.2); print('S wall v',S.sum(),pc(V[S]),'z',pc(Z[S]))
# outermost roof-level returns (33.3-34.1)
R=(Z>33.25)&(Z<34.3)&(U>313)&(U<333)&(V>-623)&(V<-603)
for nm,sel,ax in [('W',(V>-619)&(V<-607),U),('E',(V>-619)&(V<-607),U),('N',(U>317)&(U<329),V),('S',(U>317)&(U<329),V)]:
    x=ax[R&sel]
    print('roof',nm,'min/max',np.round(np.percentile(x,[0,0.5,2]),2),np.round(np.percentile(x,[98,99.5,100]),2))
# parapet ring: z of returns within 0.4 m of each edge
for nm,sel in [('Wring',(U<316.2)),('Ering',(U>330.0)),('Nring',(V>-606.2)),('Sring',(V<-620.4))]:
    k=R&sel&(U>314.5)&(U<331.5)&(V>-621.8)&(V<-604.8); print(nm,k.sum(),pc(Z[k]))
# rooftop items: returns > 33.6 inside
I=(U>316.5)&(U<330)&(V>-620.2)&(V<-606.2)&(Z>33.6)&(Z<38)
print('items',I.sum())
import collections
cells=collections.defaultdict(list)
for u,v,z in zip(U[I],V[I],Z[I]): cells[(int(np.floor(u)),int(np.floor(v)))].append(z)
for v in range(-606,-622,-1):
    print('%5d '%v+''.join(('%3d'%round((max(cells[(u,v)])-33)*10)) if (u,v) in cells else '  .' for u in range(315,331)))
print('u cols 315..330')
