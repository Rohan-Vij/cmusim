# Residual of the raw lidar roof returns against the massing roof (planes rebuilt from massing.py's numbers), i.e. the
# fit without the 1 m max-surface DSM's in-cell bias.  uv run python rawcheck.py
import os, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U = dx * c + dy * s; V = -dx * s + dy * c; Z = P[:, 2]
E, RZ = 40.47, 41.85
main = np.minimum.reduce([E + (RZ - E) / 3.30 * (V + 0.70), E + (RZ - E) / 3.41 * (6.01 - V),
                          E + (RZ - E) / 3.90 * (U + 0.98), E + (RZ - E) / 3.03 * (14.85 - U)])
inm = (U > -0.98) & (U < 14.85) & (V > -0.70) & (V < 6.01)
WE, WZ = 40.50, 41.59
wing = np.minimum.reduce([WE + (WZ - WE) / 2.92 * (U + 0.98), WE + (WZ - WE) / 2.78 * (4.72 - U),
                          WE + 0.334 * (8.35 - V)])
inw = (U > -0.98) & (U < 4.72) & (V > 3.0) & (V < 8.35)
model = np.where(inm & inw, np.maximum(main, wing), np.where(inm, main, wing))
inside = (inm | inw)
# keep returns within 0.6 m of the roof (drops canopy above and chimneys); 0.4 m away from the eave edges
edge = (U > -0.6) & (U < 14.45) & (V > -0.3) & ((V < 5.6) | ((U < 4.3) & (V < 7.95)))
r = Z - model
k = inside & edge & (np.abs(r) < 0.6)
a = np.abs(r[k])
print(f'roof returns {k.sum()}  median |res| {np.median(a):.3f}  p95 {np.percentile(a, 95):.3f}  bias {np.median(r[k]):+.3f}')
for nm, m in (('main only', k & inm & ~inw), ('wing', k & inw)):
    print(f'  {nm}: n {m.sum()} median |res| {np.median(np.abs(r[m])):.3f} bias {np.median(r[m]):+.3f}')
