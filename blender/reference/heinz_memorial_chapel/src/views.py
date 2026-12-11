"""Facade check cameras (plan frame -> shared frame). Prints one line per view: name eye target lens."""
import json, math, sys
import numpy as np
TH = math.radians(43.26); C, S = math.cos(TH), math.sin(TH)
r = json.load(open(sys.argv[1])); d = r["dem"]; Z = np.array(d["z"]).reshape(d["ny"], d["nx"])
def W(u, v): return (u * C - v * S, u * S + v * C)
def g(u, v):
    x, y = W(u, v); i = int(round((x - d["x0"]) / d["cell"])); j = int(round((y - d["y0"]) / d["cell"])); return float(Z[j, i])
V = {  # name: (eye u, v, eye height above ground), (target u, v, z), lens
    "west_front":  ((-431.0, 390.95, 1.6), (-394.0, 390.95, 30.0), 24),
    "portal":      ((-406.0, 389.5, 1.6), (-394.5, 390.95, 11.0), 24),
    "south_transept": ((-373.8, 344.0, 1.6), (-373.8, 382.6, 30.0), 24),
    "north_access": ((-371.0, 418.0, 1.6), (-366.2, 406.4, 10.0), 28),
    "apse_ne":     ((-326.0, 402.0, 1.6), (-353.0, 391.0, 22.0), 24),
}
for k, ((eu, ev, eh), (tu, tv, tz), lens) in V.items():
    ex, ey = W(eu, ev); tx, ty = W(tu, tv)
    ez = g(eu, ev) + eh
    print(k, f"{ex:.2f},{ey:.2f},{ez:.2f}", f"{tx:.2f},{ty:.2f},{tz:.2f}", lens)
