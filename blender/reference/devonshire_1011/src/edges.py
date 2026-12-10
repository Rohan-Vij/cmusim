"""On-plane return counts per 0.25 m bin along an axis, to find eaves / rakes (grid G)."""
import sys, numpy as np
sys.path.insert(0,'blender/reference/devonshire_1011/src')
from fit import u,v,z,box
def hist(c,paxis,m,axis,lo,hi,lab,tol=0.12,b=0.25):
    x=(u if paxis=='u' else v); mm=m&(np.abs(z-(c[0]+c[1]*x))<tol)
    y=(u if axis=='u' else v)
    print(lab); s=''
    for a in np.arange(lo,hi,b):
        n=(mm&(y>=a)&(y<a+b)).sum(); s+=f'{a:.2f}:{n} '
    print(' ',s)
FW=(-146.964,1.0199); FE=(188.831,-1.0454); MS=(-180.050,0.9805); MN=(221.182,-0.9997); WS=(-183.375,0.9968); WN=(214.680,-0.9983)
hist(FW,'u',box(150,163,198,205),'u',155,160,'front W eave along u (v 198-205)')
hist(FW,'u',box(158,162.5,185,212),'v',194,199,'front W slope S end along v')
hist(FE,'u',box(162.6,165.5,185,212),'v',194,199,'front E slope S end along v')
hist(FW,'u',box(158,162.5,185,212),'v',203,209,'front W slope N end along v')
hist(FE,'u',box(162.6,164.5,185,212),'v',203,209,'front E slope N end along v')
hist(MS,'v',box(165.5,170.5,190,202.5),'v',195,199.5,'main S slope S end along v (u 165.5-170.5)')
hist(MN,'v',box(164,170.5,202.7,215),'v',204.5,209,'main N slope N end along v (u 164-170.5)')
hist(MN,'v',box(163,185,203,215),'u',168,181,'main N slope E end along u')
hist(MS,'v',box(163,185,200,202.6),'u',168,181,'main S slope E end along u (v 200-202.6)')
hist(WS,'v',box(165,190,190,199.4),'v',194,197,'wing S eave along v')
hist(WN,'v',box(165,190,199.6,210),'v',202,205,'wing N eave along v')
hist(WS,'v',box(165,190,195.5,199.4),'u',172,186,'wing S slope along u')
hist(WN,'v',box(165,190,199.6,203.5),'u',172,186,'wing N slope along u')
