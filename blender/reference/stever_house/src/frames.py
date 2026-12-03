"""frame helpers: M = main grid (TH 2.2), S = SE wing grid (TH -12.2). usage: frames.py S2M us vs | M2S u v"""
import math, sys
def rot(th):
    return math.cos(math.radians(th)), math.sin(math.radians(th))
def to_w(th, u, v):
    c, s = rot(th); return u * c - v * s, u * s + v * c
def from_w(th, x, y):
    c, s = rot(th); return x * c + y * s, -x * s + y * c
if __name__ == "__main__":
    a, b = float(sys.argv[2]), float(sys.argv[3])
    if sys.argv[1] == "S2M": print("M", [round(t, 2) for t in from_w(2.2, *to_w(-12.2, a, b))])
    else: print("S", [round(t, 2) for t in from_w(-12.2, *to_w(2.2, a, b))])
