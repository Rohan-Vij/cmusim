import numpy as np, sys
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_404/src/_pts.npy")
u,v,h = P.T
def q(m, a): 
    return np.percentile(a[m], [5,50,95]).round(2) if m.sum() else None
print("== east face: max u of pts h>1.5 per v band (u 20..33)")
for v0 in np.arange(-13,0,0.5):
    m=(v>=v0)&(v<v0+0.5)&(u>20)&(u<34)&(h>1.5)
    if m.sum():
        uu=u[m]; hh=h[m]
        # per u bins
        print("v %.1f max u %.2f p98 %.2f | h near face(u>28.5): %s" % (v0, uu.max(), np.percentile(uu,98), q(m&(u>28.5),h)))
print("== house north eave: per u band, min v where h>6 (v -6..-2)")
for u0 in np.arange(4,30,1.0):
    m=(u>=u0)&(u<u0+1)&(v>-7)&(v<-1)&(h>6)
    m2=(u>=u0)&(u<u0+1)&(v>-14)&(v<-9)&(h>6)
    print("u %.0f  north max v %s  south min v %s" % (u0, round(v[m].max(),2) if m.sum() else None, round(v[m2].min(),2) if m2.sum() else None))
