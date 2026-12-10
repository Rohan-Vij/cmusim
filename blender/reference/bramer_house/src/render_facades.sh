#!/bin/sh
# Facade comparison renders (WORKBENCH, --hide-ref). Run from the repo root inside the render lock:
#   node scripts/render-lock.mjs acquire bramer_house; sh blender/reference/bramer_house/src/render_facades.sh; \
#   node scripts/render-lock.mjs release bramer_house
# Street View pano (Nov 2017 / Nov 2020) on Morewood Pl at local (344.4, 103.7), DEM 18.2 -> eye z 19.8.
# Street View heading h, pitch p -> target = eye + 50 * (sin h cos p, cos h cos p, sin p); lens from the vertical fov
# at the 1536 x 640 screenshot aspect (lens = 18 / (tan(fov/2) x 2.4)).
B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
OUT=C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/bramer_house/renders/facades  # absolute: render_view resolves relative paths against C:/
r() {  # name eye target lens
  "$B" -b blender/bramer_house.blend --python blender/scripts/render_view.py -- --out "$OUT/$1.png" --eye "$2" \
    --target "$3" --lens "$4" --size 1536x640 --hide-ref 2>&1 | grep -i "error\|saved" | tail -2
}
t() { python -c "import math;h,p=math.radians($1),math.radians($2);print(f'{344.4+50*math.sin(h)*math.cos(p):.2f},{103.7+50*math.cos(h)*math.cos(p):.2f},{19.8+50*math.sin(p):.2f}')"; }
r sv_h80_fov60 344.4,103.7,19.8 "$(t 80 8)" 13.0
r sv_h78_fov22 344.4,103.7,19.8 "$(t 78 10)" 37.5
r sv_h76_chimney 344.4,103.7,19.8 "$(t 76 22)" 33.8
r sv_h62_wwall 344.4,103.7,19.8 "$(t 62 10)" 33.8
# off-street views (no Street View there; the E / N elevations are assumed): court (E), SE, N slope, SW
r court_e 391.73,98.80,26.30 381.70,108.50,28.50 22
r se 381.50,90.10,25.90 375.30,103.60,27.50 22
r north 384.80,123.40,29.20 380.50,115.00,28.00 20
r sw 363.12,97.90,25.70 374.00,103.00,27.50 22
