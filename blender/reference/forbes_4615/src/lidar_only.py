# Classify the lidar structure cells (dsm - dem > 2.5, within 6 m of the OSM outline, as verify_against_lidar.py)
# that lie more than 1 m outside the massing plan (upper box + rear towers + terraces above 2 m), by location in G.
import json, math, numpy as np
r = json.load(open('../ref.json'))
OX, OY = -212.136, -45.869
c, s = math.cos(math.radians(1.87)), math.sin(math.radians(1.87))
d, e = r['dsm'], r['dem']
fp = np.array(r['footprint'][0])
def seg_dist(x, y):
    best = 1e9
    for i in range(len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        ab = b - a; t = max(0, min(1, ((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab)))
        best = min(best, math.hypot(a[0] + t * ab[0] - x, a[1] + t * ab[1] - y))
    return best
def inside(x, y):
    k = False
    for i in range(len(fp)):
        (x1, y1), (x2, y2) = fp[i], fp[(i + 1) % len(fp)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: k = not k
    return k
groups = {}
for j in range(d['ny']):
    for i in range(d['nx']):
        x, y = d['x0'] + i, d['y0'] + j
        if not (inside(x, y) or seg_dist(x, y) < 6): continue
        zd, zg = d['z'][j * d['nx'] + i], e['z'][j * d['nx'] + i]
        if zd - zg <= 2.5: continue
        dx, dy = x - OX, y - OY
        u, v = dx * c + dy * s, -dx * s + dy * c
        inb = (-2.45 - 1.5 <= u <= 31.02 + 1.5) and (-0.12 - 1.5 <= v <= 32.6 + 1.5)
        if inb: continue
        key = 'W (u<-3.95)' if u < -3.95 else 'E (u>32.5)' if u > 32.5 else 'N (v>34)' if v > 34 else 'S (v<-1.6)'
        groups.setdefault(key, []).append((round(u, 1), round(v, 1), round(zd, 1), round(zd - zg, 1)))
for k, g in groups.items():
    print(k, len(g))
    for t in g[:60]: print('   u %5.1f v %5.1f dsm %5.1f agl %4.1f' % t)
