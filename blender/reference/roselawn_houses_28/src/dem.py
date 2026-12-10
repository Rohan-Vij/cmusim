# Bare-earth DEM sampled on grid G (1 m) around the row. Run from the repo root.
import json, math, numpy as np
B='blender/reference/roselawn_houses_28'
d=json.load(open(B+'/ref.json')); dem=d['dem']
NX,NY,X0,Y0,C=dem['nx'],dem['ny'],dem['x0'],dem['y0'],dem['cell']; DZ=np.array(dem['z']).reshape(NY,NX)
TH=28.55; c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
def at(u,v):
    x=u*c-v*s; y=u*s+v*c
    i=min(max(int((x-X0)/C),0),NX-1); j=min(max(int((y-Y0)/C),0),NY-1); return DZ[j,i]
us=np.arange(360,386,1.0)
print('v-u   '+''.join(f'{u:6.0f}' for u in us))
for v in np.arange(-590,-624,-1.0):
    print(f'{v:6.0f} '+''.join(f'{at(u,v):6.2f}' for u in us))
