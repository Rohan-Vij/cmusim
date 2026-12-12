# Grid frame G for the Oakland Post Office: rotated TH deg CCW from world.
#   u runs NE (S Bouquet St -> rear), v runs NW (Sennott-side / SE end -> NW side). Bouquet St face is u = min.
import math
import numpy as np
TH = 53.4
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def to_uv(x, y):
    return x * _c + y * _s, -x * _s + y * _c
def G(u, v):
    return (u * _c - v * _s, u * _s + v * _c)
