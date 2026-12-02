"""Render the street-level check views of Wean Hall in ONE background Blender session (never saves).
Hold the render lock around it:
    node scripts/render-lock.mjs acquire wean_hall
    blender -b blender/wean_hall.blend --python blender/reference/wean_hall/src/views.py -- <outdir> [names...]
    node scripts/render-lock.mjs release wean_hall
Poses are given in the building grid G (u, v); the eye is 1.6 m above the DEM (street views) or at an absolute
height (obliques). heading is a compass bearing (0 = north, clockwise); pitch in degrees; vfov in degrees.
"""
import json
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
dem = json.load(open(ROOT / "blender/reference/wean_hall/ref.json"))["dem"]
TH = math.radians(-16.0)


def W(u, v):
    return (u * math.cos(TH) - v * math.sin(TH), u * math.sin(TH) + v * math.cos(TH))


def gz(x, y):
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]


# The G axis +v points to compass 16 deg (NNE); facing the north face from the street is compass ~196.
# name: (u, v, eye_above_dem or None, z_abs, heading, pitch, vfov)
VIEWS = {
    "sv_hamerschlag": (17.5, -213.8, 1.6, None, 196, 18, 90),      # Street View Sep 2023, 233 Hamerschlag Dr
    "sv_mall_east": (60.4, -292.5, 1.6, None, 16, 15, 90),         # photosphere Nov 2017 on the mall lawn
    "mall_sw": (14.0, -292.0, 1.6, None, 40, 12, 80),              # mall, entrance corner west of the annex
    "street_north_e": (66.0, -214.0, 1.6, None, 190, 22, 80),      # Hamerschlag Dr at the NSH bridge / north annex
    "air_se": (70.0, -345.0, None, 70.0, 0, -22, 55),              # oblique from the south-east
    "air_nw": (-10.0, -175.0, None, 65.0, 165, -25, 55),           # oblique from the north-west
}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = Path(argv[0]) if argv else Path(".")
names = argv[1:] or list(VIEWS)
scene = bpy.context.scene
cam = bpy.data.objects.new("CAMV", bpy.data.cameras.new("CAMV"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 3000
cam.data.sensor_fit = "VERTICAL"
if "REF" in bpy.data.collections:
    for o in bpy.data.collections["REF"].objects:
        o.hide_render = o.name != "REF_terrain"
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "MATERIAL", True, True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 720, 100
scene.render.image_settings.file_format = "PNG"
for n in names:
    u, v, eh, za, hd, pt, fov = VIEWS[n]
    x, y = W(u, v)
    z = za if za is not None else gz(x, y) + eh
    cam.location = (x, y, z)
    cam.rotation_euler = (math.radians(90 + pt), 0, math.radians(-hd))
    cam.data.sensor_height = 24.0
    cam.data.lens = 12.0 / math.tan(math.radians(fov / 2))
    scene.render.filepath = str(out / f"{n}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", n, (round(x, 1), round(y, 1), round(z, 2)))
