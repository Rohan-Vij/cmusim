"""Section through the lidar in the plan frame. python src/sec.py u|v <fixed> <halfwidth> <from> <to> [step]
prints, per bin along the other axis: count, max, p90, p50, min."""
import math, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
pts = np.load(D / "src/_pts.npy")
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
u = pts[:, 0] * C + pts[:, 1] * S; v = -pts[:, 0] * S + pts[:, 1] * C; z = pts[:, 2]
ax, fixed, hw, a0, a1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
step = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
f, o = (u, v) if ax == "u" else (v, u)
m = np.abs(f - fixed) <= hw
for b in np.arange(a0, a1, step):
    k = m & (o >= b) & (o < b + step)
    zz = z[k]
    if len(zz) == 0:
        print("%7.1f   -" % b); continue
    print("%7.1f %4d  max %6.2f p90 %6.2f p50 %6.2f min %6.2f" % (b, len(zz), zz.max(), np.percentile(zz, 90), np.median(zz), zz.min()))
