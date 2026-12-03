# Edge and roof profiles in grid G (TH from an.py). Run from repo root after an.py.
import numpy as np, json, math
SLUG='mm_house_27591674'
A=np.load(f'blender/reference/{SLUG}/src/_uv.npy'); U,V,Z=A.T
roof=(U>314)&(U<332.5)&(V>-622)&(V<-603.5)&(Z>31)&(Z<36)
print('roof pts',roof.sum(), 'z pct', np.round(np.percentile(Z[roof],[5,10,25,50,75,90,95,99]),2))
inner=(U>317)&(U<329)&(V>-618.5)&(V<-607)&(Z>31)&(Z<36)
print('inner z pct', np.round(np.percentile(Z[inner],[5,10,25,50,75,90,95,99]),2))
# edges: for v band, u extents
for name,sel,ax in [('W/E edges (u) per v',(V>-619)&(V<-606),U),('S/N edges (v) per u',(U>317)&(U<329),V)]:
    s=sel&(Z>31)&(Z<36)
    x=ax[s]; print(name, 'min',np.round(np.percentile(x,[0,0.2,1]),2),'max',np.round(np.percentile(x,[99,99.8,100]),2))
# 0.25 m profile across u in middle band, and across v
def prof(ax, other, lo, hi, a0, a1):
    s=(other>lo)&(other<hi)&(Z>26)
    for a in np.arange(a0,a1,0.25):
        k=s&(ax>=a)&(ax<a+0.25)
        if k.sum(): print('  %.2f n=%3d med %.2f max %.2f min %.2f'%(a,k.sum(),np.median(Z[k]),Z[k].max(),Z[k].min()))
print('u profile, v -615..-608'); prof(U,V,-615,-608,313,333.5)
print('v profile, u 318..328'); prof(V,U,318,328,-622,-603)
