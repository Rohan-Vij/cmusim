"""CPU (Cycles) fallback for render_view.py when the Workbench GL context crashes (never saves the .blend).

    node scripts/render-lock.mjs acquire smith_hall
    blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/render_cpu.py -- \
        <out.png> ex,ey,ez tx,ty,tz lens [<out2.png> ... ]
    node scripts/render-lock.mjs release smith_hall
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects if "REF" in bpy.data.collections else []:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAM_CPU", bpy.data.cameras.new("CAM_CPU"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 3000
world = bpy.data.worlds.new("RC_World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.7, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
scene.world = world
sun = bpy.data.objects.new("RC_Sun", bpy.data.lights.new("RC_Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(215))
scene.collection.objects.link(sun)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 800, 450, 100
scene.view_settings.exposure = -0.5
vec = lambda s: Vector(tuple(float(v) for v in s.split(",")))
for i in range(0, len(argv), 4):
    out, eye, tgt, lens = argv[i], vec(argv[i + 1]), vec(argv[i + 2]), float(argv[i + 3])
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("rendered", out)
