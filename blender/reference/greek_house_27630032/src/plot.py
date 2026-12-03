# Render max-z / min-z grids of the lidar points in grid G as PNG (analysis only).
#   python plot.py TH step out.png [u0 u1 v0 v1] [zlo zhi]
import json, math, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "greek_house_27630032"
P = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
TH = float(sys.argv[1]); step = float(sys.argv[2]); out = sys.argv[3]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
fp = np.array(ref["footprint"][0]); fu = fp[:, 0] * c + fp[:, 1] * s; fv = -fp[:, 0] * s + fp[:, 1] * c
if len(sys.argv) > 7:
    u0, u1, v0, v1 = map(float, sys.argv[4:8])
else:
    u0, u1, v0, v1 = fu.min() - 6, fu.max() + 6, fv.min() - 6, fv.max() + 6
zlo, zhi = (float(sys.argv[8]), float(sys.argv[9])) if len(sys.argv) > 9 else (15, 30)
nu, nv = int((u1 - u0) / step), int((v1 - v0) / step)
G = np.full((nv, nu), np.nan)
iu = ((u - u0) / step).astype(int); iv = ((v - v0) / step).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
for a, b, zz in zip(iu[m], iv[m], z[m]):
    if not (G[b, a] >= zz): G[b, a] = zz
fig, ax = plt.subplots(figsize=(16, 16 * nv / nu + 1))
im = ax.imshow(G, origin="lower", extent=(u0, u1, v0, v1), cmap="nipy_spectral", vmin=zlo, vmax=zhi, interpolation="nearest")
ax.plot(list(fu) + [fu[0]], list(fv) + [fv[0]], "w-", lw=1.5)
ax.set_xticks(np.arange(math.ceil(u0), u1, 2)); ax.set_yticks(np.arange(math.ceil(v0), v1, 2)); ax.grid(alpha=0.3)
plt.xticks(rotation=90, fontsize=7); plt.yticks(fontsize=7)
plt.colorbar(im, fraction=0.03); plt.tight_layout(); plt.savefig(out, dpi=80)
