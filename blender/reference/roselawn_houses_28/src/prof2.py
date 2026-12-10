# Plane fits: porch roofs (E front), the deck crown, and eave edges. Run from the repo root.
import numpy as np
U,V,Z=np.load('blender/reference/roselawn_houses_28/src/_uv.npy').T
def fit(m, label):
    A=np.c_[U[m],np.ones(m.sum())]
    for it in range(3):
        sol,*_=np.linalg.lstsq(A,Z[m],rcond=None); r=Z[m]-A@sol
        keep=np.abs(r)<max(0.06,2.5*np.median(np.abs(r)))
        A=A[keep]; m2=np.where(m)[0][keep]; m=np.zeros_like(m); m[m2]=True
    print(f'{label}: z = {sol[0]:.4f} u + {sol[1]:.3f}  n={m.sum()} med|res|={np.median(np.abs(Z[m]-(sol[0]*U[m]+sol[1]))):.3f}')
    return sol, m
pm=(U>376.3)&(U<379.3)&(Z>27.4)&(Z<28.8)&(V>-617.3)&(V<-594.8)
s,m=fit(pm,'porch plane (both porches)')
for nm,(a,b) in (('S',(-617.3,-606.9)),('N',(-606.9,-594.8))):
    mm=m&(V>a)&(V<b); print(nm,'porch v range',round(V[mm].min(),2),round(V[mm].max(),2),'u max',round(np.percentile(U[mm],99),2), round(U[mm].max(),2))
    for vv in np.arange(a,b,1.0):
        k=mm&(V>=vv)&(V<vv+1)
        if k.sum(): print(f'   v {vv:7.1f} umax {U[k].max():.2f} n {k.sum()}')
# gap
k=(U>376.3)&(U<379.5)&(Z>27)&(Z<29)&(V>-608)&(V<-605.5)
print('gap returns v:', np.round(np.sort(V[k]),2))
# deck crown two half-planes
for lab,(a,b) in (('deck W half',(367.4,370.9)),('deck E half',(371.1,374.8))):
    fit((U>a)&(U<b)&(V>-617.5)&(V<-595.5)&(Z>31.6)&(Z<32.4), lab)
for lab,(a,b) in (('skirt W',(365.6,367.1)),('skirt E',(375.1,376.9))):
    fit((U>a)&(U<b)&(V>-617)&(V<-596)&(Z>30.2)&(Z<31.95), lab)
