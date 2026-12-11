# Street View pixel -> grid G helper for the facade pass (reference only: pixel readings typed in by hand from the
# Chrome viewport, nothing saved). Pinhole model: viewport 1536 x 639, f from the vertical fov in the pano URL, pitch 0.
#   python blender/reference/henry_4626/src/svcal.py
import json, math, sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/pipeline")
from config import to_local

OX, OY, TH = -186.85, 138.495, math.radians(5.31)
c, s = math.cos(TH), math.sin(TH)
W, H = 1536, 639


def G(u, v):
    return np.array([OX + u * c - v * s, OY + u * s + v * c])


def toG(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c


def cam(lat, lon, hdg, vfov):
    x, y = to_local(lon, lat)
    return np.array([x, y]), math.radians(hdg), (H / 2) / math.tan(math.radians(vfov / 2))


def ray(C, hd, f, px):
    fwd = np.array([math.sin(hd), math.cos(hd)])
    rt = np.array([math.cos(hd), -math.sin(hd)])
    return fwd + rt * (px - W / 2) / f, fwd


def proj(C, hd, f, P, zc):
    fwd = np.array([math.sin(hd), math.cos(hd)])
    rt = np.array([math.cos(hd), -math.sin(hd)])
    d = P[:2] - C
    dep = d @ fwd
    return W / 2 + f * (d @ rt) / dep, H / 2 - f * (P[2] - zc) / dep


def on_v(C, hd, f, zc, px, py, v):
    """pixel -> point on the plane v = const (a front-parallel plane): (u, Z)"""
    r, fwd = ray(C, hd, f, px)
    # solve C + k r has G-v == v
    n = np.array([-s, c])                                  # grad of v in world
    k = (v - (-(C[0] - OX) * s + (C[1] - OY) * c)) / (r @ n)
    P = C + k * r
    dep = k                                                # r @ fwd == 1
    return toG(*P)[0], zc + (H / 2 - py) * dep / f


def on_u(C, hd, f, zc, px, py, u):
    """pixel -> point on the plane u = const (the E wall): (v, Z)"""
    r, fwd = ray(C, hd, f, px)
    n = np.array([c, s])
    k = (u - ((C[0] - OX) * c + (C[1] - OY) * s)) / (r @ n)
    P = C + k * r
    return toG(*P)[1], zc + (H / 2 - py) * k / f


if __name__ == "__main__":
    ref = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/ref.json"))
    dem = ref["dem"]

    def dem_at(x, y):
        i = min(max(int((x - dem["x0"]) / dem["cell"]), 0), dem["nx"] - 1)
        j = min(max(int((y - dem["y0"]) / dem["cell"]), 0), dem["ny"] - 1)
        return dem["z"][j * dem["nx"] + i]

    for nm, (lat, lon, hdg, fov, rows) in json.load(open(sys.argv[1])).items():
        C, hd, f = cam(lat, lon, hdg, fov)
        zc = dem_at(*C) + 2.5
        print("==", nm, "cam G", [round(t, 2) for t in toG(*C)], "zc", round(zc, 2), "f", round(f, 1))
        for k, (kind, px, py, plane) in rows.items():
            if kind == "v":
                a, z = on_v(C, hd, f, zc, px, py, plane)
                print(f"  {k:34s} u {a:6.2f}  h {z - 4.92:6.2f}")
            else:
                a, z = on_u(C, hd, f, zc, px, py, plane)
                print(f"  {k:34s} v {a:6.2f}  h {z - 4.92:6.2f}")
