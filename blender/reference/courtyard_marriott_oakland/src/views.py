# eye/target pairs (world) for the Street View comparison renders; prints render_view.py arg strings
import json, math, sys
r = json.load(open(sys.argv[1])); d = r['dem']
c, s = math.cos(math.radians(43.43)), math.sin(math.radians(43.43))
G = lambda u, v: (-776 + u * c - v * s, 132 + u * s + v * c)
def gz(x, y):
    i = min(max(int(round((x - d['x0']) / d['cell'])), 0), d['nx'] - 1); j = min(max(int(round((y - d['y0']) / d['cell'])), 0), d['ny'] - 1)
    return d['z'][j * d['nx'] + i]
V = {'sw_lytton': ((-42, -23), (-16, -23, 24)), 'drive': ((-25, 8), (0, 6.5, 14.5)), 'ne_drive': ((25, 0), (-5, 4, 17)),
     'ne_lot': ((25, -55), (-2, -42, 18)), 'wing_n': ((0, 56), (0, 40, 20)), 'lytton_nw': ((-42, 10), (-16, 4, 18)),
     'restaurant': ((-38, -30), (-29, -20, 13))}
for k, ((eu, ev), (tu, tv, tz)) in V.items():
    ex, ey = G(eu, ev); tx, ty = G(tu, tv)
    print(k, f"{ex:.2f},{ey:.2f},{gz(ex, ey) + 1.6:.2f}", f"{tx:.2f},{ty:.2f},{tz:.2f}")
