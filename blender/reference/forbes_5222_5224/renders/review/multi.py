"""Review renders for forbes_5222_5224 (read-only: never saves the .blend). Adapted from the Beeler 5126 review.

    node scripts/render-lock.mjs acquire forbes_5222_5224
    blender -b blender/forbes_5222_5224.blend --python blender/reference/forbes_5222_5224/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release forbes_5222_5224
Plan coordinates (u, v) are grid G (origin (684.232, -334.442), +28.95 deg, NOTES.md). +u = ENE toward Forbes Ave,
+v = NW. Eye-level headings are in grid G (0 = +v NW, 90 = +u toward Forbes, 270 = toward the house from the street).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.95); C, S = math.cos(TH), math.sin(TH); OX, OY = 684.232, -334.442
d = json.load(open(ROOT + "/blender/reference/forbes_5222_5224/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(8.5, 5.0)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 46), (cx, cy, 24), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("front", 30.0, 7.7, 265, 8, 22)          # the head-on Street View pano spot across Forbes
eyelvl("front_se", 24.0, -12.0, 320, 8, 20)     # from down Forbes (SE): front + SE gable
eyelvl("front_nw", 24.0, 20.0, 223, 8, 20)      # from up Forbes (NW): front + NW gable
eyelvl("porch", 20.5, 4.5, 270, 8, 16)          # lawn at the foot of the stairs: enclosure, door, stairs, 5222 porch
eyelvl("porch_close", 16.6, 7.6, 235, 4, 14)    # on 5222's open porch looking SE at the door + enclosure side
eyelvl("door5224", 19.0, 3.0, 275, 10, 20)      # 5224 door, stone surround, plaque
eyelvl("se_side", 8.0, -2.9, 10, 18, 14)        # in the 3 m gap to 5228: SE gable, chimney
eyelvl("nw_side", 8.0, 12.4, 170, 18, 14)       # in the 2.5 m gap to 5216: NW gable
eyelvl("rear", -14.0, 5.0, 90, 12, 20)          # rear yard: rear wall, dormer, stoops
eyelvl("rear_se", -10.0, -8.0, 50, 12, 20)      # rear SE corner
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
