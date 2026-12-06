# Lidar points of 5126 Beeler St in the local building grid G -> _pts.npy (u, v, h = z - 19.60).
#   G: origin O = (665.52, -89.78) (OSM footprint centre), rotated TH = 35.2 deg (the lidar ridge and side walls; the
#   OSM rectangle runs at 36.8 deg): u = dx cos + dy sin (+u = NE, along Beeler St), v = -dx sin + dy cos (+v = NW,
#   toward Beeler St, the front).
import json, math, sys
import numpy as np
r = json.load(open('../ref.json'))
P = np.array(r['points']).reshape(-1, 3)
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 35.2
OX, OY = 665.52, -89.78
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
np.save('_pts.npy', np.c_[u, v, P[:, 2] - 19.60])
fp = np.array(r['footprint'][0])
dx, dy = fp[:, 0] - OX, fp[:, 1] - OY
print('OSM footprint u', (dx * c + dy * s).round(2), 'v', (-dx * s + dy * c).round(2))
