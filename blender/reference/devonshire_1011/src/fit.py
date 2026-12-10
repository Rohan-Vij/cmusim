"""Plane fits and edges for 1011 Devonshire Rd in grid G (rotated 0.9 deg CCW from world)."""
import numpy as np
TH=np.radians(0.9)
P=np.load('blender/reference/devonshire_1011/src/_pts.npy')
u=P[:,0]*np.cos(TH)+P[:,1]*np.sin(TH); v=-P[:,0]*np.sin(TH)+P[:,1]*np.cos(TH); z=P[:,2]
def box(u0,u1,v0,v1,z0=-99,z1=99):
    return (u>=u0)&(u<u1)&(v>=v0)&(v<v1)&(z>=z0)&(z<z1)
def fit(m,axis,label):
    x=(u if axis=='u' else v)[m]; zz=z[m]
    for it in range(5):
        A=np.c_[np.ones_like(x),x]; c,*_=np.linalg.lstsq(A,zz,rcond=None)
        r=zz-A@c; keep=np.abs(r)<max(0.10,2.5*np.median(np.abs(r)))
        x,zz=x[keep],zz[keep]
    print(f'{label:24s} n={len(x):4d} z = {c[0]:.3f} + {c[1]:.4f}*{axis}  slope={np.degrees(np.arctan(abs(c[1]))):.1f}deg  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
def fit3(m,label):
    uu,vv,zz=u[m],v[m],z[m]
    for it in range(5):
        A=np.c_[np.ones_like(uu),uu,vv]; c,*_=np.linalg.lstsq(A,zz,rcond=None)
        r=zz-A@c; keep=np.abs(r)<max(0.10,2.5*np.median(np.abs(r)))
        uu,vv,zz=uu[keep],vv[keep],zz[keep]
    print(f'{label:24s} n={len(uu):4d} z = {c[0]:.3f} + {c[1]:.4f}u + {c[2]:.4f}v  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
def inter(c1,c2): s=(c2[0]-c1[0])/(c1[1]-c2[1]); return s, c1[0]+c1[1]*s
def onplane(c,axis,m,tol=0.25):
    x=(u if axis=='u' else v); return m&(np.abs(z-(c[0]+c[1]*x))<tol)
def ext(m,axis,lab):
    x=(u if axis=='u' else v)[m]
    if m.sum()==0: print(lab,'none'); return
    print(f'{lab:34s} n={m.sum():4d} p1={np.percentile(x,1):.2f} min={x.min():.2f}  p99={np.percentile(x,99):.2f} max={x.max():.2f}  z {z[m].min():.2f}..{z[m].max():.2f}')
if __name__=='__main__':
    FW=fit(box(158.6,162.3,197.2,205.5,14.3,19),'u','front W slope')
    FE=fit(box(162.9,165.0,197.0,201.0,15.5,19),'u','front E slope S')
    FE2=fit(box(162.9,164.0,203.0,205.5,16.5,19),'u','front E slope N')
    print('front ridge S u=%.2f z=%.2f'%inter(FW,FE)); print('front ridge N u=%.2f z=%.2f'%inter(FW,FE2))
    fit3(box(158.6,162.3,197.2,205.5,14.3,19),'front W 3d')
    MS=fit(box(165.8,170.0,198.0,202.3,13.5,19),'v','main S slope')
    MN=fit(box(164.5,170.0,202.9,206.0,14.5,19),'v','main N slope')
    print('main ridge v=%.2f z=%.2f'%inter(MS,MN))
    fit3(box(163.5,170.0,202.3,202.9,17.5,19),'main ridge line')
    WS=fit(box(170.6,176.0,195.8,199.0,11.5,16),'v','wing S slope')
    WN=fit(box(170.6,176.0,199.6,203.2,11.5,16),'v','wing N slope')
    print('wing ridge v=%.2f z=%.2f'%inter(WS,WN))
    fit3(box(170.6,176.0,199.1,199.5,14.5,16),'wing ridge line')
    print('--- edges ---')
    ext(onplane(FW,'u',box(155,163,196,207)),'u','front W eave (u min)')
    ext(onplane(FW,'u',box(155,163,190,201)),'v','front S gable (v min) W slope')
    ext(onplane(FE,'u',box(162.6,166,190,201)),'v','front S gable (v min) E slope')
    ext(onplane(FW,'u',box(155,163,203,212)),'v','front N gable (v max) W slope')
    ext(onplane(FE2,'u',box(162.6,166,203,212)),'v','front N gable (v max) E slope')
    ext(onplane(MS,'v',box(163,172,194,202.5)),'v','main S eave (v min)')
    ext(onplane(MN,'v',box(163,172,202.7,212)),'v','main N eave (v max)')
    ext(onplane(MN,'v',box(163,180,202.7,212)),'u','main N slope u max')
    ext(onplane(MS,'v',box(163,180,200,202.5)),'u','main S slope (v>200) u max')
    ext(onplane(WS,'v',box(168,185,190,199.3)),'v','wing S eave (v min)')
    ext(onplane(WN,'v',box(168,185,199.3,206)),'v','wing N eave (v max)')
    ext(onplane(WS,'v',box(168,190,195,199.3))|onplane(WN,'v',box(168,190,199.3,204)),'u','wing u range')
