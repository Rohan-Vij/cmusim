import json, math, numpy as np
r = json.load(open('../ref.json'))
d = r['dem']; NX, NY, X0, Y0, C = d['nx'], d['ny'], d['x0'], d['y0'], d['cell']; Z = np.array(d['z']).reshape(NY, NX)
th = math.radians(43.5); c, s = math.cos(th), math.sin(th)
def W(u, v): return (u*c - v*s, u*s + v*c)
def g(u, v):
    x, y = W(u, v); fi, fj = (x-X0)/C, (y-Y0)/C; i, j = int(fi), int(fj); a, b = fi-i, fj-j
    return Z[j,i]*(1-a)*(1-b)+Z[j,i+1]*a*(1-b)+Z[j+1,i]*(1-a)*b+Z[j+1,i+1]*a*b
P = np.load('_pts.npy'); x, y, z = P[:,0], P[:,1], P[:,2]
U = x*c + y*s; V = -x*s + y*c
print('Fifth profile at door u -472 (v: dem, low pts p5)')
for v in np.arange(500, 519.5, 1.0):
    m = (abs(U+472)<1.5)&(abs(V-v)<0.5)
    print(f' v {v:.1f} dem {g(-472,v):.2f} pts {np.percentile(z[m],[5,50]).round(2) if m.sum()>3 else "-"} n {m.sum()}')
print('Fifth face grade along u (v 516.5)')
for u in np.arange(-502, -441, 4): print(f' u {u} dem {g(u,516.5):.2f} {g(u,510):.2f} {g(u,505):.2f}')
print('Lytton (u<-502) along v at u -505, -508')
for v in np.arange(518, 556, 3): print(f' v {v} dem {g(-504,v):.2f} {g(-507,v):.2f} {g(-511,v):.2f}')
print('Tennyson (u>-441) along v at u -439, -436')
for v in np.arange(518, 556, 3): print(f' v {v} dem {g(-439.5,v):.2f} {g(-437,v):.2f} {g(-433,v):.2f}')
print('Rear v 557..566 at u')
for u in np.arange(-500, -444, 4): print(f' u {u} dem {g(u,556.5):.2f} {g(u,561):.2f} {g(u,564):.2f}')
