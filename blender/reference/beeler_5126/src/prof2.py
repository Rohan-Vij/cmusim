import numpy as np
a = np.load('_pts.npy'); u, v, z = a.T
H = 19.6
def edges(mask, coord, lo, hi, zmin):
    k = mask & (z > zmin)
    c = coord[k]
    c = c[(c > lo) & (c < hi)]
    return (round(c.min(), 2), round(c.max(), 2), k.sum()) if len(c) else None
# side edges of main roof per v band
print('main roof u-extent per v band (z>25)')
for v0 in np.arange(-467.5, -477.5, -0.5):
    m = (v < v0) & (v >= v0 - 0.5)
    print(v0, edges(m, u, 474.0, 485.0, 25.0))
print('porch u-extent per v band (22.5<z<24)')
for v0 in np.arange(-463.5, -467.5, -0.5):
    m = (v < v0) & (v >= v0 - 0.5) & (z < 24)
    print(v0, edges(m, u, 474.0, 485.0, 22.5))
print('v extent of roof per u band (z>22.5)')
for u0 in np.arange(475, 484.5, 0.5):
    m = (u >= u0) & (u < u0 + 0.5)
    k = m & (z > 22.5) & (v > -479) & (v < -462)
    vv = v[k]
    kk = m & (z > 25) & (v > -479) & (v < -462)
    print(u0, round(vv.max(), 2), round(vv.min(), 2), 'main', round(v[kk].max(), 2), round(v[kk].min(), 2))
