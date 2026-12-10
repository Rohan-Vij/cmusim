"""Plane fits and edges for 4914 Fifth Ave in grid G (rotated TH deg CCW)."""
import numpy as np
TH=np.radians(0.93)
P=np.load('blender/reference/fifth_4914/src/_pts.npy')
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
def ext(m,axis,lab):
    x=(u if axis=='u' else v)[m]
    if len(x)==0: print(lab,'none'); return
    print(f'{lab:30s} n={m.sum():4d} min={np.percentile(x,0.5):.2f}/{x.min():.2f}  max={np.percentile(x,99.5):.2f}/{x.max():.2f}  z {z[m].min():.2f}..{z[m].max():.2f}')
def onplane(c,axis,m,tol=0.3):
    x=(u if axis=='u' else v); return m&(np.abs(z-(c[0]+c[1]*x))<tol)
def ridge(a,b,lab):
    s=(b[0]-a[0])/(a[1]-b[1]); print(f'{lab} ridge at {s:.2f} z {a[0]+a[1]*s:.2f}'); return s
if __name__=='__main__':
    MS=fit(box(160.5,166.5,229.2,233.6,13,18.6),'v','main S slope')
    MN=fit(box(160.5,164.5,234.4,238.4,13,18.6),'v','main N slope')
    ridge(MS,MN,'main')
    ES=fit(box(174.6,176.0,229.2,233.2,12.5,17.5),'v','east S slope')
    EN=fit(box(174.6,176.0,234.2,237.8,12.5,17.5),'v','east N slope')
    ridge(ES,EN,'east')
    EH=fit(box(176.8,180.5,231.5,236.0,12.5,16.2),'u','east hip (E end)')
    XS_W=fit(box(168.8,170.7,229.0,231.6,14.5,17.2),'u','S gable W slope')
    XS_E=fit(box(171.3,174.3,229.0,231.6,13.0,17.2),'u','S gable E slope')
    ridge(XS_W,XS_E,'S gable')
    XN_W=fit(box(169.2,170.7,236.4,238.4,14.5,17.2),'u','N gable E: W slope')
    XN_E=fit(box(171.3,174.3,236.4,238.4,13.0,17.2),'u','N gable E: E slope')
    ridge(XN_W,XN_E,'N gable E')
    NW_W=fit(box(164.8,167.0,236.8,238.4,13.5,17.0),'u','N gable W: W slope')
    NW_E=fit(box(167.5,168.8,236.8,238.4,14.5,17.0),'u','N gable W: E slope')
    ridge(NW_W,NW_E,'N gable W')
    print('--- edges')
    ext(onplane(MS,'v',box(159,167,226,234)),'v','main S eave (v min)')
    ext(onplane(MN,'v',box(159,164.5,234,242)),'v','main N eave (v max)')
    ext(onplane(MS,'v',box(150,166,229,234))|onplane(MN,'v',box(150,164.5,234,238.5)),'u','main W rake (u min)')
    ext(onplane(ES,'v',box(174,180,226,233.5)),'v','east S eave')
    ext(onplane(EN,'v',box(174,180,234,242)),'v','east N eave')
    ext(onplane(EH,'u',box(176,185,230,237)),'u','east hip eave (u max)')
    ext(onplane(XS_W,'u',box(168.5,170.8,226,232))|onplane(XS_E,'u',box(171,175,226,232)),'v','S gable face (v min)')
    ext(onplane(XN_W,'u',box(169,170.8,236,242))|onplane(XN_E,'u',box(171,175,236,242)),'v','N gable E face (v max)')
    ext(onplane(NW_W,'u',box(164,167,236,242))|onplane(NW_E,'u',box(167.3,169,236,242)),'v','N gable W face (v max)')
    ext(onplane(XS_E,'u',box(171,176,226,232)),'u','S gable E eave')
    ext(onplane(XN_E,'u',box(171,176,236.5,240)),'u','N gable E eave')
    ext(onplane(NW_W,'u',box(163,167.2,236.5,240)),'u','N gable W W eave')
