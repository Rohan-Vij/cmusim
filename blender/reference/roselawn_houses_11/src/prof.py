# Cross (u) and long (v) roof profiles: median z of returns in 0.25 m bins within a band. Run from repo root.
import numpy as np, sys
UV=np.load('blender/reference/roselawn_houses_11/src/_uv.npy'); U,V,Z=UV.T
def prof(axis, lo, hi, band, a0, a1, zmin=23.5, zmax=33, step=0.25):
    if axis=='u': m=(V>band[0])&(V<band[1])&(U>a0)&(U<a1); A=U
    else: m=(U>band[0])&(U<band[1])&(V>a0)&(V<a1); A=V
    m&=(Z>zmin)&(Z<zmax)
    out=[]
    for b in np.arange(a0,a1,step):
        k=m&(A>=b)&(A<b+step)
        if k.sum(): out.append('%.2f:%.2f(%d)'%(b,np.median(Z[k]),k.sum()))
    print(axis,band,' '.join(out))
for vb in [(-590,-588),(-584,-582),(-578,-576),(-572,-570)]:
    prof('u',0,0,vb,390,412)
for ub in [(394,395),(397.5,398.5),(401,402),(405,406)]:
    prof('v',0,0,ub,-596,-562)
