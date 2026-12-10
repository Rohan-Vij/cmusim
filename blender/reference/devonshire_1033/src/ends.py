"""Per-0.25 m bin counts of on-plane returns along v near the main gable ends, and along u for the wing / shed."""
import numpy as np
TH=np.radians(0.9)
P=np.load('blender/reference/devonshire_1033/src/_pts.npy')
u=P[:,0]*np.cos(TH)+P[:,1]*np.sin(TH); v=-P[:,0]*np.sin(TH)+P[:,1]*np.cos(TH); z=P[:,2]
W=(-120.533,0.8339); E=(156.469,-0.8266)
def onp(c,x,tol=0.15): return np.abs(z-(c[0]+c[1]*x))<tol
def hist(m,x,a,b,lab,step=0.25):
    print(lab)
    for s in np.arange(a,b,step):
        k=m&(x>=s)&(x<s+step); print('  %.2f %3d %s'%(s,k.sum(),'#'*min(k.sum(),60)))
mW=onp(W,u)&(u>162.6)&(u<166.3); mE=onp(E,u)&(u>167.2)&(u<170.6)
hist(mW,v,131,134.5,'W slope, S end'); hist(mE,v,131,134.5,'E slope, S end')
hist(mW,v,144,147,'W slope, N end'); hist(mE,v,144,147,'E slope, N end')
