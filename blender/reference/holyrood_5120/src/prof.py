# Lidar points of 5120 Holyrood Rd in the local building grid G -> _pts.npy (u, v, h = z - H0).
#   G: origin O = (562.0, 40.0), rotated TH deg (the main block's walls): u = dx cos + dy sin (+u = ESE, along the
#   long axis), v = -dx sin + dy cos (+v = NNE, toward Holyrood Rd = the entrance front).
import json, math, sys
import numpy as np
r = json.load(open('../ref.json'))
P = np.array(r['points']).reshape(-1, 3)
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -13.2
OX, OY, H0 = 562.0, 40.0, 47.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
np.save('_pts.npy', np.c_[u, v, P[:, 2] - H0])
fp = np.array(r['footprint'][0])
dx, dy = fp[:, 0] - OX, fp[:, 1] - OY
for a, b in zip((dx * c + dy * s).round(2), (-dx * s + dy * c).round(2)): print(a, b)
