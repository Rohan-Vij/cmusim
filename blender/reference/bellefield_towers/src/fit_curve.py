"""Fit the curved SW/S outline of the main body (analysis helper): polar max-radius of the z>38 returns about a centre
inside the plan, excluding the bell tower, smoothed; prints (u, v) vertices for massing.py."""
import math
import numpy as np
exec(open(__file__.replace("fit_curve.py", "_q.py")).read())
CU, CV = -431.0, 383.0
m = (Z > 38) & (V < 384) & (U < -423.4) & ~((U < -441.8) & (V < 369.8)) & (U > -446)
du, dv = U[m] - CU, V[m] - CV
ang = np.degrees(np.arctan2(dv, du))        # -90 = due south (-v), -180/180 = west
r = np.hypot(du, dv)
out = []
for a in np.arange(-178, -40, 3.0):
    k = (ang >= a) & (ang < a + 3)
    if k.sum() > 4:
        out.append((a + 1.5, np.percentile(r[k], 99)))
out = np.array(out)
# 3-bin moving median
sm = out[:, 1].copy()
for i in range(1, len(out) - 1):
    sm[i] = np.median(out[i - 1:i + 2, 1])
for (a, r0), r1 in zip(out, sm):
    u = CU + (r1 + 0.12) * math.cos(math.radians(a)); v = CV + (r1 + 0.12) * math.sin(math.radians(a))
    print(f"a {a:7.1f} r {r0:6.2f} sm {r1:6.2f} -> ({u:8.2f}, {v:7.2f})")
