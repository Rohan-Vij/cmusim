"""fit face direction: for each y-band, edge x = p2/p98 of roof points (z>27); linear fit of x vs y."""
import numpy as np, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy")); X, Y, Z = P.T
def fit(side, y0, y1, xlo, xhi, zlo=27):
    ys, xs = [], []
    for y in np.arange(y0, y1, 0.5):
        m = (Y >= y) & (Y < y + 0.5) & (X > xlo) & (X < xhi) & (Z > zlo)
        if m.sum() < 5: continue
        xs.append(X[m].min() if side == "w" else X[m].max()); ys.append(y + 0.25)
    a, b = np.polyfit(ys, xs, 1); res = np.array(xs) - (a * np.array(ys) + b)
    print(side, y0, y1, "dx/dy %.4f -> %.2f deg" % (a, np.degrees(np.arctan(a))), "resid p50 %.2f" % np.median(abs(res)))
def fity(side, x0, x1, ylo, yhi, zlo=27):
    xs, ys = [], []
    for x in np.arange(x0, x1, 0.5):
        m = (X >= x) & (X < x + 0.5) & (Y > ylo) & (Y < yhi) & (Z > zlo)
        if m.sum() < 5: continue
        ys.append(Y[m].min() if side == "s" else Y[m].max()); xs.append(x + 0.25)
    a, b = np.polyfit(xs, ys, 1); res = np.array(ys) - (a * np.array(xs) + b)
    print(side, x0, x1, "dy/dx %.4f -> %.2f deg" % (a, np.degrees(np.arctan(a))), "resid p50 %.2f" % np.median(abs(res)))
fit("w", 150, 171, 225, 240); fit("w", 115, 145, 225, 240); fit("e", 146, 172, 240, 255); fit("e", 114, 122, 240, 255)
fity("s", 230.5, 237.5, 108, 120); fity("s", 241, 247.5, 108, 120); fity("n", 241, 247.5, 165, 180); fity("n", 230.5, 237.5, 160, 180)
