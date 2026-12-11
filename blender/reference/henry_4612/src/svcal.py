# Street View self-calibration for the facade pass (reference only: pixel readings typed in by hand, no imagery saved).
# Fits the camera xy (f from the 60 deg vertical fov, heading from the pano URL) on the wall corners, then maps pixel
# readings on a wall plane to grid G (u along the wall, h = Z - 6.60).
import json, math, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/pipeline")
from config import to_local
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/henry_4612/ref.json"))
dem = ref["dem"]
def dem_at(x, y):
    i = min(max(int((x - dem["x0"]) / dem["cell"]), 0), dem["nx"] - 1)
    j = min(max(int((y - dem["y0"]) / dem["cell"]), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]
OX, OY, TH = -245.064, 131.335, math.radians(4.96)
c, s = math.cos(TH), math.sin(TH)
G = lambda u, v: np.array([OX + u * c - v * s, OY + u * s + v * c])
def toG(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c
W, H = 1536, 639

def cam(lat, lon, hdg, f):
    x, y = to_local(lon, lat)
    return np.array([x, y]), math.radians(hdg), f

def proj(C, hd, f, P, zc):
    fwd = np.array([math.sin(hd), math.cos(hd)]); rt = np.array([math.cos(hd), -math.sin(hd)])
    d = P[:2] - C
    depth = d @ fwd
    return W / 2 + f * (d @ rt) / depth, H / 2 - f * (P[2] - zc) / depth, depth

def fit(lat, lon, hdg, f, pts):
    """pts: [(world xy, px x)] -> camera xy fitted (start at the pano position)"""
    C0, hd, f = cam(lat, lon, hdg, f)
    def res(p):
        C = C0 + p[:2]
        return [proj(C, hd + p[2], f, np.array([*P, 0]), 0)[0] - px for P, px in pts] + list(p[:2] * 0.3)
    r = least_squares(res, [0, 0, 0])
    return C0 + r.x[:2], hd + r.x[2], f

def on_wall(C, hd, f, zc, px, py, a, b):
    """ray through pixel (px, py) meets the vertical wall plane through world xy a->b: returns (s along a->b, Z)"""
    fwd = np.array([math.sin(hd), math.cos(hd)]); rt = np.array([math.cos(hd), -math.sin(hd)])
    ray = fwd + rt * (px - W / 2) / f
    a, b = np.array(a), np.array(b)
    t_ = (b - a) / np.linalg.norm(b - a)
    n = np.array([t_[1], -t_[0]])
    k = ((a - C) @ n) / (ray @ n)
    P = C + ray * k
    depth = k
    return (P - a) @ t_, zc + (H / 2 - py) * depth / f
