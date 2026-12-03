# Prints render_view.py command lines (eye 1.6 m above the DEM) for the facade-check cameras.
# usage: uv run python blender/reference/greek_house_27630032/src/views.py > views.txt
import json, math, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "greek_house_27630032"
d = json.load(open(f"{ROOT}/blender/reference/{SLUG}/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
# name, eye x, y, (z or None = ground+1.6), target x, y, z, lens
V = [
    ("sv_w_morewood_ave", 267, 92, None, 300, 95, 22, 20),
    ("sv_n_drive_205", 316, 113, None, 305, 98, 21, 18),
    ("sv_n_drive_150", 316, 113, None, 330, 96, 22, 18),
    ("sv_n_morewood_pl", 335, 110, None, 322, 96, 23, 20),
    ("sv_e_end", 357, 89, None, 338, 88, 23, 22),
    ("air_s", 305, 35, 60, 315, 88, 22, 30),
    ("air_n", 335, 150, 60, 316, 90, 22, 30),
    ("air_w", 250, 95, 55, 315, 89, 22, 30),
]
out = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/blender/reference/{SLUG}/renders/facades"
for n, ex, ey, ez, tx, ty, tz, lens in V:
    ez = gz(ex, ey) + 1.6 if ez is None else ez
    print(f"{n} --out {out}/{n}.png --eye {ex},{ey},{ez:.2f} --target {tx},{ty},{tz} --lens {lens} --size 1280x720 --hide-ref")
