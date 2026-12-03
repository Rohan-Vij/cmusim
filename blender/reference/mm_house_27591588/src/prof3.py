import numpy as np
A=np.load('blender/reference/mm_house_27591588/src/_uv.npy'); U,V,Z=A.T
def strip(name,ua,ub,zlo,zhi):
    m=(U>ua)&(U<ub)&(Z>zlo)&(Z<zhi)
    print(name)
    for v in np.arange(-596,-562,1.0):
        k=m&(V>=v)&(V<v+1)
        if k.sum(): print('  v %6.1f n %3d u %6.2f-%6.2f z p10/50/90 %6.2f %6.2f %6.2f'%(v,k.sum(),U[k].min(),U[k].max(),*np.percentile(Z[k],[10,50,90])))
strip('E porch',376.3,381,24.8,26.5)
strip('W strip',361,365.0,23.3,25)
# chimneys: points above local deck
m=(U>365)&(U<376.5)&(V>-593)&(V<-566)&(Z>29.5)
print('high points', m.sum())
for u,v,z in sorted(zip(U[m],V[m],Z[m]),key=lambda t:t[1]): print('  %.2f %.2f %.2f'%(u,v,z))
