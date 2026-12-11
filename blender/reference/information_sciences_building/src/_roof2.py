import math, numpy as np
TH = math.radians(19.2); C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
X = P[:,0]-OX; Y = P[:,1]-OY
u = X*C + Y*S; v = -X*S + Y*C; z = P[:,2]
def box(zl,zh,ul,uh,vl,vh,lab):
    m=(z>zl)&(z<zh)&(u>ul)&(u<uh)&(v>vl)&(v<vh)
    print('%-10s n %4d u %.2f..%.2f v %.2f..%.2f  z p10/50/90 %.2f %.2f %.2f' % (lab, m.sum(), *np.percentile(u[m],[1,99]), *np.percentile(v[m],[1,99]), *np.percentile(z[m],[10,50,90])))
box(43.5,46.5,-12,4,-4,4,'pent_hi')
box(41.0,43.5,-12,10,-4,4,'pent_lo')
box(41.0,43.5,-12,-1.5,-4,4,'pent_loW')
box(41.0,43.5,1,10,-4,4,'pent_loE')
box(41.5,43.5,-13,-8,-7,-1.5,'unitSW')
box(41.0,42.0,1,6,2.8,5,'smallN')
box(41.5,43.5,7,11,3,5.5,'unitE')
box(40.0,41.5,-4,0,6.5,7.5,'tinyN')
# roof level in quadrants
for nm,(ul,uh,vl,vh) in {'NW':(-17,-1,5,10),'NE':(1,16.5,5,10),'SW':(-17,-1,-10,-5),'SE':(1,16.5,-10,-5)}.items():
    m=(z>39)&(z<40)&(u>ul)&(u<uh)&(v>vl)&(v<vh); print(nm, 'roof median %.2f'%np.median(z[m]))
