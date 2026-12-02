"""Run-length profiles (Margaret Morrison grid frame, TH from env TH (default -15.5)). Cached points in _pts.npy (made from ref.json).
`python runs.py [--step 0.5] [--tol 0.35] [--zmin 19] "u c0 c1 a0 a1" "v c0 c1 a0 a1" ...`
'u c0 c1 a0 a1' walks along u from a0 to a1 over the band v in c0..c1 (p90 z per step), printing runs."""
import json, math, sys
from pathlib import Path
import numpy as np
import os
TH = float(os.environ.get("TH", "-15.5"))
D = Path(__file__).resolve().parent
if not (D / "_pts.npy").exists():
    np.save(D / "_pts.npy", np.array(json.load(open(D.parent / "ref.json"))["points"], dtype=np.float32).reshape(-1, 3))
P = np.load(D / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
args = sys.argv[1:]
opt = {"--step": 0.5, "--tol": 0.35, "--zmin": 19.0}
while args and args[0] in opt:
    opt[args[0]] = float(args[1]); args = args[2:]
st, tol, zmin = opt["--step"], opt["--tol"], opt["--zmin"]
for spec in args:
    ax, *nums = spec.split()
    c0, c1, a0, a1 = map(float, nums)
    A, C = (U, V) if ax == "u" else (V, U)
    sel = (C >= c0) & (C <= c1) & (Z >= zmin)
    As, Zs = A[sel], Z[sel]
    runs = []
    a = a0
    while a < a1 - 1e-9:
        m = (As >= a) & (As < a + st)
        z = float(np.percentile(Zs[m], 90)) if m.sum() else None
        if runs and ((z is None and runs[-1][2] is None) or (z is not None and runs[-1][2] is not None and abs(z - runs[-1][3]) < tol)):
            runs[-1][1] = a + st
            if z is not None:
                runs[-1][4].append(z); runs[-1][3] = z
        else:
            runs.append([a, a + st, z, z, [z] if z is not None else []])
        a += st
    print("== %s:" % spec, " | ".join("%.1f..%.1f %s" % (r_[0], r_[1], ("%.2f" % np.median(r_[4])) if r_[4] else "-") for r_ in runs))
