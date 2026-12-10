# High points above the deck (chimneys/flues), the N-end 25.9 band, E edge returns. Run from repo root.
import numpy as np
UV=np.load('blender/reference/roselawn_houses_11/src/_uv.npy'); U,V,Z=UV.T
print('--- high points z>29.6 in u 395.5..407, v -593..-566 (0.5 m cells: count, zmin, zmax)')
m=(U>395.5)&(U<407)&(V>-593)&(V<-566)&(Z>29.6)
cells={}
for u,v,z in zip(U[m],V[m],Z[m]):
    k=(round(np.floor(u*2)/2,1),round(np.floor(v*2)/2,1)); cells.setdefault(k,[]).append(z)
for k in sorted(cells,key=lambda k:(k[1],k[0])):
    zz=cells[k]; print(k,len(zz),round(min(zz),2),round(max(zz),2))
print('--- v -567.25..-566.75 z distribution by u')
for u0 in np.arange(395.5,407.5,1.0):
    k=(U>=u0)&(U<u0+1)&(V>-567.25)&(V<-566.75)
    print(u0, np.round(np.sort(Z[k]),2))
