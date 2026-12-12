import json, numpy as np, math, sys
TH = math.radians(float(sys.argv[1]) if len(sys.argv)>1 else 43.0)
d = json.load(open('ref.json'))
P = np.array(d['points']).reshape(-1, 3)
np.save('src/_pts.npy', P)
c, s = math.cos(TH), math.sin(TH)
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c
np.save('src/_uvz.npy', np.c_[u, v, P[:,2]])
fp = np.array(d['footprint'][0])
fu = fp[:,0]*c+fp[:,1]*s; fv = -fp[:,0]*s+fp[:,1]*c
for a,b in zip(fu,fv): print(f'{a:8.2f} {b:8.2f}')
