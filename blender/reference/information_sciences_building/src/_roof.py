import math, numpy as np
TH = math.radians(19.2); C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
X = P[:,0]-OX; Y = P[:,1]-OY
u = X*C + Y*S; v = -X*S + Y*C; z = P[:,2]
st=0.5
us=np.arange(-19.5,19.5,st); vs=np.arange(12.5,-12.5,-st)
print('     '+''.join(('|' if abs(a-round(a))<1e-6 and int(round(a))%5==0 else ' ') for a in us))
for vv in vs:
    row=''
    for uu in us:
        m=(u>=uu)&(u<uu+st)&(v>=vv)&(v<vv+st)
        if not m.any(): row+='.'; continue
        zz=z[m].max()
        if zz<36: row+='_'
        elif zz<37: row+='-'
        elif zz<39.2: row+='='
        elif zz<39.9: row+=' '
        else: row+=chr(ord('a')+min(25,int((zz-39.9)/0.5)))
    print('%5.1f'%vv+row)
