# Lidar points of 4615 Forbes Ave in the local building grid G -> _pts.npy (u, v, z).
#   G: origin O = OSM SW corner (-212.136, -45.869), rotated TH deg CCW (the OSM walls run at 1.87 deg):
#   u = dx cos + dy sin (+u = east, along Forbes Ave), v = -dx sin + dy cos (+v = north, away from Forbes Ave).
import json, math, sys
import numpy as np
r = json.load(open('../ref.json'))
P = np.array(r['points']).reshape(-1, 3)
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 1.87
OX, OY = -212.136, -45.869
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
np.save('_pts.npy', np.c_[u, v, P[:, 2]])
fp = np.array(r['footprint'][0])
dx, dy = fp[:, 0] - OX, fp[:, 1] - OY
for a, b in zip((dx * c + dy * s).round(2), (-dx * s + dy * c).round(2)):
    print('OSM', a, b)
