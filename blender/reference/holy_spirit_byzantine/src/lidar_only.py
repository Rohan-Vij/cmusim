"""what verify counts as lidar-only (approx., plan rects of the massing): python lidar_only.py"""
import json, math
import numpy as np
d = json.load(open('../ref.json')); dsm, dem = d['dsm'], d['dem']
nx, ny, c = dsm['nx'], dsm['ny'], dsm['cell']
DS = np.array(dsm['z']).reshape(ny, nx); DE = np.array(dem['z']).reshape(ny, nx)
th = math.radians(35.2); C, S = math.cos(th), math.sin(th)
fp = np.array(d['footprint'][0])
def pip(x, y):
    r = False; n = len(fp)
    for k in range(n):
        (x1, y1), (x2, y2) = fp[k], fp[(k + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): r = not r
    return r
RECTS = [(185.8, 228.9, 192.65, 206.55), (209.05, 222.85, 186.65, 212.6), (213.5, 218.6, 184.75, 187), (213.1, 218.5, 212.3, 214.55),
         (183.0, 186.1, 193.2, 204.0), (222.65, 228.6, 187.75, 192.85), (222.65, 226.9, 206.35, 210.6)]
def seg_d(p, a, b):
    t = np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9), 0, 1); return np.linalg.norm(a + (b - a) * t - p)
cm, cl, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i * c, dsm['y0'] + j * c
        p = np.array([x, y]); inside = pip(x, y)
        if not inside and min(seg_d(p, fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))) >= 6: continue
        u, v = x * C + y * S, -x * S + y * C
        if any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS): cm.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cl.add((i, j))
        info[(i, j)] = (u, v, DS[j, i], DE[j, i])
dil = lambda s: {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = sorted(cl - dil(cm)); mo = sorted(cm - dil(cl))
print('lidar-only', len(lo), 'model-only', len(mo), 'union', len(cm | cl), 'iou~', 1 - (len(lo) + len(mo)) / len(cm | cl))
for k in sorted(lo, key=lambda k: (round(info[k][0]), info[k][1])):
    u, v, zs, zg = info[k]; print(f'  u={u:6.1f} v={v:6.1f} dsm={zs:5.1f} dem={zg:4.1f}')
