"""Rodef Shalom local grid frame L: origin O = (160, 300) world, rotated TH deg CCW (default 5.05, env TH).
   u runs toward ~E (Botanical garden side), v toward ~N (rear, away from Fifth Ave). x = Ox + u c - v s, y = Oy + u s + v c."""
import math, os
from pathlib import Path
import numpy as np
OX, OY = 160.0, 300.0
TH = float(os.environ.get("TH", "5.05"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
R = Path(__file__).resolve().parents[1]
def to_uv(x, y):
    dx, dy = np.asarray(x) - OX, np.asarray(y) - OY
    return dx * c + dy * s, -dx * s + dy * c
def to_xy(u, v):
    return OX + u * c - v * s, OY + u * s + v * c
def load():
    P = np.load(R / "src/_pts.npy")
    U, V = to_uv(P[:, 0], P[:, 1])
    return U, V, P[:, 2]
