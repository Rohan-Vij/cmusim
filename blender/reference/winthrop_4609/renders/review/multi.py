"""Review renders for winthrop_4609 (read-only: never saves the .blend). Adapted from the Bramer House review.

    node scripts/render-lock.mjs acquire winthrop_4609
    blender -b blender/winthrop_4609.blend --python blender/reference/winthrop_4609/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release winthrop_4609
Plan coordinates (u, v) are grid G (+4.96 deg, NOTES.md). Headings are WORLD headings (0 = north, 90 = east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(4.96); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/winthrop_4609/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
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
CU, CV = -232.0, 129.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 8), 40, (1200, 1000))
for k in range(8):
    h = k * 45
    ex, ey = cx + 38 * math.sin(math.radians(h + 180)), cy + 38 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 8 + 36), (cx, cy, 8), 35, (1280, 900))
def eye(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720)):
    x, y = W(u, v); ze = gz(x, y) + dz
    h, p = math.radians(hdg), math.radians(pitch)
    V[name] = ((x, y, ze), (x + 30 * math.sin(h) * math.cos(p), y + 30 * math.cos(h) * math.cos(p), ze + 30 * math.sin(p)), lens, size)
eye("front", -229.0, 117.0, 355, 8, 12.6)        # SV Nov 2024 head-on pano (fitted)
eye("front_sign", -229.0, 117.0, 20, 2, 60)      # same pano, sign close-up
eye("sw", -240.4, 116.2, 30, 10, 14)             # SV SW oblique
eye("corner", -218.5, 117.1, 330, 10, 14)        # Winthrop / Zebina corner
eye("zebina", -219.5, 129.0, 250, 10, 14)        # Zebina Way, E face
eye("rear", -222.0, 139.0, 205, 8, 14)           # N end of Zebina Way: annex N, vestibule, N block E
eye("alley", -243.5, 118.0, 10, 14, 14)          # W alley looking N
eye("lot", -236.0, 146.0, 175, 12, 16)           # Henry St lot: N face
eye("entr", -229.6, 119.0, 0, 5, 16)             # entrance recess close
x, y = W(-229.0, 128.2); V["step"] = ((x + 8, y - 10, 18.0), (x, y, 10.8), 30, (1200, 800))
x, y = W(-226.0, 131.0); V["annex"] = ((x + 10, y + 8, 16.0), (x, y, 8.5), 30, (1200, 800))
for n in (which or list(V)):
    e, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
