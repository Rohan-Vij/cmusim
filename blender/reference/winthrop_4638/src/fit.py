# Edge percentiles and robust plane fits on _pts.npy (grid G, h above H0 = -1.11) for 4638 Winthrop St.
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/winthrop_4638/src/_pts.npy")
u, v, h = A.T

def sel(u0, u1, v0, v1, h0=-9, h1=99):
    return (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (h >= h0) & (h < h1)

def pct(x, ps=(0, 2, 10, 50, 90, 98, 100)):
    return " ".join("p%d %.2f" % (p, np.percentile(x, p)) for p in ps) + " n %d" % len(x)

def plane(m, it=6, tol=0.08):
    X = np.c_[np.ones(m.sum()), u[m], v[m]]; z = h[m]; w = np.ones(len(z), bool)
    for _ in range(it):
        c, *_ = np.linalg.lstsq(X[w], z[w], rcond=None)
        r = z - X @ c; w = np.abs(r) < max(tol, 2.5 * np.median(np.abs(r[w])))
    return c, w.sum(), np.median(np.abs(r[w]))

print("W edge main+rear (u of returns, v 0.5..8.5, h>7):", pct(u[sel(-2, 3, 0.5, 8.5, 7)]))
print("E edge main (v 4..8.5, h>7):", pct(u[sel(7, 12, 4, 8.5, 7)]))
print("E edge rear (v -0.5..2.8, h>7):", pct(u[sel(4, 10, -1, 2.8, 7)]))
print("notch N edge (v of returns, u 8.5..10, h>7):", pct(v[sel(8.5, 10, -2, 6, 7)]))
print("rear edge v (u 0.5..7.5, h>7):", pct(v[sel(0.5, 7.5, -2.5, 3, 7)]))
print("main front edge v (u 0.5..9.5, h>7):", pct(v[sel(0.5, 9.5, 6, 10.5, 7)]))
print("front section front v (u -0.5..9.5, h 4..7):", pct(v[sel(-0.5, 9.5, 9, 15, 4, 7)]))
print("front section W edge u (v 9.3..12.3, h 4..7):", pct(u[sel(-3, 2, 9.3, 12.3, 4, 7)]))
print("front section E edge u (v 9.3..12.3, h 4..7):", pct(u[sel(7, 13, 9.3, 12.3, 4, 7)]))
print("W low thing (u -2..0, v 0..6):", pct(u[sel(-2, -0.2, 0, 6, 0, 5)]), "|v", pct(v[sel(-2, -0.2, 0, 6, 0, 5)]), "|h", pct(h[sel(-2, -0.2, 0, 6, 0, 5)]))
print("behind rear (v<-1):", pct(h[sel(-2, 12, -4, -1)]), "| u", pct(u[sel(-2, 12, -4, -1)]))
for nm, box in [("front slope", (0.8, 9.2, 6.6, 8.7, 7.5, 9.6)), ("back slope", (0.8, 9.2, 4.2, 6.0, 7.5, 9.6)),
                ("rear roof", (0.5, 7.3, -0.3, 3.2, 7.2, 9)), ("rear roof E (u 7.5..10 v 3..4)", (7.5, 10, 3.0, 4.2, 7.2, 9)),
                ("front sec W (u -1..1.8)", (-0.8, 1.8, 9.4, 12.2, 4, 7)), ("front sec mid (u 2..8.5)", (2.2, 8.5, 9.4, 12.2, 4, 7)),
                ("front sec E (u 8.8..10)", (8.8, 10, 9.4, 12.2, 4, 7))]:
    m = sel(*box)
    c, n, r = plane(m)
    print("%-32s h = %.3f %+.4fu %+.4fv  (%d/%d, %.3f)  slope %.1f deg" % (nm, c[0], c[1], c[2], n, m.sum(), r, np.degrees(np.arctan(np.hypot(c[1], c[2])))))
print("chimney W (u -0.5..1.2, v 5..7.2, h>9.4):", "u", pct(u[sel(-0.5, 1.2, 5, 7.2, 9.45)], (0, 50, 100)), "v", pct(v[sel(-0.5, 1.2, 5, 7.2, 9.45)], (0, 50, 100)), "h", pct(h[sel(-0.5, 1.2, 5, 7.2, 9.45)], (50, 90, 100)))
print("chimney E (u 8.8..11, v 5..7.5, h>9.4):", "u", pct(u[sel(8.8, 11, 5, 7.5, 9.45)], (0, 50, 100)), "v", pct(v[sel(8.8, 11, 5, 7.5, 9.45)], (0, 50, 100)), "h", pct(h[sel(8.8, 11, 5, 7.5, 9.45)], (50, 90, 100)))
print("ridge band h (u 1..9, v 5.9..6.6):", pct(h[sel(1, 9, 5.9, 6.6, 8)]))
# front-section step: per-u median h over v 9.6..11.8
print("front section h by u:")
for uu in np.arange(-1.25, 10.6, 0.5):
    m = sel(uu, uu + 0.5, 9.6, 11.8, 4, 7)
    if m.sum(): print("  u %.2f..%.2f  med %.2f  p90 %.2f  n %d" % (uu, uu + 0.5, np.median(h[m]), np.percentile(h[m], 90), m.sum()))
print("main roof by v (u 1..9):")
for vv in np.arange(-1, 9.5, 0.5):
    m = sel(1, 9, vv, vv + 0.5, 6.5)
    if m.sum(): print("  v %.2f  med %.2f p10 %.2f p90 %.2f n %d" % (vv + 0.25, np.median(h[m]), np.percentile(h[m], 10), np.percentile(h[m], 90), m.sum()))
