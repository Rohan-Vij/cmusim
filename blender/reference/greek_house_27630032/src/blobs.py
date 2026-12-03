# Connected blobs of 0.25 m cells whose max z is within [zl, zh], inside a window; prints extents, z stats.
#   python blobs.py zl zh u0 u1 v0 v1 [minCells]
import math, sys, numpy as np
P = np.load("_pts.npy"); TH = -24.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
zl, zh, u0, u1, v0, v1 = map(float, sys.argv[1:7]); mc = int(sys.argv[7]) if len(sys.argv) > 7 else 4
st = 0.25; nu, nv = int((u1-u0)/st), int((v1-v0)/st)
G = np.full((nv, nu), -1e9)
iu = ((u-u0)/st).astype(int); iv = ((v-v0)/st).astype(int)
m = (iu>=0)&(iu<nu)&(iv>=0)&(iv<nv)
np.maximum.at(G, (iv[m], iu[m]), z[m])
B = (G >= zl) & (G <= zh)
seen = np.zeros_like(B)
for j in range(nv):
    for i in range(nu):
        if B[j,i] and not seen[j,i]:
            st_ = [(j,i)]; seen[j,i] = True; cells = []
            while st_:
                a, b = st_.pop(); cells.append((a,b))
                for da in (-1,0,1):
                    for db in (-1,0,1):
                        x, y = a+da, b+db
                        if 0<=x<nv and 0<=y<nu and B[x,y] and not seen[x,y]:
                            seen[x,y] = True; st_.append((x,y))
            if len(cells) < mc: continue
            cj = np.array([q[0] for q in cells]); ci = np.array([q[1] for q in cells]); zz = G[cj, ci]
            print(f"u {u0+ci.min()*st:6.2f}-{u0+(ci.max()+1)*st:6.2f}  v {v0+cj.min()*st:6.2f}-{v0+(cj.max()+1)*st:6.2f}  n {len(cells):4d}  z p10 {np.percentile(zz,10):.2f} med {np.median(zz):.2f} p90 {np.percentile(zz,90):.2f} std {zz.std():.2f}")
