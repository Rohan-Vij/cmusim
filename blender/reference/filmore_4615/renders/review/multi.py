"""Independent review renders for filmore_4615 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire filmore_4615
    blender -b blender/filmore_4615.blend --python blender/reference/filmore_4615/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release filmore_4615
Grid G (NOTES.md): origin (-223.29, 44.043), +5.79 deg; +u E, +v N (away from Filmore St). h = Z - 4.45.
Oblique names are the world heading the camera looks toward. Eye-level headings are in G (0 = +v).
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
cam = bpy.data.objects.new("CAMR", bpy.data.cameras.new("CAMR")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(3.4, 3.3)
V = {"top": ((cx, cy + 0.01, 40), (cx, cy, 0), 35, (1000, 1100))}
for k in range(0, 360, 45):
    a = math.radians(k)
    ex, ey = cx - 24 * math.sin(a), cy - 24 * math.cos(a)
    V[f"obl{k:03d}"] = ((ex, ey, 24), (cx, cy, 10), 35, (1200, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 900))
eyelvl("front", 3.4, -12.0, 0, 14, 18)        # across Filmore St, head-on
eyelvl("front_sw", -4.0, -9.0, 35, 14, 18)     # from the SW (gap to 311 S. Craig)
eyelvl("front_se", 12.0, -8.8, 320, 14, 18)    # from the SE
eyelvl("entry", 3.0, -5.5, 350, 4, 20)         # stoop, door, basement windows
eyelvl("east", 15.0, 3.3, 270, 15, 16)          # E side wall over the lawn
eyelvl("west", -2.2, -3.0, 20, 40, 14)          # W gap, looking up the W wall
eyelvl("rear", 3.5, 18.0, 180, 12, 18)          # rear yard
eyelvl("deck", 9.5, 12.5, 225, 5, 18)           # rear deck from the NE
eyelvl("eaves", 3.4, -3.5, 0, 60, 18)           # cornice and dormers from below
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
