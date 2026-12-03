"""Independent review renders for greek_house_27630032 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire greek_house_27630032
    blender -b blender/greek_house_27630032.blend --python blender/reference/greek_house_27630032/renders/review/multi.py -- <outdir> [--cull] [view ...]
    node scripts/render-lock.mjs release greek_house_27630032
Plan coordinates (u, v) are grid G (-24.0 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNE toward the
service drive, 90 = +u ESE toward Morewood Pl E, 180 = toward the Quad lawn, 270 = toward Morewood Ave).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; cull = "--cull" in argv; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-24.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/greek_house_27630032/ref.json"))["dem"]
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
sh.show_backface_culling = cull
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 252.0, 209.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 45, (1400, 900))
for k in range(8):
    h = k * 45
    ex, ey = cx + 60 * math.sin(math.radians(h + 180)), cy + 60 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 62), (cx, cy, 22), 40, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("w_ave", 212.0, 206.0, 90, 12, 18)       # Morewood Ave: W end square on
eyelvl("sw_lawn", 222.0, 182.0, 50, 12, 18)     # SW: wing S face and W end
eyelvl("s_lawn", 247.0, 180.0, 0, 14, 16)       # Quad lawn: S courtyard, shed S, E block S
eyelvl("s_court", 246.0, 196.0, 20, 25, 14)     # inside the S courtyard
eyelvl("se_lawn", 285.0, 190.0, 315, 12, 18)    # SE: E block S face and E end
eyelvl("e_end", 292.0, 214.0, 270, 12, 18)      # Morewood Pl E arm: E end
eyelvl("ne_pl", 285.0, 236.0, 225, 10, 18)      # NE: E block N face, N entrance
eyelvl("n_drive", 252.0, 234.0, 180, 12, 16)    # N service drive: chimney, annexes, stair tower
eyelvl("nw_drive", 228.0, 230.0, 135, 12, 18)   # NW: W block N face, W annexes
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
