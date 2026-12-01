import sys
from grid import *
# DSM sampled in uv grid (nearest DSM node at x0+i*c), print DSM and DSM-DEM
u0,u1,v0,v1,st=map(float,sys.argv[1:6])
us=np.arange(u0,u1+1e-6,st); vs=np.arange(v1,v0-1e-6,-st)
print('v/u   '+''.join('%6.1f'%u for u in us))
for v in vs:
    row='%6.1f'%v
    for u in us:
        x,y=xy(u,v); i=int(round((x-X0)/C)); j=int(round((y-Y0)/C)); h=DSM[j,i]; g=DEM[j,i]
        row+=('%6.1f'%h) if h-g>2.5 else ('  .%3d'%round(g))
    print(row)
