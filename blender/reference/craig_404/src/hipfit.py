import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_404/src/_pts.npy")
u,v,h = P.T
def hip(u,v,u0,u1,v0,v1,he,k):
    d=np.minimum.reduce([u-u0,u1-u,v-v0,v1-v])
    return he+k*d
U0,U1,V0,V1=14.75,27.45,-12.45,-4.0
m=(u>U0)&(u<U1)&(v>V0)&(v<V1)&(h>6)
best=None
for he in np.arange(8.2,8.8,0.05):
  for k in np.arange(0.38,0.56,0.01):
    r=h[m]-np.minimum(hip(u[m],v[m],U0,U1,V0,V1,he,k),99)
    # exclude rear-hip overlap region & chimneys
    sel=(u[m]>16.8)&(np.abs(r)<0.6)
    s=np.median(np.abs(r[sel]))
    if best is None or s<best[0]: best=(s,he,k)
print("front hip best", best)
s,he,k=best
r=h[m]-hip(u[m],v[m],U0,U1,V0,V1,he,k)
print("ridge h", he+k*(V1-V0)/2)
hi=r>0.5
for uu,vv,hh,rr in sorted(zip(u[m][hi],v[m][hi],h[m][hi],r[hi]),key=lambda t:-t[3])[:40]: print("%.2f %.2f h %.2f +%.2f"%(uu,vv,hh,rr))
