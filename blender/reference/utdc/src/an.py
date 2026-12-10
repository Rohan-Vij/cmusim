import numpy as np, math, sys
P=np.load(r'C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/utdc/src/_pts.npy'); TH=5.49
c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
u=P[:,0]*c+P[:,1]*s; v=-P[:,0]*s+P[:,1]*c; z=P[:,2]
def sel(u0,u1,v0,v1,z0=-99,z1=99): return (u>=u0)&(u<u1)&(v>=v0)&(v<v1)&(z>=z0)&(z<z1)
def st(name,m):
    if m.sum()==0: print(name,'none'); return
    print(f"{name:28s} n={m.sum():5d} z p5/50/95 {np.percentile(z[m],[5,50,95]).round(2)} u[{u[m].min():.2f},{u[m].max():.2f}] v[{v[m].min():.2f},{v[m].max():.2f}]")
def edge(name,ax,side,a0,a1,z0,z1,lo,hi,step=1.0):
    A,B=(u,v) if ax=='u' else (v,u)
    m=(B>=a0)&(B<a1)&(z>=z0)&(z<z1)&(A>=lo)&(A<hi)
    vals=[]
    for b in np.arange(a0,a1,step):
        mm=m&(B>=b)&(B<b+step)
        if mm.sum(): vals.append(A[mm].min() if side=='min' else A[mm].max())
    vals=np.array(vals)
    print(f"{name:28s} n={len(vals)} p10/50/90 {np.percentile(vals,[10,50,90]).round(2) if len(vals) else None}")
exec(sys.argv[1])
