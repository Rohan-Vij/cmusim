# Which grid angle makes the roof edges straight?  Select edge strips at TH0=-24, then measure the per-band outermost
# roof point spread (ptp) along each edge in frames rotated about the building centre.
import math, numpy as np
P = np.load("_pts.npy"); z = P[:, 2]
def uv(TH, X, Y):
    c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
    return X * c + Y * s, -X * s + Y * c
u0, v0 = uv(-24, P[:, 0], P[:, 1])
hi = (z > 26.9) & (z < 27.7); lo = (z > 24.4) & (z < 24.9)
edges = {  # name: (mask, band axis is v?, band lo, hi, take min?)
    "E-blk W":  (hi & (u0 > 248) & (u0 < 256), True, 208, 213.5, True),
    "E-blk S":  (hi & (v0 > 205) & (v0 < 210), False, 253, 266, True),
    "E-blk E":  (hi & (u0 > 270), True, 211, 222, False),
    "E-blk N":  (hi & (v0 > 219.5), False, 261, 275, False),
    "W-blk N":  (lo & (v0 > 211), False, 233, 248, False),
    "W-blk W":  (lo & (u0 < 236), True, 199, 214, True),
}
cx, cy = P[:, 0].mean(), P[:, 1].mean()
for TH in np.arange(-27, -20.9, 0.5):
    d = TH + 24
    u, v = uv(d, u0 - 250, v0 - 210)   # rotate in the G0 frame
    row = []
    for nm, (m, bandv, a, b, mn) in edges.items():
        band, ax = (v0, u) if bandv else (u0, v)
        vals = []
        for x in np.arange(a, b, 0.5):
            k = m & (band >= x) & (band < x + 0.5)
            if k.sum() > 3: vals.append(ax[k].min() if mn else ax[k].max())
        row.append(f"{nm} {np.ptp(vals):4.2f}")
    print(f"{TH:6.1f}  " + "  ".join(row))
