# Edges in the TH=29.5 grid: eave edges, wall-face returns, gable ends.
import numpy as np, math
P=np.load('C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/spirit_house/src/_pts.npy')
TH=29.5; c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
U=P[:,0]*c+P[:,1]*s;V=-P[:,0]*s+P[:,1]*c;Z=P[:,2]
def fit(u0,u1,v0,v1,z0,z1):
    m=(U>u0)&(U<u1)&(V>v0)&(V<v1)&(Z>z0)&(Z<z1)
    A=np.c_[np.ones(m.sum()),U[m],V[m]]; co=np.linalg.lstsq(A,Z[m],rcond=None)[0]
    for _ in range(3):
        r=Z[m]-A@co; k=np.abs(r)<0.1; co=np.linalg.lstsq(A[k],Z[m][k],rcond=None)[0]
    r=Z[m]-A@co
    print(f"  z = {co[0]:.3f} + {co[1]:.4f} u + {co[2]:.4f} v | n {m.sum()} in {np.sum(np.abs(r)<0.1)} mad {np.median(np.abs(r)):.3f} deg {math.degrees(math.atan(abs(co[1]))):.1f}")
    return co
print("E plane"); E=fit(412.3,415.8,-584.3,-576.0,25.8,30.2)
print("W plane rear"); W=fit(407.3,411.0,-584.3,-581.6,25.8,30.2)
print("W plane front"); W2=fit(408.0,411.0,-575.0,-570.4,25.8,30.2)
print("W plane all"); Wa=np.array(W)
pl=lambda co,u,v: co[0]+co[1]*u+co[2]*v
ur=(W[0]-E[0]+(W[2]-E[2])*(-578))/(E[1]-W[1]); print("ridge u", round(ur,3), "z", round(pl(E,ur,-578),3))
print("\nper-v eave edges (roof pts within 0.2 of plane) and wall-face returns (z 19.5-25)")
for v in np.arange(-585,-566.5,0.5):
    m=(V>=v)&(V<v+0.5)
    e=m&(U>413)&(np.abs(Z-pl(E,U,V))<0.2)&(Z>25.5); w=m&(U<410.5)&(np.abs(Z-pl(W,U,V))<0.2)&(Z>25.5)
    lo=m&(Z>19.5)&(Z<25.3)
    le=lo&(U>414)&(U<417.5); lw=lo&(U>405.5)&(U<409)
    f=lambda a: f"{a:.2f}" if a==a else "  -  "
    print(f"v {v+.25:7.2f} Eedge {f(U[e].max() if e.any() else np.nan)} Wedge {f(U[w].min() if w.any() else np.nan)} | Ewall n{le.sum():2d} med {f(np.median(U[le]) if le.any() else np.nan)} | Wwall n{lw.sum():2d} med {f(np.median(U[lw]) if lw.any() else np.nan)}")
