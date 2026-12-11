import json, math, numpy as np, sys
d = json.load(open('blender/reference/information_sciences_building/ref.json'))
fp = np.array(d['footprint'][0])
for i in range(len(fp)):
    a, b = fp[i], fp[(i+1) % len(fp)]
    dx, dy = b - a
    print(i, a, b, 'len %.2f ang %.2f' % (math.hypot(dx, dy), math.degrees(math.atan2(dy, dx))))
P = np.array(d['points']).reshape(-1, 3)
np.save('blender/reference/information_sciences_building/src/_pts.npy', P)
print(P.shape, P.min(0), P.max(0))
# height histogram
h, e = np.histogram(P[:, 2], bins=np.arange(14, 50, 0.5))
for c, z in zip(h, e):
    if c > 50: print('%.1f %d' % (z, c))
