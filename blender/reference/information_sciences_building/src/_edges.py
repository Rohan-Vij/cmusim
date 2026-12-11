import math, numpy as np
TH = math.radians(18.83); C, S = math.cos(TH), math.sin(TH)
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
u = P[:,0]*C + P[:,1]*S; v = -P[:,0]*S + P[:,1]*C; z = P[:,2]
def ext(sel, coord, hi_side, zlo, zhi):
    m = sel&(z>zlo)&(z<zhi)
    c = coord[m]
    return np.percentile(c, 99.5 if hi_side else 0.5) if len(c) else float('nan')
U0,U1,V0,V1 = -511.1,-473.7,434.95,458.4
inu = (u>U0+3)&(u<U1-3); inv=(v>V0+3)&(v<V1-3)
for nm, sel, coord, hs in [('N',inu,v,True),('S',inu,v,False),('E',inv,u,True),('W',inv,u,False)]:
    print(nm, 'roof39 edge %.2f' % ext(sel,coord,hs,39.2,40.2), ' band36 edge %.2f' % ext(sel,coord,hs,35.9,36.8), ' any>33 edge %.2f' % ext(sel,coord,hs,33,39.0), ' any>25 %.2f' % ext(sel,coord,hs,25,39))
# slope check of roof edge along each side (for orientation fit)
for nm, sel_axis, coord, hs in [('N',u,v,True),('S',u,v,False)]:
    out=[]
    for a in np.arange(-509,-476,4):
        m=(sel_axis>a)&(sel_axis<a+4)&(z>39.2)&(z<40.2)&(v>440 if hs else v<452)
        c=coord[m]; out.append('%.2f'%(np.percentile(c,99) if hs else np.percentile(c,1)))
    print(nm,'roof edge along u:',out)
for nm, hs in [('E',True),('W',False)]:
    out=[]
    for a in np.arange(437,456,3):
        m=(v>a)&(v<a+3)&(z>39.2)&(z<40.2)&((u>-495) if hs else (u<-490))
        c=u[m]; out.append('%.2f'%(np.percentile(c,99) if hs else np.percentile(c,1)))
    print(nm,'roof edge along v:',out)
