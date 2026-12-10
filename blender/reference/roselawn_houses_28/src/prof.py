# Cross (u) and long (v) roof profiles in grid G from src/_uv.npy. Run from the repo root.
import numpy as np, sys
B='blender/reference/roselawn_houses_28'
P=np.load(B+'/src/_uv.npy'); U,V,Z=P.T
def prof(axis, lo, hi, band, step=0.25, zmin=26.5):
    a=U if axis=='u' else V; b=V if axis=='u' else U
    m=(b>band[0])&(b<band[1])&(Z>zmin)
    print(f'--- {axis} profile, other in {band}, z>{zmin}')
    for x in np.arange(lo,hi,step):
        k=m&(a>=x)&(a<x+step)
        if k.sum(): print(f'{x:8.2f} n={k.sum():4d} p10={np.percentile(Z[k],10):6.2f} p50={np.median(Z[k]):6.2f} p90={np.percentile(Z[k],90):6.2f} max={Z[k].max():6.2f}')
        else: print(f'{x:8.2f} n=0')
args=sys.argv[1:]
prof(args[0], float(args[1]), float(args[2]), (float(args[3]), float(args[4])), float(args[5]) if len(args)>5 else 0.25, float(args[6]) if len(args)>6 else 26.5)
