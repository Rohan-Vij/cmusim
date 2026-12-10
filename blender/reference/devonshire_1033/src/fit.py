"""Plane fits and edges for 1033 Devonshire Rd in grid G (rotated TH deg CCW from world)."""
import numpy as np
TH=np.radians(0.9)
P=np.load('blender/reference/devonshire_1033/src/_pts.npy')
u=P[:,0]*np.cos(TH)+P[:,1]*np.sin(TH); v=-P[:,0]*np.sin(TH)+P[:,1]*np.cos(TH); z=P[:,2]
def box(u0,u1,v0,v1,z0=-99,z1=99):
    return (u>=u0)&(u<u1)&(v>=v0)&(v<v1)&(z>=z0)&(z<z1)
def fit(m,axis,label):
    x=(u if axis=='u' else v)[m]; zz=z[m]
    for it in range(4):
        A=np.c_[np.ones_like(x),x]; c,*_=np.linalg.lstsq(A,zz,rcond=None)
        r=zz-A@c; keep=np.abs(r)<max(0.12,2.5*np.median(np.abs(r)))
        x,zz=x[keep],zz[keep]
    print(f'{label:24s} n={len(x):4d} z = {c[0]:.3f} + {c[1]:.4f}*{axis}  slope={np.degrees(np.arctan(abs(c[1]))):.1f}deg  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
def inter(c1,c2): s=(c2[0]-c1[0])/(c1[1]-c2[1]); return s, c1[0]+c1[1]*s
W=fit(box(162.3,166.2,133.5,145.0,14.5,18.6),'u','main W slope')
E=fit(box(166.8,170.8,141.3,145.0,14.5,18.6),'u','main E slope N')
E2=fit(box(166.8,170.8,133.4,135.2,14.5,18.6),'u','main E slope S')
print('ridge N u=%.2f z=%.2f'%inter(W,E)); print('ridge S u=%.2f z=%.2f'%inter(W,E2))
DS=fit(box(167.0,170.8,135.4,138.0,16.8,19),'v','dormer S slope')
DN=fit(box(167.0,170.8,138.5,141.0,16.8,19),'v','dormer N slope')
print('dormer ridge v=%.2f z=%.2f'%inter(DS,DN))
DU=fit(box(167.0,170.8,137.5,139.3,16.8,19),'u','dormer ridge along u')
WS=fit(box(171.5,177.8,136.6,140.0,12.6,16.2)&~box(173.6,176.2,136.8,139.8),'v','wing S slope')
WN=fit(box(171.5,177.8,140.6,144.3,12.6,16.2),'v','wing N slope')
print('wing ridge v=%.2f z=%.2f'%inter(WS,WN))
SH=fit(box(171.3,175.4,129.0,136.4,11.3,12.8),'u','shed (u)')
SHv=fit(box(171.3,175.4,129.0,136.4,11.3,12.8),'v','shed (v)')
print('--- edges (points on plane within 0.3 m) ---')
def onplane(c,axis,m):
    x=(u if axis=='u' else v); return m&(np.abs(z-(c[0]+c[1]*x))<0.3)
def ext(m,axis,lab):
    x=(u if axis=='u' else v)[m]
    if m.sum()==0: print(lab,'none'); return
    print(f'{lab:30s} n={m.sum():4d} min={np.percentile(x,0.5):.2f}/{x.min():.2f}  max={np.percentile(x,99.5):.2f}/{x.max():.2f}  z {z[m].min():.2f}..{z[m].max():.2f}')
ext(onplane(W,'u',box(158,166,133,145.5)),'u','main W eave (u min)')
ext(onplane(E,'u',box(166.5,173,141,145.5)),'u','main E eave N (u max)')
ext(onplane(E2,'u',box(166.5,173,132,135.3)),'u','main E eave S (u max)')
ext(onplane(W,'u',box(162,166.3,128,140)),'v','main S gable W slope (v min)')
ext(onplane(E2,'u',box(166.7,171,128,136)),'v','main S gable E slope (v min)')
ext(onplane(W,'u',box(162,166.3,140,150)),'v','main N gable W slope (v max)')
ext(onplane(E,'u',box(166.7,171,140,150)),'v','main N gable E slope (v max)')
ext(onplane(DS,'v',box(166.5,172,134,138.3)),'v','dormer S (v min)')
ext(onplane(DN,'v',box(166.5,172,138.3,142)),'v','dormer N (v max)')
ext(onplane(DS,'v',box(166.5,173,134,138.3))|onplane(DN,'v',box(166.5,173,138.3,142)),'u','dormer face (u max)')
ext(onplane(WS,'v',box(171,179,134,140.2)),'v','wing S eave (v min)')
ext(onplane(WN,'v',box(171,179,140.4,147)),'v','wing N eave (v max)')
ext(onplane(WS,'v',box(171,181,136,140.2))|onplane(WN,'v',box(171,181,140.4,145)),'u','wing E gable (u max)')
ext(onplane(SH,'u',box(170,177,126,137)),'u','shed u range')
ext(onplane(SH,'u',box(170,177,126,137)),'v','shed v range')
