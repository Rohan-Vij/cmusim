"""Review renders for winthrop_aux (read-only: never saves the .blend). Adapted from the henry_4612 review.

    node scripts/render-lock.mjs acquire winthrop_aux
    blender -b blender/winthrop_aux.blend --python blender/reference/winthrop_aux/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release winthrop_aux
Plan coordinates (u, v) are grid G (NOTES.md: no origin offset, +4.5 deg). Eye-level headings are in grid G
(0 = +v, Winthrop St / N; 90 = +u, E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(4.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/winthrop_aux/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-159.5, 82.5)
V = {}
V["top"] = ((cx, cy + 0.01, 45), (cx, cy, 5), 35, (1000, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 28 * math.sin(math.radians(h + 180)), cy + 28 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 24), (cx, cy, 4), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("w_head", -177.0, 82.0, 90, 10, 20)      # Spring Way parking, W wall head-on (SV heading 86)
eyelvl("nw", -172.0, 95.0, 122, 12, 20)         # Spring Way NW: N wall oblique (SV heading 118)
eyelvl("sw", -172.0, 70.0, 40, 14, 20)          # Spring Way SW (SV heading 40)
eyelvl("n_close", -160.0, 95.5, 180, 16, 16)    # N yard, N wall square on
eyelvl("n_door", -163.0, 93.0, 185, 4, 24)      # N ground floor: door, glazed bay
eyelvl("ne", -149.0, 95.0, 225, 12, 18)         # NE corner
eyelvl("e_yard", -147.5, 85.0, 270, 14, 18)     # E side yard, E wall square on
eyelvl("se", -150.0, 74.5, 320, 14, 18)         # SE, between the E wall and way/543159689
eyelvl("s_diag", -163.0, 69.0, 30, 16, 16)      # S of the diagonal (Filmore yards)
eyelvl("w_close", -168.5, 81.6, 90, 25, 24)     # W window close
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
