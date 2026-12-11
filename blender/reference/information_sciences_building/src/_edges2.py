import math, numpy as np, sys
TH = math.radians(float(sys.argv[1])); C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
X = P[:,0]-OX; Y = P[:,1]-OY
u = X*C + Y*S; v = -X*S + Y*C; z = P[:,2]
near = (u>-25)&(u<25)&(v>-17)&(v<17)
def edge(m, c, hi):
    c=c[m]
    if len(c)<3: return float('nan')
    return np.percentile(c,99) if hi else np.percentile(c,1)
for zl,zh,lab in [(39.2,40.2,'roof'),(35.9,36.8,'band36'),(38.3,39.0,'fin38.6'),(33,39.1,'any>33')]:
    R = near&(z>zl)&(z<zh)
    rN=[edge(R&(u>a)&(u<a+4)&(v>0),v,True) for a in np.arange(-16,16,4)]
    rS=[edge(R&(u>a)&(u<a+4)&(v<0),v,False) for a in np.arange(-16,16,4)]
    rE=[edge(R&(v>a)&(v<a+3)&(u>0),u,True) for a in np.arange(-9,9,3)]
    rW=[edge(R&(v>a)&(v<a+3)&(u<0),u,False) for a in np.arange(-9,9,3)]
    f=lambda l:' '.join('%.2f'%x for x in l)
    print(lab); print(' N',f(rN)); print(' S',f(rS)); print(' E',f(rE)); print(' W',f(rW))
