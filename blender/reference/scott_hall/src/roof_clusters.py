"""Scott Hall rooftop clusters (uv run python from pipeline/). Max-z raster in grid G (TH=-15.5) at RES m;
import warnings; warnings.filterwarnings("ignore")
for each height band, 4-connected components -> bbox (u0,u1,v0,v1), cell count, median / p90 top."""
import json, math, sys
from pathlib import Path
import numpy as np
from collections import deque
TH = -15.5; RES = 0.5
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1 = -72, -12, -272, -224
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
nu, nv = int((u1 - u0) / RES), int((v1 - v0) / RES)
img = np.full((nv, nu), np.nan)
iu = ((U[m] - u0) / RES).astype(int); iv = ((V[m] - v0) / RES).astype(int)
o = np.argsort(Z[m]); img[iv[o], iu[o]] = Z[m][o]
# fill single-cell holes by 3x3 nanmax
pad = np.pad(img, 1, constant_values=np.nan)
nb = np.nanmax(np.stack([pad[1 + dy:nv + 1 + dy, 1 + dx:nu + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]), axis=0)
filled = np.where(np.isnan(img), nb, img)
bands = [float(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [23.8, 25.0, 25.8, 27.0, 28.0, 29.3, 31.5, 40]
minc = int(sys.argv[2]) if len(sys.argv) > 2 else 6
for lo, hi in zip(bands[:-1], bands[1:]):
    mask = (filled >= lo) & (filled < hi)
    seen = np.zeros_like(mask)
    print(f"== band {lo}..{hi}")
    for j in range(nv):
        for i in range(nu):
            if mask[j, i] and not seen[j, i]:
                q = deque([(j, i)]); seen[j, i] = True; cells = []
                while q:
                    y, x = q.popleft(); cells.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < nv and 0 <= xx < nu and mask[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = True; q.append((yy, xx))
                if len(cells) < minc: continue
                ys = np.array([a for a, b in cells]); xs = np.array([b for a, b in cells])
                zz = filled[ys, xs]
                print("  u %.1f..%.1f v %.1f..%.1f  n=%d (%.0f m2, fill %.2f) z med %.2f p90 %.2f" % (
                    u0 + xs.min() * RES, u0 + (xs.max() + 1) * RES, v0 + ys.min() * RES, v0 + (ys.max() + 1) * RES,
                    len(cells), len(cells) * RES * RES, len(cells) / ((np.ptp(xs) + 1) * (np.ptp(ys) + 1)), np.median(zz), np.percentile(zz, 90)))
