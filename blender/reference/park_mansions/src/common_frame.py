# Building grid for Park Mansions: G rotated TH deg (CCW) from world. u = x cos + y sin, v = -x sin + y cos.
import math
import numpy as np
TH = -19.2
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/park_mansions/src/_pts.npy")


def uvz(th=TH):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return P[:, 0] * c + P[:, 1] * s, -P[:, 0] * s + P[:, 1] * c, P[:, 2]


def to_uv(x, y, th=TH):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return x * c + y * s, -x * s + y * c


def to_xy(u, v, th=TH):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return u * c - v * s, u * s + v * c
