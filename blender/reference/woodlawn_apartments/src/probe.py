import json, math, os
import numpy as np
TH = 29.1
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
def q(u0,u1,v0,v1,zmin=-99,zmax=999):
    m=(U>=u0)&(U<u1)&(V>=v0)&(V<v1)&(Z>=zmin)&(Z<=zmax); return Z[m]
print("N parapet (v -563.8..-563.0) max per 1m u")
print(" ".join(f"{u}:{q(u,u+1,-563.8,-563.0,26).max():.2f}" for u in range(427,451) if len(q(u,u+1,-563.8,-563.0,26))))
print("S parapet (v -577.4..-576.6)")
print(" ".join(f"{u}:{q(u,u+1,-577.4,-576.6,26).max():.2f}" for u in range(427,451) if len(q(u,u+1,-577.4,-576.6,26))))
print("E parapet (u 450.2..451)")
print(" ".join(f"{v}:{q(450.2,451,v,v+1,26).max():.2f}" for v in range(-577,-563) if len(q(450.2,451,v,v+1,26))))
print("W parapet (u 426.4..427.2)")
print(" ".join(f"{v}:{q(426.4,427.2,v,v+1,26).max():.2f}" for v in range(-577,-563) if len(q(426.4,427.2,v,v+1,26))))
# roof plane fit, interior
m=(U>428)&(U<449.5)&(V>-575.8)&(V<-564.5)&(Z>26.5)&(Z<27.6)
m&=~((U>437)&(U<442)&(V>-578)&(V<-570))
A=np.c_[np.ones(m.sum()),U[m]-438,V[m]+570]
co,res,_,_=np.linalg.lstsq(A,Z[m],rcond=None)
r=Z[m]-A@co
print("roof plane z = %.3f + %.4f(u-438) + %.4f(v+570)  rms %.3f n %d"%(co[0],co[1],co[2],r.std(),m.sum()))
for uu in (428,438,449):
    for vv in (-575,-570,-565):
        print(f"  roof at u{uu} v{vv}: {co[0]+co[1]*(uu-438)+co[2]*(vv+570):.2f}")
# outliers above plane
mm=(U>426)&(U<451)&(V>-577.5)&(V<-563)&(Z>26.5)
zp=co[0]+co[1]*(U-438)+co[2]*(V+570)
hi=mm&(Z>zp+0.5)&(U>428)&(U<449.8)&(V>-576.3)&(V<-563.8)
for u,v,z in sorted(zip(U[hi],V[hi],Z[hi])): print(f"  high pt u{u:.2f} v{v:.2f} z{z:.2f}")
# DEM along perimeter
dem=d["dem"]; X0,Y0,C,NX,NY=dem["x0"],dem["y0"],dem["cell"],dem["nx"],dem["ny"]; DZ=np.array(dem["z"]).reshape(NY,NX)
def g(u,v):
    x=u*c_-v*s_; y=u*s_+v*c_; i=int(round((x-X0)/C)); j=int(round((y-Y0)/C)); return DZ[j,i]
print("DEM N side v-562:", [round(g(u,-562),2) for u in range(424,454,3)])
print("DEM S side v-578.5:", [round(g(u,-578.5),2) for u in range(424,454,3)])
print("DEM E side u452:", [round(g(452,v),2) for v in range(-578,-561,2)])
print("DEM W side u425:", [round(g(425,v),2) for v in range(-578,-561,2)])
print("DEM notch u439.3 v-576:", g(439.3,-576), g(439.3,-575))
