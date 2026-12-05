# analysis helper: robust line fits of edges in the uv frame; not part of the model
import numpy as np
from uvgrid import U,V,Z
def rowext(zlo,zhi,v0,v1,ulo,uhi,side,st=0.5,q=2):
    m0=(Z>zlo)&(Z<zhi)&(U>ulo)&(U<uhi); vs=[];us=[]
    for k in np.arange(v0,v1,st):
        m=m0&(V>=k)&(V<k+st); x=np.sort(U[m])
        if len(x)>q+2: vs.append(k+st/2); us.append(x[q] if side=='min' else x[-1-q])
    vs,us=np.array(vs),np.array(us)
    for it in range(3):
        b,a=np.polyfit(vs,us,1); r=us-(a+b*vs); k=np.abs(r)<max(0.3,2.5*np.median(np.abs(r)))
        vs,us=vs[k],us[k]
    return a,b,np.median(np.abs(r[k])) if k.any() else 0,len(vs)
def colext(zlo,zhi,u0,u1,vlo,vhi,side,st=0.5,q=2):
    m0=(Z>zlo)&(Z<zhi)&(V>vlo)&(V<vhi); out=[]
    for k in np.arange(u0,u1,st):
        m=m0&(U>=k)&(U<k+st); x=np.sort(V[m])
        if len(x)>q+2: out.append(x[q] if side=='min' else x[-1-q])
    out=np.array(out); return np.median(out), np.percentile(out,10), np.percentile(out,90), len(out)
if __name__=='__main__':
    print('outer W (27-30.5)', rowext(27,30.5,192,252,-485,-440,'min'))
    print('outer E', rowext(27,30.5,192,252,-430,-386,'max'))
    print('outer N', colext(27,30.5,-465,-404,240,270,'max'))
    print('outer S', colext(27,30.5,-460,-410,170,200,'min'))
    print('attic W (31-35)', rowext(30.8,35.2,190,250,-485,-440,'min'))
    print('attic E', rowext(30.8,35.2,190,250,-430,-386,'max'))
    print('attic N', colext(30.8,35.2,-460,-408,240,270,'max'))
    print('attic S', colext(30.8,35.2,-455,-412,170,200,'min'))
