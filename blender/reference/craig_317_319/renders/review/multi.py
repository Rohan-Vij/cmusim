"""Review renders for craig_317_319 (read-only: never saves the .blend). Adapted from the craig_407 review.

    node scripts/render-lock.mjs acquire craig_317_319
    blender -b blender/craig_317_319.blend --python blender/reference/craig_317_319/renders/review/multi.py -- <outdir> [--ctx] [view ...]
    node scripts/render-lock.mjs release craig_317_319
Grid G: origin (-266.26, 5.73), +5.0 deg (NOTES.md). Eye-level headings are in grid G (0 = +v north, toward Filmore St;
90 = +u east, away from S Craig St). --ctx imports public/models/craig_407.glb (suffix _ctx).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; rest = argv[1:]
CTX = "--ctx" in rest; which = [a for a in rest if a != "--ctx"]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -266.26, 5.73
d = json.load(open(ROOT + "/blender/reference/craig_317_319/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
if CTX:
    bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/craig_407.glb")
    for o in bpy.context.selected_objects:
        if o.name.startswith(("SHADOW_", "COLLIDER_")): o.hide_render = True
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(13.0, 9.7)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 10), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 32 * math.sin(math.radians(h + 180)), cy + 32 * math.cos(math.radians(h + 180))
    V[f"obl_{h:03d}"] = ((ex, ey, 36), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("st_front", -7.9, 7.2, 85, 14, 18)        # Sep 2026 front pano (heading 80 world)
eyelvl("st_front_317", -7.9, 7.2, 101, 10, 30)   # heading 96 fov 45
eyelvl("st_front_319", -7.9, 7.2, 63, 10, 30)    # heading 58 fov 45
eyelvl("st_front_n", -6.0, 30.0, 145, 10, 20)    # from up S Craig (N, across Filmore)
eyelvl("st_front_s", -6.0, -12.0, 40, 12, 20)    # from down S Craig (S)
eyelvl("st_filmore", 12.5, 25.5, 185, 18, 18)    # Filmore pano heading 185
eyelvl("st_filmore_w", 2.0, 26.0, 150, 14, 20)
eyelvl("st_ne", 30.0, 27.0, 225, 12, 20)         # rear from the NE (pano heading 215)
eyelvl("st_rear", 38.0, 9.0, 270, 12, 20)        # rear yard (blocked in reality by way/173059419)
eyelvl("st_terrace", 1.2, 4.5, 95, 12, 18)       # on the terrace, Kohli's shopfront
eyelvl("st_link", 1.2, 9.8, 90, 12, 18)          # stair + link entry
V["air_nw"] = ((W(-25, 40)[0], W(-25, 40)[1], 32), (cx, cy, 10), 28, (1280, 900))
V["air_se"] = ((W(45, -25)[0], W(45, -25)[1], 32), (cx, cy, 10), 28, (1280, 900))
V["air_sw"] = ((W(-25, -22)[0], W(-25, -22)[1], 30), (cx, cy, 10), 28, (1280, 900))
V["cu_dormer"] = ((W(11, 30)[0], W(11, 30)[1], 12), (W(11, 19.4)[0], W(11, 19.4)[1], 13.5), 30, (1280, 720))
V["cu_gableW"] = ((W(-6, 10)[0], W(-6, 10)[1], 15), (W(4.5, 10)[0], W(4.5, 10)[1], 15.5), 22, (1280, 720))
V["cu_south"] = ((W(10, -18)[0], W(10, -18)[1], 20), (W(12, 0)[0], W(12, 0)[1], 16), 26, (1280, 720))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}{'_ctx' if CTX else ''}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
