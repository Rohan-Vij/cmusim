import sys, math, json, numpy as np
r = json.load(open('../ref.json')); c, s = math.cos(math.radians(43.43)), math.sin(math.radians(43.43))
def grid(k):
    d = r[k]; return d, np.array(d['z']).reshape(d['ny'], d['nx'])
(E, ez), (D, dz) = grid('dem'), grid('dsm')
ax, cc, a0, a1, st = sys.argv[1], *map(float, sys.argv[2:6])
for t in np.arange(a0, a1 + 1e-9, st):
    u, v = (cc, t) if ax == 'u' else (t, cc)
    x, y = -776 + u*c - v*s, 132 + u*s + v*c
    i, j = int(round((x - E['x0'])/E['cell'])), int(round((y - E['y0'])/E['cell']))
    print('%s %.1f  dem %.2f dsm %.2f' % ('v' if ax=='u' else 'u', t, ez[j, i], dz[j, i]))
