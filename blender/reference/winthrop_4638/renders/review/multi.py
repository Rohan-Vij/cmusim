"""Review renders for winthrop_4638 (read-only: never saves the .blend). Adapted from the beeler_5126 review.

    node scripts/render-lock.mjs acquire winthrop_4638
    blender -b blender/winthrop_4638.blend --python blender/reference/winthrop_4638/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release winthrop_4638
Plan coordinates (u, v) are grid G (origin (-147.47, 86.06), +5.85 deg, NOTES.md). Eye-level headings are in grid G
(0 = +v NNW toward Winthrop St, 90 = +u ENE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.85); C, S = math.cos(TH), math.sin(TH); OX, OY = -147.47, 86.06
d = json.load(open(ROOT + "/blender/reference/winthrop_4638/ref.json"))["dem"]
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
cx, cy = W(5.3, 5.8)
V = {}
V["top"] = ((cx, cy + 0.01, 45), (cx, cy, 0), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 28 * math.sin(math.radians(h + 180)), cy + 28 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 24), (cx, cy, 3), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("front", 5.0, 21.5, 180, 8, 18)          # N side of Winthrop St, square-on
eyelvl("front_ene", 12.5, 19.0, 214, 8, 16)      # facade-pass pano -q_HChadnj2jXe5L1HS8Gg
eyelvl("front_wnw", 2.0, 19.5, 160, 8, 16)      # facade-pass pano eQg4klWy_lVQ7pQDbZE5ag
eyelvl("east", 22.0, 20.5, 225, 8, 16)          # pano juFnjUGe: vestibule E face, E gable
eyelvl("west", -8.0, 21.0, 150, 10, 16)         # pano dobDNl0x: W faces, canopy
eyelvl("entry", 15.0, 10.5, 270, 4, 16)         # the E door, steps and rail from the lower lot side
eyelvl("rear", 4.0, -14.0, 0, 14, 18)           # rear yard: fire escape
eyelvl("rear_e", 18.0, -6.0, 300, 10, 18)       # from S Neville St side (pano WiO3k0NB)
eyelvl("cornice", 1.0, 16.0, 170, 22, 20)       # the W bay's raised cornice
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
