"""Review renders for filmore_4615 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire filmore_4615
    blender -b blender/filmore_4615.blend --python blender/reference/filmore_4615/renders/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release filmore_4615
Plan coordinates (u, v) are grid G (NOTES.md: origin (-223.29, 44.043), +5.79 deg). Eye-level headings are in grid G
(0 = +v, N / away from Filmore St; 90 = +u, E). The sv_* cameras stand at the Street View pano spots (facades.py header).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.79); C, S = math.cos(TH), math.sin(TH); OX, OY = -223.29, 44.043
d = json.load(open(ROOT + "/blender/reference/filmore_4615/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
if "REF" in bpy.data.collections:
    for o in bpy.data.collections["REF"].objects:
        o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(3.4, 3.3)
V = {}
for k in range(0, 360, 90):
    ex, ey = cx + 28 * math.sin(math.radians(k + 180 - 5.79)), cy + 28 * math.cos(math.radians(k + 180 - 5.79))
    V[f"obl{k:03d}"] = ((ex, ey, 26), (cx, cy, 9), 35, (1200, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("sv_front", 1.74, -8.89, 0.8, 12, 14)      # pano ughDN... heading 355
eyelvl("sv_4616", 12.47, -8.79, 325.8, 12, 16)    # pano rVrjo... heading 320
eyelvl("sv_4620", 23.23, -8.71, 305.8, 15, 18)    # pano 69YXJ... heading 300
eyelvl("stoop", 1.5, -5.0, 10, 8, 18)             # stoop, door, bay-1 basement window
eyelvl("rear", 3.5, 20.0, 180, 12, 16)            # rear yard (no Street View: compare Google 3D)
eyelvl("cornice", 3.0, -4.0, 0, 55, 20)           # cornice, brackets, dormers from below
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
