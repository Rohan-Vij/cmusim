"""Review render (read-only): N door base and step against REF_terrain, WORKBENCH."""
import bpy, math, sys, mathutils
OUT = sys.argv[sys.argv.index("--") + 1]
c, s = math.cos(math.radians(4.5)), math.sin(math.radians(4.5))
W = lambda u, v, z: mathutils.Vector((u * c - v * s, u * s + v * c, z))
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; scene.camera = cam; cam.data.lens = 30
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
for n, eye, tgt in [("door_base", W(-163.2, 93.5, 1.4), W(-164.4, 90.1, 0.5)), ("door_side", W(-161.0, 91.2, 0.9), W(-164.4, 90.3, 0.4))]:
    cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{OUT}/{n}.png"; bpy.ops.render.render(write_still=True); print("rendered", n)
