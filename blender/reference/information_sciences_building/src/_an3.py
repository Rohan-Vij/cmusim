import json, math, numpy as np
TH = math.radians(18.83); C, S = math.cos(TH), math.sin(TH)
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
u = P[:,0]*C + P[:,1]*S; v = -P[:,0]*S + P[:,1]*C; z = P[:,2]
U0,U1,V0,V1 = -511.1,-473.7,434.95,458.4
# roof
m = (u>U0+2)&(u<U1-2)&(v>V0+2)&(v<V1-2)
print('roof pct', np.percentile(z[m],[5,25,50,75,95]))
for name, sel, d in [('N', (u>U0)&(u<U1), v-V1), ('S', (u>U0)&(u<U1), V0-v), ('E', (v>V0)&(v<V1), u-U1), ('W', (v>V0)&(v<V1), U0-u)]:
    print('==', name)
    for lo,hi in [(-2,-1.5),(-1.5,-1),(-1,-0.5),(-0.5,0),(0,0.5),(0.5,1),(1,1.5),(1.5,2.5),(2.5,4)]:
        mm = sel&(d>=lo)&(d<hi)
        zz = z[mm]
        if len(zz): print(' d %4.1f..%4.1f n %4d  z pct10/50/90/max %.2f %.2f %.2f %.2f   n(z<34) %d' % (lo,hi,len(zz),*np.percentile(zz,[10,50,90]),zz.max(), (zz<34).sum()))
