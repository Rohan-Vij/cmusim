"""Edge finder: for bands along one axis, the extreme coordinate of roof points above zmin.
python src/edges.py u|v <band from> <band to> <band step> <search lo> <search hi> <zmin> <zmax> [min|max]"""
import math, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
pts = np.load(D / "src/_pts.npy")
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
u = pts[:, 0] * C + pts[:, 1] * S; v = -pts[:, 0] * S + pts[:, 1] * C; z = pts[:, 2]
ax = sys.argv[1]; b0, b1, bs, lo, hi, zmin, zmax = map(float, sys.argv[2:9]); mode = sys.argv[9] if len(sys.argv) > 9 else "max"
band, other = (v, u) if ax == "u" else (u, v)   # ax = axis along which we find the edge
for b in np.arange(b0, b1, bs):
    m = (band >= b) & (band < b + bs) & (other >= lo) & (other <= hi) & (z >= zmin) & (z <= zmax)
    o = other[m]
    if len(o) == 0: print("%7.1f  -" % b); continue
    s = np.sort(o)
    print("%7.1f n%4d  min %8.2f (2nd %8.2f)  max %8.2f (2nd %8.2f)" % (b, len(o), s[0], s[min(2, len(s)-1)], s[-1], s[max(-3, -len(s))]))
