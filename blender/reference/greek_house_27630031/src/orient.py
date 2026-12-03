# Orientation fit: for each trial angle, robust edge positions of the main-block roof (z 28.2-28.7) from the
# 2nd/98th-percentile-free extremes per strip; report the spread (straightness) of the S, W and E edges.
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
R = P[(P[:, 2] > 28.2) & (P[:, 2] < 28.7)]
for th in np.arange(-25.0, -21.0, 0.25):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    u = R[:, 0] * c + R[:, 1] * s; v = -R[:, 0] * s + R[:, 1] * c
    c0, s0 = math.cos(math.radians(-23)), math.sin(math.radians(-23))
    u0 = R[:, 0] * c0 + R[:, 1] * s0; v0 = -R[:, 0] * s0 + R[:, 1] * c0
    main = (u0 > 270) & (u0 < 303) & (v0 > 118) & (v0 < 131)
    S = [np.sort(v[main & (u0 >= a) & (u0 < a + 2)])[1] for a in range(275, 297, 2)]   # skip chimney? includes 285-287
    S = [x for a, x in zip(range(275, 297, 2), S) if not (284 <= a <= 287)]
    W = [np.sort(u[main & (v0 >= b) & (v0 < b + 1)])[1] for b in range(120, 131)]
    E = [np.sort(u[main & (v0 >= b) & (v0 < b + 1)])[-2] for b in range(120, 131)]
    print(f"th {th:6.2f}  S sd {np.std(S):.3f} rng {np.ptp(S):.2f}   W sd {np.std(W):.3f}   E sd {np.std(E):.3f}  len {np.median(E)-np.median(W):.2f} W {np.median(W):.2f} E {np.median(E):.2f} S {np.median(S):.2f}")
