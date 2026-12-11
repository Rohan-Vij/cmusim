# Street View pixel -> grid G helper for the facade pass (reference only: pixel readings typed by hand from the Chrome
# viewport 1536 x 695, nothing saved). Pinhole, heading from the pano URL, focal fitted on two known wall points.
#   cd pipeline && uv run python ../blender/reference/forbes_5218/src/svmap.py
import math
import sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/pipeline")
from config import to_local

OX, OY, TH = 672.438, -317.176, math.radians(-60.9)
c, s = math.cos(TH), math.sin(TH)
W = 1536


def G(u, v):
    return np.array([OX + u * c - v * s, OY + u * s + v * c])


def px_of(C, hd, f, P):
    fwd = np.array([math.sin(hd), math.cos(hd)])
    rt = np.array([math.cos(hd), -math.sin(hd)])
    d = P - C
    return W / 2 + f * (d @ rt) / (d @ fwd)


def fit(lat, lon, hdg, known):
    """known: [(u, v, px)] -> (C, hd, f) with heading offset + focal fitted"""
    C = np.array(to_local(lon, lat))
    best = None
    for dh in np.arange(-12, 12.01, 0.05):
        hd = math.radians(hdg + dh)
        for f in np.arange(800, 6000, 10):
            e = sum((px_of(C, hd, f, G(u, v)) - p) ** 2 for u, v, p in known)
            if best is None or e < best[0]:
                best = (e, hd, f)
    return C, best[1], best[2], best[0]


def v_on_u(C, hd, f, u, px):
    """v on the wall plane u for pixel px"""
    vs = np.linspace(-5, 20, 2501)
    xs = np.array([px_of(C, hd, f, G(u, v)) for v in vs])
    return vs[np.argmin(abs(xs - px))]


if __name__ == "__main__":
    # SE view: pano QoQoPqR4WdwwGQJJHDn2sA (5221 Forbes, across the street), heading 266, fov 25
    C, hd, f, e = fit(40.4421797, -79.9371697, 266, [(7.45, 14.30, 640), (7.45, 1.35, 420), (5.55, 14.30, 800)])
    print("SE cam", C, math.degrees(hd), f, "err", e)
    for nm, px in [("up1a", 570), ("up1b", 585), ("up2a", 540), ("up2b", 550), ("up3a", 505), ("up3b", 515),
                   ("up4a", 480), ("up4b", 490), ("up5a", 455), ("up5b", 462), ("meter", 625), ("spout", 635)]:
        print(nm, px, round(float(v_on_u(C, hd, f, 7.45, px)), 2))


import json
_ref = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5218/ref.json"))
_d = _ref["dem"]


def dem_at(x, y):
    i = min(max(int((x - _d["x0"]) / _d["cell"]), 0), _d["nx"] - 1)
    j = min(max(int((y - _d["y0"]) / _d["cell"]), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def h_of(C, hd, f, pitch, zc, P, py, H=695):
    """height h (Z - 20.45) at world xy P for pixel row py"""
    fwd = np.array([math.sin(hd), math.cos(hd)])
    dep = (P - C) @ fwd
    ang = math.radians(pitch) + math.atan((H / 2 - py) / f)
    return zc + dep * math.tan(ang) - 20.45
