# eye-level camera spots (frame P -> world, eye 1.6 m over the DEM) for render_view.py
import json, math, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
dem = json.loads((D / "ref.json").read_text())["dem"]
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
W = lambda u, v: (u * c - v * s, u * s + v * c)
def g(u, v):
    x, y = W(u, v); i = int((x - dem["x0"]) / dem["cell"]); j = int((y - dem["y0"]) / dem["cell"])
    i = min(max(i, 0), dem["nx"] - 1); j = min(max(j, 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]
V = {  # name: (eye u, v, dz over grade, target u, v, z)
 "front": (-528, -362, 1.6, -585, -362, 18.0),
 "nw": (-552, -282, 1.6, -600, -315, 16.5),
 "se": (-560, -455, 1.6, -600, -415, 16.5),
 "sw_tfc": (-705, -395, 1.6, -660, -370, 18.0),
 "dome_close": (-548, -350, 1.6, -571, -362.6, 17.0),
 "aerial": (-500, -470, 70, -615, -355, 15),
}
for k, (eu, ev, dz, tu, tv, tz) in V.items():
    ex, ey = W(eu, ev); tx, ty = W(tu, tv)
    print(k, f"{ex:.2f},{ey:.2f},{g(eu, ev) + dz:.2f}", f"{tx:.2f},{ty:.2f},{tz:.2f}")
