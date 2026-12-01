"""Render the Street-View-matched check views of Newell-Simon Hall in ONE background Blender session (never saves).
Hold the render lock around it:
    node scripts/render-lock.mjs acquire newell_simon
    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/views.py -- <outdir> [names...]
    node scripts/render-lock.mjs release newell_simon
Street-level poses are the panos listed in NOTES "Facades" with the eye 1.6 m above the DEM; heading / pitch as in the
Google URLs; the Google pano "90y" field is treated as the vertical field of view.
"""
import json
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
dem = json.load(open(ROOT / "blender/reference/newell_simon/ref.json"))["dem"]


def gz(x, y):
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]


# name: (x, y, eye_above_dem or None, z_abs, heading, pitch, vfov)
VIEWS = {
    "sv_hamerschlag_mid": (-31.9, -213.5, 1.6, None, 40, 20, 90),      # Street View Sep 2023, 346 Hamerschlag Dr
    "sv_hamerschlag_west": (-62.0, -204.0, 1.6, None, 115, 15, 90),    # Street View Sep 2023, under the FMS dock canopy
    "sv_bridge_se": (18.3, -219.4, 1.6, None, 330, 15, 90),            # photosphere Sep 2016 (Field Robotics Center)
    "air_north": (-17.0, -120.5, None, 34.0, 164, -22, 55),           # Google 3D oblique from the Newell Garden
    "air_sw": (-75.0, -225.0, None, 30.0, 60, -18, 55),                # Google 3D oblique from the SW
    "air_east": (63.0, -199.0, None, 30.0, 285, -18, 55),              # Google 3D oblique from the Gates side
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
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 532, 100
scene.render.image_settings.file_format = "PNG"
for n in names:
    x, y, eh, za, hd, pt, fov = VIEWS[n]
    z = za if za is not None else gz(x, y) + eh
    cam.location = (x, y, z)
    cam.rotation_euler = (math.radians(90 + pt), 0, math.radians(-hd))
    cam.data.sensor_height = 24.0
    cam.data.lens = 12.0 / math.tan(math.radians(fov / 2))
    scene.render.filepath = str(out / f"{n}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", n, (round(x, 1), round(y, 1), round(z, 2)))
