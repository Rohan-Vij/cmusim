"""Height grid of lidar returns in grid G (rotated TH deg CCW from world). args: stat cell u0 u1 v0 v1 [zmin zmax]"""
import numpy as np, sys, math
TH = math.radians(4.957)
P = np.load('blender/reference/craig_203/src/_pts.npy')
u = P[:, 0]*np.cos(TH)+P[:, 1]*np.sin(TH); v = -P[:, 0]*np.sin(TH)+P[:, 1]*np.cos(TH); z = P[:, 2]
if __name__ == '__main__':
    stat = sys.argv[1]; c = float(sys.argv[2]); u0, u1, v0, v1 = [float(a) for a in sys.argv[3:7]]
    zlo, zhi = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (-99, 99)
    for vv in np.arange(v1-c, v0-c/2, -c):
        row = ''
        for uu in np.arange(u0, u1, c):
            m = (u >= uu) & (u < uu+c) & (v >= vv) & (v < vv+c) & (z >= zlo) & (z < zhi)
            zz = z[m]
            if len(zz) == 0: row += '    .'
            else:
                val = {'min': zz.min(), 'max': zz.max(), 'med': np.median(zz), 'n': len(zz), 'rng': zz.max()-zz.min()}[stat]
                row += '%5.1f' % val
        print('%6.1f' % vv, row)
    print('      '+''.join('%5.0f' % uu if abs(uu-round(uu))<1e-6 else '    ,' for uu in np.arange(u0, u1, c)))
