"""Crawford Hall edge fit (uv run python from pipeline/). Fits wall lines of the roof point cloud in grid G:
u = (x-OX) cos TH + (y-OY) sin TH, v = -(x-OX) sin TH + (y-OY) cos TH, origin O = (-738, 216)."""
import json, math, os, sys
from pathlib import Path
import numpy as np
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
np.save(Path(__file__).with_name("_pts.npy"), P)
TH = float(os.environ.get("TH", 43.45)); OX, OY = -738.0, 216.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = (P[:, 0] - OX) * c + (P[:, 1] - OY) * s; V = -(P[:, 0] - OX) * s + (P[:, 1] - OY) * c; Z = P[:, 2]
for ring in r["footprint"]:
    print("OSM ring (u,v):", [(round((x - OX) * c + (y - OY) * s, 2), round(-(x - OX) * s + (y - OY) * c, 2)) for x, y in ring])
def side(name, sel, along, across, lo, hi, step, q):
    xs, ys = [], []
    for a in np.arange(lo, hi, step):
        m = sel & (along >= a) & (along < a + step)
        if m.sum() > 5:
            xs.append(a + step / 2); ys.append(np.percentile(across[m], q))
    xs, ys = np.array(xs), np.array(ys)
    k, b = np.polyfit(xs, ys, 1)
    print("%-10s slope %+.4f (%.2f deg) mid %.2f  ends %.2f/%.2f  resid sd %.3f" % (name, k, math.degrees(math.atan(k)), k * xs.mean() + b, ys[0], ys[-1], np.std(ys - (k * xs + b))))
if __name__ == "__main__":
    main = (Z > 30.5) & (Z < 33) & (U > -40) & (U < 25) & (V > -12) & (V < 12)
    side("NW v max", main, U, V, -26, 16, 2, 99.5)
    side("SE v min", main & (U < 0), U, V, -26, 0, 2, 0.5)
    side("SW u min", main, V, U, -6, 8, 1, 0.5)
    side("NE u max", main & (V > -5), V, U, -5, 8, 1, 99.5)
    up = (Z > 33.8) & (Z < 35) & (U > -40) & (U < 25) & (V > -12) & (V < 12)
    side("UP NW", up, U, V, -22, 12, 2, 99.5)
    side("UP SE", up, U, V, -22, 0, 2, 0.5)
    side("UP SW", up, V, U, -4, 4, 1, 0.5)
    side("UP NE", up, V, U, -4, 4, 1, 99.5)
