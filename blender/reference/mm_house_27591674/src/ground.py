# Bare-earth (DEM) ring round the walls and low returns in the N entry zone (grid G). Run from repo root after an.py.
import json, math, numpy as np
SLUG='mm_house_27591674'; TH=29.0
c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
d=json.load(open(f'blender/reference/{SLUG}/ref.json')); dem=d['dem']
NX,NY,X0,Y0,C=dem['nx'],dem['ny'],dem['x0'],dem['y0'],dem['cell']; DZ=np.array(dem['z'])
def G(u,v): return (u*c-v*s, u*s+v*c)
def demat(u,v):
    x,y=G(u,v); i=min(max(int((x-X0)/C),0),NX-1); j=min(max(int((y-Y0)/C),0),NY-1); return DZ[j*NX+i]
U0,U1,V0,V1=315.6,330.76,-621.0,-605.32
for nm,pts in [('N (v=V1+off)',[(u,V1) for u in np.arange(U0,U1+.1,1.5)]),('S',[(u,V0) for u in np.arange(U0,U1+.1,1.5)]),
               ('W',[(U0,v) for v in np.arange(V0,V1+.1,1.5)]),('E',[(U1,v) for v in np.arange(V0,V1+.1,1.5)])]:
    for off in (1.0,2.5,5.0):
        row=[]
        for u,v in pts:
            du=-off if nm=='W' else off if nm=='E' else 0; dv=off if nm.startswith('N') else -off if nm=='S' else 0
            row.append(demat(u+du,v+dv))
        print(nm,'off',off,' '.join('%.2f'%z for z in row))
A=np.load(f'blender/reference/{SLUG}/src/_uv.npy'); U,V,Z=A.T
k=(U>314)&(U<332)&(V>-605.2)&(V<-598)&(Z<33)
print('N zone returns',k.sum())
for u,v,z in sorted(zip(U[k],V[k],Z[k]),key=lambda t:(round(t[1]),t[0]))[:80]: print('  %.2f %.2f %.2f'%(u,v,z))
