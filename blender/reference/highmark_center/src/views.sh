#!/bin/sh
# Street-level comparison renders (eyes = Street View pano spots, 1.6 m above REF_terrain, headings as in the panos)
# and two overviews. Usage: sh views.sh <outdir> [name...]. Each render holds a render-lock slot.
cd C:/Users/Rohan/Documents/code/2026/cmusim
OUT=$1; shift
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
r() { # name eye target lens
  case " $* " in *) ;; esac
  node scripts/render-lock.mjs acquire highmark_center >/dev/null
  "$B" -b blender/highmark_center.blend --python blender/scripts/render_view.py -- --out "$OUT/$1.png" --eye "$2" --target "$3" --lens "$4" --size 1280x580 --hide-ref 2>&1 | grep -E "rendered|Error"
  node scripts/render-lock.mjs release highmark_center >/dev/null
}
python - "$@" > "$OUT/_views.txt" <<'PY'
import json, math, sys
TH = math.radians(-15.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open("blender/reference/highmark_center/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
V = {  # name: (eye u, v, heading deg, pitch deg (0 = level), lens, eye z or None)
  "sv_mid_105": (405.0, -325.1, 105, 5, 18, None), "sv_mid_60": (405.0, -325.1, 60, 10, 18, None),
  "sv_s_95": (403.0, -375.3, 95, 8, 18, None), "sv_s_135": (403.0, -375.3, 135, 5, 18, None),
  "air_nw": (395.0, -245.0, 145, -28, 24, 75.0), "air_se": (530.0, -440.0, 320, -28, 24, 75.0),
  "court": (466.0, -310.0, 0, -45, 20, 52.0),
}
names = sys.argv[1:] or list(V)
for n in names:
    eu, ev, h, p, lens, ez = V[n]
    x, y = W(eu, ev)
    z = gz(x, y) + 1.6 if ez is None else ez
    dx, dy, dz = math.sin(math.radians(h)) * math.cos(math.radians(p)), math.cos(math.radians(h)) * math.cos(math.radians(p)), math.sin(math.radians(p))
    print(n, f"{x:.2f},{y:.2f},{z:.2f}", f"{x+30*dx:.2f},{y+30*dy:.2f},{z+30*dz:.2f}", lens)
PY
while read n e t l; do r "$n" "$e" "$t" "$l"; done < "$OUT/_views.txt"
