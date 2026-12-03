"""Independent review renders for greek_house_27630242 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire greek_house_27630242
    blender -b blender/greek_house_27630242.blend --python blender/reference/greek_house_27630242/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release greek_house_27630242
Plan coordinates (u, v) are grid G (-24.2 deg, NOTES.md). Headings in grid G (0 = +v NNE, 90 = +u ESE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-24.2); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/greek_house_27630242/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
HIDE_TERRAIN = "--noterrain" in which
which = [w for w in which if not w.startswith("--")]
for o in bpy.data.collections["REF"].objects:
    o.hide_render = HIDE_TERRAIN or o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 330.0, 138.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 80), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45
    ex, ey = cx + 50 * math.sin(math.radians(h + 180)), cy + 50 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 50), (cx, cy, 21), 40, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, zabs=None):
    x, y = W(u, v); ze = (zabs if zabs is not None else gz(x, y)) + dz
    hd = hdg + math.degrees(TH) * 0  # heading in G
    du, dv = math.sin(math.radians(hd)), math.cos(math.radians(hd))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("mouth", 304.0, 140.3, 90, 4, 16, zabs=19.65)        # Morewood Pl, down the court
eyelvl("court_n", 322.0, 137.0, 20, 8, 14, zabs=19.65)      # court, N bar face
eyelvl("court_s", 322.0, 143.5, 160, 8, 14, zabs=19.65)     # court, S bar face
eyelvl("court_e", 318.0, 140.3, 90, 10, 16, zabs=19.65)     # court E end wall
eyelvl("lot_s", 322.0, 116.0, 15, 8, 16)                    # Delta Gamma lot, S bar S face
eyelvl("lot_se", 330.0, 117.0, 60, 10, 16)                  # lot, pier + terrace door
eyelvl("morewood_w", 300.0, 128.0, 70, 6, 16)               # Morewood Pl, W ends
eyelvl("hill_n", 326.0, 160.0, 190, -6, 16)                 # hill N of the N bar
eyelvl("devon_e", 358.0, 136.0, 270, -4, 16)                # Devon Rd, terrace
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}{'_nt' if HIDE_TERRAIN else ''}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
