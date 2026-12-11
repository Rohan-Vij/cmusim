# Street View pixel -> grid G helper for the facade pass (reference only: pixel readings typed in by hand from the
# Chrome viewport 1536 x 639, nothing saved). Pano QoQoPqR4WdwwGQJJHDn2sA (Nov 2024, Forbes Ave, G u 30.0 / v 7.7),
# heading 241, 35y, pitch +15 (105t). Camera fitted (least squares, residual ~10 px) on the porch-roof front corners
# (u 16.2, v -0.40 / 10.40; x 330 / 1010) and the two front downspouts (assumed at u 13.0, v -0.10 / 10.10; x 414 / 951).
#   python blender/reference/forbes_5222_5224/src/svcal.py
import math
import numpy as np
from scipy.optimize import least_squares

obs = [((16.2, -0.4), 330), ((16.2, 10.4), 1010), ((13.0, -0.1), 414), ((13.0, 10.1), 951)]


def proj(p, u, v):
    cu, cv, a, f = p
    fw = np.array([-math.cos(a), -math.sin(a)])
    rt = np.array([-math.sin(a), math.cos(a)])
    d = np.array([u - cu, v - cv])
    return 768 + f * (d @ rt) / (d @ fw)


r = least_squares(lambda p: [proj(p, u, v) - x for (u, v), x in obs] + [(p[0] - 30) * 20, (p[1] - 7.74) * 20],
                  [30, 7.74, 0, 900])
P = r.x
print("camera", P.round(3), "res", np.round(r.fun[:4], 1))


def v_at(x, U):
    lo, hi = -5.0, 15.0
    for _ in range(60):
        m = (lo + hi) / 2
        if proj(P, U, m) < x:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


# readings (x pixel, plane u, label)
rows = [
    (440, 12.9, "L2 win 1 left"), (495, 12.9, "L2 win 1 right"), (610, 12.9, "L2 win 2 left"), (660, 12.9, "L2 win 2 right"),
    (695, 12.9, "L2 win 3 left"), (740, 12.9, "L2 win 3 right"), (860, 12.9, "L2 win 4 left"), (905, 12.9, "L2 win 4 right"),
    (385, 16.0, "5224 encl triple win left"), (525, 16.0, "5224 encl triple win right"),
    (545, 16.0, "5224 door surround left"), (560, 16.0, "5224 door left"), (625, 16.0, "5224 door right"),
    (640, 16.0, "5224 door surround right"), (660, 16.0, "5224 enclosure NW end"),
    (680, 12.9, "5222 door left"), (740, 12.9, "5222 door right"),
    (775, 15.8, "column mid left"), (800, 15.8, "column mid right"), (960, 15.8, "column NW left"), (990, 15.8, "column NW right"),
    (800, 12.9, "5222 win a left"), (850, 12.9, "5222 win a right"), (865, 12.9, "5222 win b left"), (915, 12.9, "5222 win b right"),
    (360, 17.5, "stair A left"), (480, 17.5, "stair A right"), (640, 17.5, "stair B left"), (730, 17.5, "stair B right"),
]
for x, U, lab in rows:
    print(f"  {lab:30s} v {v_at(x, U):6.2f}")
