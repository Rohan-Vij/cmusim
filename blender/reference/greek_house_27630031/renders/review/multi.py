"""Review renders for greek_house_27630031 (read-only: never saves the .blend). Adapted from the Alumni House review.

    node scripts/render-lock.mjs acquire greek_house_27630031
    blender -b blender/greek_house_27630031.blend --python blender/reference/greek_house_27630031/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release greek_house_27630031
Plan coordinates (u, v) are grid G (-24.3 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNE toward the quad,
90 = +u ESE toward Morewood Pl).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-24.3); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))["dem"]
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
CU, CV = 284.0, 136.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 20), 50, (1200, 800))
for k in range(8):
    h = k * 45
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 60), (cx, cy, 22), 45, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_lot", 284.0, 108.0, 0, 12, 18)        # front lot, S front square on
eyelvl("s_close", 284.0, 118.0, 0, 20, 16)      # front close: chimney, windows, basement
eyelvl("sw", 262.0, 116.0, 40, 12, 18)          # SW: W lean-to and W bay
eyelvl("se", 306.0, 118.0, 320, 12, 18)         # SE from Morewood Pl: E end wall, E lean-to
eyelvl("e_plaza", 300.0, 142.5, 300, 10, 16)    # E plaza: storefront, entrance, canopy
eyelvl("e_far", 312.0, 140.0, 270, 10, 18)      # E side from Morewood Pl
eyelvl("n_quad", 284.0, 168.0, 180, 10, 18)     # quad: rear N face
eyelvl("nw", 262.0, 160.0, 135, 10, 18)         # NW corner
eyelvl("w_gap", 262.5, 133.0, 80, 22, 16)       # W gap: W end wall + W lean-to
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
