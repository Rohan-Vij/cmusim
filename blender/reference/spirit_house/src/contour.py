# per-v-slice line fits on both roof slopes in a frame TH; windows relative to the house centre (642.8,-299.9)
import numpy as np, math, sys
P=np.load('C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/spirit_house/src/_pts.npy')
TH=float(sys.argv[1]); c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
X,Y=P[:,0]-642.8,P[:,1]+299.9
U=X*c+Y*s;V=-X*s+Y*c;Z=P[:,2]
for v in np.arange(-7.5,7,1.0):
    out=[]
    for (ua,ub) in ((0.6,4.0),(-4.2,-0.6)):
        m=(V>=v)&(V<v+1)&(U>ua)&(U<ub)&(Z>25.8)&(Z<30.2)
        if m.sum()<6: out.append('   -   '); continue
        b=np.polyfit(U[m],Z[m],1); r=Z[m]-np.polyval(b,U[m])
        out.append(f"slope {b[0]:.3f} u@28 {(28.0-b[1])/b[0]:6.2f} rms {r.std():.2f}")
    print(f"v {v+0.5:5.1f}  E: {out[0]}   W: {out[1]}")
