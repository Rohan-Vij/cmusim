"""Height grid of lidar returns in grid G (rotated TH deg CCW from world). args: stat cell u0 u1 v0 v1 [zmin zmax]
stat: min max med n rng p90"""
import numpy as np, sys, math, json, os
TH_DEG = 6.08
TH = math.radians(TH_DEG)
D = 'blender/reference/filmore_4631_4633'
if not os.path.exists(D + '/src/_pts.npy'):
    r = json.load(open(D + '/ref.json'))
    np.save(D + '/src/_pts.npy', np.array(r['points'], dtype=float).reshape(-1, 3))
P = np.load(D + '/src/_pts.npy')
u = P[:, 0]*np.cos(TH)+P[:, 1]*np.sin(TH); v = -P[:, 0]*np.sin(TH)+P[:, 1]*np.cos(TH); z = P[:, 2]
def to_g(x, y):
    return x*math.cos(TH)+y*math.sin(TH), -x*math.sin(TH)+y*math.cos(TH)
if __name__ == '__main__':
    if sys.argv[1] == 'fp':
        r = json.load(open(D + '/ref.json'))
        for x, y in r['footprint'][0]:
            print('%8.3f %8.3f -> u %8.3f v %8.3f' % ((x, y) + to_g(x, y)))
        sys.exit()
    stat = sys.argv[1]; c = float(sys.argv[2]); u0, u1, v0, v1 = [float(a) for a in sys.argv[3:7]]
    zlo, zhi = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (-99, 99)
    for vv in np.arange(v1-c, v0-c/2, -c):
        row = ''
        for uu in np.arange(u0, u1, c):
            m = (u >= uu) & (u < uu+c) & (v >= vv) & (v < vv+c) & (z >= zlo) & (z < zhi)
            zz = z[m]
            if len(zz) == 0: row += '    .'
            else:
                val = {'min': zz.min(), 'max': zz.max(), 'med': np.median(zz), 'n': len(zz), 'rng': zz.max()-zz.min(), 'p90': np.percentile(zz, 90)}[stat]
                row += '%5.1f' % val
        print('%6.1f' % vv, row)
    print('      '+''.join('%5.0f' % uu if abs(uu-round(uu))<1e-6 else '    ,' for uu in np.arange(u0, u1, c)))
