"""Rodef Shalom: lidar height stats inside frame-L rectangles (frame.py). stdin lines: name u0 u1 v0 v1 [zmin]
   -> point count and z percentiles (10 25 50 75 90) of points above zmin (default 8)."""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from frame import load
U, V, Z = load()
for line in sys.stdin:
    p = line.split()
    if len(p) < 5:
        continue
    u0, u1, v0, v1 = map(float, p[1:5]); zmin = float(p[5]) if len(p) > 5 else 8
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z > zmin)
    if m.sum() < 3:
        print(f"{p[0]:18s} none"); continue
    q = np.percentile(Z[m], [10, 25, 50, 75, 90])
    print(f"{p[0]:18s} n={m.sum():5d} " + " ".join(f"{x:6.2f}" for x in q))
