# Raw-point residuals of the massing's main and wing roof faces (planes through the mesh vertices of massing.py),
# and the bias a 1 m max-surface DSM puts on those slopes (cell max minus cell-centre value of the model itself).
import math, numpy as np
U, V, Z = np.load('blender/reference/tech_house/src/_uv.npy').T
TH = 28.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def plane(p, q, r):
    p, q, r = map(np.array, (p, q, r)); n = np.cross(q - p, r - p); return lambda u, v: p[2] - (n[0] * (u - p[0]) + n[1] * (v - p[1])) / n[2]
ze, zr = 30.82, 33.36
main = [plane((396.35, -615.3, ze), (396.35, -604.5, ze), (401.6, -610.32, zr)),     # W
        plane((406.85, -615.3, ze), (406.85, -604.5, ze), (401.6, -610.32, zr)),     # E
        plane((396.35, -615.3, ze), (406.85, -615.3, ze), (401.6, -610.32, zr)),     # S
        plane((396.35, -604.5, ze), (406.85, -604.5, ze), (401.6, -609.77, zr))]     # N
wing = [plane((409.6, -615.1, 27.85), (409.6, -604.35, 27.85), (405.6, -610.35, 28.64)),
        plane((405.6, -604.35, 27.85), (409.6, -604.35, 27.85), (405.6, -608.53, 28.64)),
        plane((405.6, -615.1, 27.85), (409.6, -615.1, 27.85), (405.6, -610.35, 28.64))]
mz = lambda P, u, v: np.min([f(u, v) for f in P], axis=0)
m = (U > 396.6) & (U < 406.6) & (V > -615.0) & (V < -604.8) & (Z > 30.5) & (Z < 33.6)
m &= ~((U > 401.9) & (U < 403.2) & (V > -611.6) & (V < -609.8)) & ~((U < 400.8) & (V > -611.3) & (V < -608.9))
r = mz(main, U[m], V[m]) - Z[m]
print('main roof: n %d  median %.3f  median|r| %.3f  p95|r| %.3f' % (m.sum(), np.median(r), np.median(abs(r)), np.percentile(abs(r), 95)))
m = (U > 406.9) & (U < 409.5) & (V > -615.0) & (V < -604.5) & (Z > 27.5) & (Z < 29.1)
r = mz(wing, U[m], V[m]) - Z[m]
print('wing roof: n %d  median %.3f  median|r| %.3f  p95|r| %.3f' % (m.sum(), np.median(r), np.median(abs(r)), np.percentile(abs(r), 95)))
# DSM max-surface bias on the main slopes: 1 m world-aligned cells
b = []
for x in np.arange(637.5, 652.5, 1.0):
    for y in np.arange(-351.5, -336.5, 1.0):
        xs, ys = np.meshgrid(np.linspace(x - 0.5, x + 0.5, 11), np.linspace(y - 0.5, y + 0.5, 11))
        uu, vv = xs * c + ys * s, -xs * s + ys * c
        if not ((uu > 397.5) & (uu < 405.5) & (vv > -614) & (vv < -606)).all(): continue
        zz = mz(main, uu, vv); b.append(zz.max() - mz(main, x * c + y * s, -x * s + y * c))
print('DSM max-cell bias on the main hip: n %d median %.3f' % (len(b), np.median(b)))
