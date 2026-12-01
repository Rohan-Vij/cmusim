"""Render the Street View-matched check views of Hamburg Hall in ONE background Blender session (never saves).
Hold the render lock around it:
    node scripts/render-lock.mjs acquire hamburg_hall
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/views.py -- <outdir> [names...]
    node scripts/render-lock.mjs release hamburg_hall
Camera poses = the Street View panos used in NOTES "Facades" (eye = REF DEM + 2.5 m, the Street View camera height;
use 1.6 for pedestrian eye), heading/pitch/fov as in the Google URLs.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
dem = json.load(open(ROOT / "blender/reference/hamburg_hall/ref.json"))["dem"]


def gz(x, y):
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]


# name: (x, y, eye_above_dem or None, z_abs, heading, pitch, hfov)
VIEWS = {
    "sv_forbes_front": (-5.24, -51.1, 2.5, None, 182, 8, 90),          # 4800 Forbes, Nov 2024
    "sv_forbes_portal": (-5.24, -51.1, 2.5, None, 190, 8, 35),
    "sv_west_wall": (-59.9, -109.8, 2.5, None, 40, 20, 100),            # west sidewalk, Sep 2023
    "sv_ww_north_end": (-45.9, -52.7, 2.5, None, 180, 15, 90),          # 4720 Forbes, Nov 2024
    "sv_east_wing": (87.1, -83.2, 2.5, None, 262, 5, 40),               # east path, Jun 2019
    "air_south": (-6.0, -175.0, None, 60.0, 0, -28, 60),
    "air_north": (-6.0, -10.0, None, 50.0, 180, -32, 70),
}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = Path(argv[0]) if argv else Path(".")
names = argv[1:] or list(VIEWS)
scene = bpy.context.scene
cam = bpy.data.objects.new("CAMV", bpy.data.cameras.new("CAMV"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 3000
cam.data.sensor_fit = "HORIZONTAL"
if "REF" in bpy.data.collections:
    for o in bpy.data.collections["REF"].objects:
        o.hide_render = o.name != "REF_terrain"
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "MATERIAL", True, True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 580, 100
scene.render.image_settings.file_format = "PNG"
for n in names:
    x, y, eh, za, hd, pt, fov = VIEWS[n]
    z = za if za is not None else gz(x, y) + eh
    cam.location = (x, y, z)
    # heading: compass (0 = north, 90 = east); pitch up positive
    cam.rotation_euler = (math.radians(90 + pt), 0, math.radians(-hd))
    cam.data.lens = 18.0 / math.tan(math.radians(fov / 2))
    scene.render.filepath = str(out / f"{n}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", n, (round(x, 1), round(y, 1), round(z, 2)))
