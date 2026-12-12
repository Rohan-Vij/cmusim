"""Rodef Shalom edge fits in frame L (frame.py). stdin lines: name axis a0 a1 b0 b1 z0 z1
   -> percentiles (0 1 2 50 98 99 100) of the 'axis' coordinate for points whose other coordinate is in [a0,a1],
   axis coordinate in [b0,b1], z in (z0,z1)."""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from frame import load
U, V, Z = load()
def ext(name, axis, a0, a1, b0, b1, z0, z1):
    A, B = (U, V) if axis == "u" else (V, U)
    m = (B >= a0) & (B <= a1) & (A >= b0) & (A <= b1) & (Z > z0) & (Z < z1)
    if m.sum() < 3:
        print(f"{name:34s} none"); return
    q = np.percentile(A[m], [0, 1, 2, 50, 98, 99, 100])
    print(f"{name:34s} n={m.sum():5d} {axis} " + " ".join(f"{x:7.2f}" for x in q))
for line in sys.stdin:
    p = line.split()
    if len(p) == 8:
        ext(p[0], p[1], *map(float, p[2:]))
