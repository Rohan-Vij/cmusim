# Wall-face returns: points under the eaves (z 25-30.3) near each edge, binned along the edge. Run from the repo root.
import numpy as np
B='blender/reference/roselawn_houses_28'
U,V,Z=np.load(B+'/src/_uv.npy').T
def show(name, m, key, along, step=1.0):
    print('---', name, 'n', m.sum())
    if not m.sum(): return
    for x in np.arange(along[m].min()//step*step, along[m].max()+step, step):
        k=m&(along>=x)&(along<x+step)
        if k.sum(): print(f'  {x:8.1f} n={k.sum():3d} key p10/50/90/min/max {np.percentile(key[k],10):8.2f} {np.median(key[k]):8.2f} {np.percentile(key[k],90):8.2f} {key[k].min():8.2f} {key[k].max():8.2f}  z {Z[k].min():.2f}-{Z[k].max():.2f}')
zb=(Z>25.0)&(Z<30.4)
show('W wall (u 364-367.5)', zb&(U>364)&(U<367.5)&(V>-619)&(V<-593.5), U, V)
show('E wall (u 374.5-377) z<27.7', (Z>25)&(Z<27.7)&(U>374.5)&(U<377.5)&(V>-619)&(V<-593.5), U, V)
show('N wall (v -596..-593)', zb&(V>-596)&(V<-593)&(U>364)&(U<378), V, U)
show('S wall (v -620..-616.5)', zb&(V>-620.5)&(V<-616.5)&(U>364)&(U<378), V, U)
