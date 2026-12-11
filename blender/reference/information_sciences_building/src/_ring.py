import math, numpy as np
TH = math.radians(19.2); C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
X = P[:,0]-OX; Y = P[:,1]-OY
u = X*C + Y*S; v = -X*S + Y*C; z = P[:,2]
RU0,RU1,RV0,RV1 = -17.8,17.2,-10.45,10.87
inside_core = (u>RU0)&(u<RU1)&(v>RV0)&(v<RV1)
ring = (u>RU0-2.5)&(u<RU1+2.5)&(v>RV0-2.5)&(v<RV1+2.5)&~inside_core
for side, m in [('N', ring&(v>RV1)&(u>RU0)&(u<RU1)), ('S', ring&(v<RV0)&(u>RU0)&(u<RU1)), ('E', ring&(u>RU1)&(v>RV0)&(v<RV1)), ('W', ring&(u<RU0)&(v>RV0)&(v<RV1))]:
    h,e = np.histogram(z[m], bins=np.arange(12,41,0.5))
    print(side, m.sum(), ' '.join('%g:%d'%(a,c) for a,c in zip(e,h) if c>=3))
