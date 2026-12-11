"""Raw lidar extents and wall returns for henry_4612 (review). python -I wall_returns.py"""
import json, math
import numpy as np
r = json.load(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -245.064, 131.335, math.radians(4.96)
c, s = math.cos(TH), math.sin(TH)
u = (P[:,0]-OX)*c + (P[:,1]-OY)*s; v = -(P[:,0]-OX)*s + (P[:,1]-OY)*c; h = P[:,2]-6.60
for v0 in np.arange(5, 15.5, 1.0):
    m = (v >= v0) & (v < v0+1) & (h > 4.5) & (u > -2.5) & (u < 12)
    uu = np.sort(u[m]); hh = h[m]
    # roof plane prediction
    print(f"v {v0:4.1f}-{v0+1:4.1f} n {m.sum():4d} umin {uu[:3].round(2)} umax {uu[-3:].round(2)}")
# N edge: per u band, max v of returns h>4.5
for u0 in np.arange(1, 10, 1.0):
    m = (u >= u0) & (u < u0+1) & (h > 4.5) & (v > 10) & (v < 18)
    vv = np.sort(v[m]); print(f"u {u0:3.0f} vmax {vv[-3:].round(2)} h_at {h[m][np.argsort(v[m])][-3:].round(2)}")
# wall returns: points between h 1 and 5.5 near N wall line
m = (h > 2.5) & (h < 6) & (v > 14.8) & (v < 16) & (u > 0) & (u < 10.5)
print("near N wall h2.5-6:", m.sum(), np.c_[u[m], v[m], h[m]].round(2)[:30])
m = (h > 2.5) & (h < 6) & (u > 9.3) & (u < 10.6) & (v > 5) & (v < 15)
print("near E wall:", m.sum(), np.c_[u[m], v[m], h[m]].round(2)[:30])
m = (h > 2.5) & (h < 6) & (u > 0.3) & (u < 1.6) & (v > 6.5) & (v < 15)
print("near W wall:", m.sum(), np.c_[u[m], v[m], h[m]].round(2)[:30])
print("----")
m = (h > 2.5) & (h < 6.3) & (v > 14) & (v < 16.5) & (u > 0.5) & (u < 10.5)
print("N wall-ish returns", m.sum(), "v pct", np.percentile(v[m], [5,25,50,75,95]).round(2), "u range", u[m].min().round(2), u[m].max().round(2))
hist = np.histogram(v[m], bins=np.arange(14, 16.6, 0.1))
print([(round(b,1), n) for b, n in zip(hist[1], hist[0]) if n])
# also wall returns elsewhere: any points h 2.5-6 within 1 m of W/E/S lines
for name, mm in [("W", (u > -0.5) & (u < 2) & (v > 5.5) & (v < 15)), ("E", (u > 8.5) & (u < 11) & (v > 5) & (v < 15)), ("S rear", (v > -1.5) & (v < 1) & (u > 1) & (u < 9.7))]:
    k = mm & (h > 1.5) & (h < 5.5)
    print(name, k.sum(), np.c_[u[k], v[k], h[k]].round(2)[:15])
