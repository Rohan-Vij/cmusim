"""Plane fits and edges for 1019 Devonshire Rd in grid G (rotated TH deg CCW)."""
import numpy as np, json
TH=np.radians(0.9)
P=np.load('blender/reference/devonshire_1019/src/_pts.npy')
u=P[:,0]*np.cos(TH)+P[:,1]*np.sin(TH); v=-P[:,0]*np.sin(TH)+P[:,1]*np.cos(TH); z=P[:,2]
def box(u0,u1,v0,v1,z0=-99,z1=99):
    return (u>=u0)&(u<u1)&(v>=v0)&(v<v1)&(z>=z0)&(z<z1)
def fit(m,axis,label):
    x=(u if axis=='u' else v)[m]; zz=z[m]
    for it in range(3):
        A=np.c_[np.ones_like(x),x]; c,*_=np.linalg.lstsq(A,zz,rcond=None)
        r=zz-A@c; keep=np.abs(r)<max(0.12,2.5*np.median(np.abs(r)))
        x,zz=x[keep],zz[keep]
    print(f'{label:22s} n={len(x):4d} z = {c[0]:.3f} + {c[1]:.4f}*{axis}  slope={np.degrees(np.arctan(abs(c[1]))):.1f}deg  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
W=fit(box(158.6,162.9,184.2,188.3,15.5,20),'u','main W slope (N part)')
E=fit(box(163.6,167.4,173.5,179.0,15.5,20),'u','main E slope (S part)')
E2=fit(box(163.6,167.4,186.2,188.3,15.5,20),'u','main E slope (N part)')
for c1,c2,n in [(W,E,'S'),(W,E2,'N')]:
    ur=(c2[0]-c1[0])/(c1[1]-c2[1]); print(n,'ridge u=%.2f z=%.2f'%(ur,c1[0]+c1[1]*ur))
WS=fit(box(168,174,178.5,182.3,14.5,19),'v','wing S slope')
WN=fit(box(168,174,183.0,186.2,14.5,19),'v','wing N slope')
vr=(WN[0]-WS[0])/(WS[1]-WN[1]); print('wing ridge v=%.2f z=%.2f'%(vr,WS[0]+WS[1]*vr))
RS=fit(box(174.6,179.6,178.5,182.3,12.5,17),'v','rear S slope')
RN=fit(box(174.6,179.6,183.0,186.5,12.5,17),'v','rear N slope')
vr2=(RN[0]-RS[0])/(RS[1]-RN[1]); print('rear ridge v=%.2f z=%.2f'%(vr2,RS[0]+RS[1]*vr2))

print('--- edges (roof points on plane within 0.3 m) ---')
def onplane(c,axis,m):
    x=(u if axis=='u' else v); return m&(np.abs(z-(c[0]+c[1]*x))<0.3)
def ext(m,axis,lab):
    x=(u if axis=='u' else v)[m]
    print(f'{lab:28s} n={m.sum():4d} min={np.percentile(x,0.5):.2f}/{x.min():.2f}  max={np.percentile(x,99.5):.2f}/{x.max():.2f}  zrange {z[m].min():.2f}..{z[m].max():.2f}')
ext(onplane(W,'u',box(155,163,184,189)),'u','main W eave (u min)')
for a,b in [(173,176),(176,179),(186,189)]:
    ext(onplane(E if a<180 else E2,'u',box(163,170,a,b)),'u',f'main E eave v{a}-{b} (u max)')
ext(onplane(E,'u',box(163.5,167.5,170,180)),'v','main S gable (v min) E slope')
ext(onplane(E2,'u',box(163.5,167.5,184,192)),'v','main N gable (v max) E slope')
ext(onplane(W,'u',box(159,163,184,192)),'v','main N gable (v max) W slope')
ext(onplane(WS,'v',box(167.5,174.5,176,183)),'v','wing S eave (v min)')
ext(onplane(WN,'v',box(167.5,174.5,182.5,189)),'v','wing N eave (v max)')
ext(onplane(RS,'v',box(174,182,176,183)),'v','rear S eave (v min)')
ext(onplane(RN,'v',box(174,182,182.5,189)),'v','rear N eave (v max)')
ext(onplane(RS,'v',box(173,183,178,182.6))|onplane(RN,'v',box(173,183,183,187)),'u','rear E gable (u max)')
ext(onplane(WS,'v',box(166,176,178,182.6))|onplane(WN,'v',box(166,176,183,187)),'u','wing u range')
