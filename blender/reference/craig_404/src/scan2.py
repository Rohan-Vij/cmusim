import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_404/src/_pts.npy")
u,v,h = P.T
print("== west face of whole building: min u of pts h>1.5 per v band (u -3..3)")
for v0 in np.arange(-13,0,0.5):
    m=(v>=v0)&(v<v0+0.5)&(u>-3)&(u<4)&(h>1.5)
    if m.sum(): print("v %.1f min u %.2f p2 %.2f  h p50 near: %.2f" % (v0, u[m].min(), np.percentile(u[m],2), np.median(h[m&(u<u[m].min()+0.6)])))
print("== rear flat block west edge: min u of h>6.5 per v (u 3..9)")
for v0 in np.arange(-13,-6,0.5):
    m=(v>=v0)&(v<v0+0.5)&(u>3)&(u<9)&(h>6.5)
    if m.sum(): print("v %.1f min u %.2f" % (v0, u[m].min()))
print("== rear flat block north edge: max v of h>6.5 per u (v -8..-5)")
for u0 in np.arange(5,15,0.5):
    m=(u>=u0)&(u<u0+0.5)&(v>-8)&(v<-4.5)&(h>6.5)
    if m.sum(): print("u %.1f max v %.2f" % (u0, v[m].max()))
print("== strip roof h by u (v -3.5..-1)")
for u0 in np.arange(0,30,2):
    m=(u>=u0)&(u<u0+2)&(v>-3.5)&(v<-1)
    print("u %d p10 %.2f p50 %.2f p90 %.2f" % ((u0,)+tuple(np.percentile(h[m],[10,50,90]))))
print("== strip roof by v at u 18..26")
for v0 in np.arange(-4,0,0.25):
    m=(u>18)&(u<26)&(v>=v0)&(v<v0+0.25)
    if m.sum(): print("v %.2f p10 %.2f p50 %.2f p90 %.2f n %d"%((v0,)+tuple(np.percentile(h[m],[10,50,90]))+(m.sum(),)))
print("== low rear area u 0.5..5")
for v0 in np.arange(-13,0,0.5):
    m=(u>0.5)&(u<5)&(v>=v0)&(v<v0+0.5)
    if m.sum(): print("v %.1f p10 %.2f p50 %.2f p90 %.2f n %d"%((v0,)+tuple(np.percentile(h[m],[10,50,90]))+(m.sum(),)))
