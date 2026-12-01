import json, numpy as np
R=json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/newell_simon/ref.json"))
P=np.array(R['points'],float).reshape(-1,3)
d=R['dsm']; DSM=np.array(d['z'],float).reshape(d['ny'],d['nx']); DEM=np.array(R['dem']['z'],float).reshape(d['ny'],d['nx'])
X0,Y0,C,NX,NY=d['x0'],d['y0'],d['cell'],d['nx'],d['ny']
FP=[tuple(p) for p in R['footprint'][0]]
def grid_max(P, x0,x1,y0,y1,c=1.0):
    nx=int((x1-x0)/c); ny=int((y1-y0)/c)
    g=np.full((ny,nx),np.nan)
    m=(P[:,0]>=x0)&(P[:,0]<x1)&(P[:,1]>=y0)&(P[:,1]<y1)
    q=P[m]; ix=((q[:,0]-x0)/c).astype(int); iy=((q[:,1]-y0)/c).astype(int)
    o=np.lexsort((q[:,2],)); 
    for i,j,z in zip(ix[o],iy[o],q[o,2]): g[j,i]=z
    return g
