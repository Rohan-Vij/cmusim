"""Facade check cameras (plan frame -> shared frame), at the Street View positions used in the survey.
Prints one line per view: name eye target lens.   uv run python src/views.py ref.json"""
import json, math, sys
import numpy as np
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
r = json.load(open(sys.argv[1])); d = r["dem"]; Z = np.array(d["z"]).reshape(d["ny"], d["nx"])
def W(u, v): return (u * C - v * S, u * S + v * C)
def g(u, v):
    x, y = W(u, v); i = int(round((x - d["x0"]) / d["cell"])); j = int(round((y - d["y0"]) / d["cell"])); return float(Z[j, i])
V = {  # name: (eye u, v, eye height above ground), (target u, v, z), lens
    "fifth_front":   ((-342.5, 237.4, 1.6), (-338.9, 262.4, 38.0), 14),
    "fifth_portals": ((-340.0, 244.0, 1.6), (-338.9, 262.4, 16.0), 24),
    "fifth_craig_se": ((-322.2, 238.0, 1.6), (-345.0, 266.0, 22.0), 18),
    "craig_east":    ((-298.0, 297.7, 1.6), (-317.0, 306.0, 20.0), 16),
    "fifth_dithridge_sw": ((-371.6, 237.8, 1.6), (-345.0, 272.0, 28.0), 18),
}
for k, ((eu, ev, eh), (tu, tv, tz), lens) in V.items():
    ex, ey = W(eu, ev); tx, ty = W(tu, tv)
    ez = g(eu, ev) + eh
    print(k, f"{ex:.2f},{ey:.2f},{ez:.2f}", f"{tx:.2f},{ty:.2f},{tz:.2f}", lens)
