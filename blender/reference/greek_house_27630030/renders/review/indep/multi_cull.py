"""Review renders for greek_house_27630030 (read-only: never saves the .blend). Adapted from the Alumni House review.

    node scripts/render-lock.mjs acquire greek_house_27630030
    blender -b blender/greek_house_27630030.blend --python blender/reference/greek_house_27630030/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release greek_house_27630030
Plan coordinates (u, v) are grid G (-23.6 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNE toward the quad,
90 = +u ESE toward Morewood Pl).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-23.6); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/greek_house_27630030/ref.json"))["dem"]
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True; sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 292.0, 183.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 50, (1200, 1000))
for k in range(8):
    h = k * 45
    ex, ey = cx + 65 * math.sin(math.radians(h + 180)), cy + 65 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 65), (cx, cy, 24), 45, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_walk", 296.0, 150.0, 0, 14, 18)      # S walk (toward Forbes): S bay, canopies, entrance
eyelvl("se", 313.0, 156.0, 325, 12, 18)        # SE from Morewood Pl: lean-to, plant room, S block E face
eyelvl("e_mid", 310.0, 183.0, 270, 14, 16)     # Morewood Pl pano 1 spot: whole E face
eyelvl("ne", 308.0, 212.0, 215, 12, 18)        # NE: annexes, timber shed, N face
eyelvl("n", 292.0, 220.0, 180, 12, 18)         # N: N block N face, NW wing
eyelvl("w_quad", 258.0, 184.0, 90, 12, 18)     # Quad lawn W: courtyard, NW bay, centre bay
eyelvl("court", 280.0, 182.0, 100, 18, 14)     # in the courtyard: centre bay porch, N block entrance
eyelvl("sw", 268.0, 152.0, 45, 12, 18)         # SW: S block W end, stacks
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

