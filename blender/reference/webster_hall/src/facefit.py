# facefit.py x1 y1 x2 y2 zlo zhi [band] [step]
#   Rough face line from (x1,y1) to (x2,y2) (world). The OUTSIDE is to the RIGHT of travel. For each `step` slice
#   along the line, takes points with zlo<=z<zhi within `band` m of the line and keeps the outermost one (max
#   right-offset). Fits a line through those extremes (least squares, then 1 pass dropping >0.5 m outliers) and prints
#   the face angle, the fitted offset from the rough line, residual stats, and the fitted end points.
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall/src/_pts.npy")
x1, y1, x2, y2, zlo, zhi = [float(a) for a in sys.argv[1:7]]
band = float(sys.argv[7]) if len(sys.argv) > 7 else 4.0
step = float(sys.argv[8]) if len(sys.argv) > 8 else 1.0
L = math.hypot(x2 - x1, y2 - y1); dx, dy = (x2 - x1) / L, (y2 - y1) / L
rx, ry = dy, -dx  # right normal (outside)
X, Y, Z = P[:, 0] - x1, P[:, 1] - y1, P[:, 2]
t = X * dx + Y * dy; d = X * rx + Y * ry
m = (Z >= zlo) & (Z < zhi) & (np.abs(d) < band) & (t >= 0) & (t <= L)
ts, ds = [], []
for a in np.arange(0, L, step):
    mm = m & (t >= a) & (t < a + step)
    if mm.sum():
        k = np.argmax(d[mm]); ts.append(t[mm][k]); ds.append(d[mm][k])
ts, ds = np.array(ts), np.array(ds)
if len(ts) < 3:
    print("too few", len(ts)); sys.exit()
k, b = np.polyfit(ts, ds, 1)
res = ds - (k * ts + b)
keep = np.abs(res) < 0.5
k, b = np.polyfit(ts[keep], ds[keep], 1)
res = ds - (k * ts + b)
ang = math.degrees(math.atan2(dy, dx) - math.atan(k))
def pt(tt):
    off = k * tt + b
    return (float(round(x1 + dx * tt + rx * off, 2)), float(round(y1 + dy * tt + ry * off, 2)))
print(f"n {len(ts)} kept {keep.sum()} angle {ang:.2f} deg  offset@start {b:+.2f} @end {k*L+b:+.2f}  resid p50abs {np.median(np.abs(res[keep])):.2f} p90abs {np.percentile(np.abs(res[keep]),90):.2f}")
print("fitted line", pt(0), "->", pt(L))
if len(sys.argv) > 9:
    for tt, dd, rr in zip(ts, ds, res):
        print(f"  t {tt:6.1f} d {dd:+6.2f} res {rr:+5.2f}")
