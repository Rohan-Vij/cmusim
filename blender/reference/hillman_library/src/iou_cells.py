"""Classify the IoU disagreement cells (approximation of verify_against_lidar.py, using the plan rings in _plan.json).
Usage: python blender/reference/hillman_library/src/iou_cells.py"""
import json, math, numpy as np


class MP:
    def __init__(self, ring): self.r = np.asarray(ring, float)
    def contains_points(self, P):
        x, y = P[:, 0], P[:, 1]; r = self.r; n = len(r); ins = np.zeros(len(P), bool)
        for i in range(n):
            x1, y1 = r[i]; x2, y2 = r[(i + 1) % n]
            c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
            ins ^= c
        return ins
from scipy import ndimage
R = 'blender/reference/hillman_library/'
ref = json.load(open(R + 'ref.json')); plan = json.load(open(R + 'src/_plan.json'))
d, g = ref['dsm'], ref['dem']; nx, ny = d['nx'], d['ny']
Z = np.array(d['z']).reshape(ny, nx); G = np.array(g['z']).reshape(ny, nx)
xs = d['x0'] + np.arange(nx) * d['cell']; ys = d['y0'] + np.arange(ny) * d['cell']
X, Y = np.meshgrid(xs, ys); pts = np.c_[X.ravel(), Y.ravel()]
fp = MP(ref['footprint'][0]); inside = fp.contains_points(pts).reshape(ny, nx)
near = ndimage.binary_dilation(inside, iterations=6)
model = np.zeros((ny, nx), bool)
for k, ring in plan.items():
    model |= MP(ring).contains_points(pts).reshape(ny, nx)
lid = (Z - G > 2.5) & near
mod = model & near
TH = math.radians(18.95); C, S = math.cos(TH), math.sin(TH)
lo = lid & ~ndimage.binary_dilation(mod, structure=np.ones((3, 3)))
mo = mod & ~ndimage.binary_dilation(lid, structure=np.ones((3, 3)))
print('lidar-only', lo.sum(), 'model-only', mo.sum(), 'union', (lid | mod).sum())
for name, M in (('lidar-only', lo), ('model-only', mo)):
    L, n = ndimage.label(M, structure=np.ones((3, 3)))
    for k in range(1, n + 1):
        jj, ii = np.nonzero(L == k)
        if len(jj) < 4: continue
        u = xs[ii] * C + ys[jj] * S; v = -xs[ii] * S + ys[jj] * C
        print(f'{name} n{len(jj):4d} u {u.min():7.1f}..{u.max():7.1f} v {v.min():6.1f}..{v.max():6.1f} dsm med {np.median(Z[jj,ii]):5.1f} dem {np.median(G[jj,ii]):4.1f} inOSM {inside[jj,ii].mean():.2f}')
