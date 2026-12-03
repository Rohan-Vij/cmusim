import numpy as np
A=np.load('blender/reference/mm_house_27591588/src/_uv.npy'); U,V,Z=A.T
m=(V>-591)&(V<-567)&(U>362)&(U<380)
print('u profile (v -591..-567): bin, n, p10, p50, p90')
for u in np.arange(362,380,0.25):
    k=m&(U>=u)&(U<u+0.25)
    if k.sum(): print('%6.2f %4d %6.2f %6.2f %6.2f'%(u,k.sum(),*np.percentile(Z[k],[10,50,90])))
