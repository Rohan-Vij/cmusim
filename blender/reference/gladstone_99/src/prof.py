# Load ref.json lidar points -> src/_pts.npy (x, y, z world) and print a 1 m p90 height-above-DEM map of a window.
#   uv run python blender/reference/gladstone_99/src/prof.py [x0 x1 y0 y1] [stat]
import json, sys, numpy as np, os
D = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(D, '..', 'ref.json'), encoding='utf-8'))
P = np.array(r['points'], dtype=float).reshape(-1, 3)
np.save(os.path.join(D, '_pts.npy'), P)
dem = r['dem']; DZ = np.array(dem['z'], dtype=float).reshape(dem['ny'], dem['nx'])
def dem_at(x, y):
    i = np.clip(((x - dem['x0']) / dem['cell']).astype(int), 0, dem['nx'] - 1)
    j = np.clip(((y - dem['y0']) / dem['cell']).astype(int), 0, dem['ny'] - 1)
    return DZ[j, i]
a = sys.argv[1:]
x0, x1, y0, y1 = (float(v) for v in a[:4]) if len(a) >= 4 else (640, 675, -385, -340)
stat = a[4] if len(a) > 4 else 'p90'
mode = a[5] if len(a) > 5 else 'rel'   # rel = above DEM, abs = z
sel = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[sel]
hz = Q[:, 2] - (dem_at(Q[:, 0], Q[:, 1]) if mode == 'rel' else 0)
print('x', ' '.join(f'{int(x)%100:>4d}' for x in range(int(x0), int(x1))))
for y in range(int(y1) - 1, int(y0) - 1, -1):
    row = []
    for x in range(int(x0), int(x1)):
        m = (Q[:, 0] >= x) & (Q[:, 0] < x + 1) & (Q[:, 1] >= y) & (Q[:, 1] < y + 1)
        if not m.any(): row.append('   .'); continue
        v = hz[m]
        s = {'p90': np.percentile(v, 90), 'p50': np.median(v), 'max': v.max(), 'min': v.min(), 'n': len(v), 'sp': np.percentile(v,90)-np.percentile(v,10)}[stat]
        row.append(f'{s:4.0f}' if stat=='n' else f'{s:4.1f}')
    print(f'{y:4d}', ' '.join(row))
