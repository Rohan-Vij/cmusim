import math, json, numpy as np
TH = math.radians(19.2); C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0
d = json.load(open('blender/reference/information_sciences_building/ref.json'))
dem = d['dem']; DZ = np.array(dem['z']).reshape(dem['ny'], dem['nx'])
def W(u,v): return (OX+u*C-v*S, OY+u*S+v*C)
def demat(u,v):
    x,y=W(u,v); i=int(round((x-dem['x0'])/dem['cell'])); j=int(round((y-dem['y0'])/dem['cell'])); return DZ[j,i]
print('DEM grid (rows v from 16 to -16 step 2, cols u -26..30 step 2)')
print('      '+' '.join('%5d'%u for u in range(-26,31,2)))
for v in range(16,-17,-2):
    print('%5d '%v+' '.join('%5.1f'%demat(u,v) for u in range(-26,31,2)))
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
X = P[:,0]-OX; Y = P[:,1]-OY
u = X*C + Y*S; v = -X*S + Y*C; z = P[:,2]
print('east zone points max z grid (u 18..30, v -14..15) step 1')
for vv in range(15,-15,-1):
    row=[]
    for uu in range(17,31):
        m=(u>=uu)&(u<uu+1)&(v>=vv)&(v<vv+1)
        row.append('%5.1f'%z[m].max() if m.any() else '   . ')
    print('%4d '%vv+' '.join(row))
