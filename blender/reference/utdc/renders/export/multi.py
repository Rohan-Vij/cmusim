"""Export-pass renders for utdc (read-only: never saves the .blend). Adapted from the fifth_4721 review.

    node scripts/render-lock.mjs acquire utdc
    blender -b blender/utdc.blend --python blender/reference/utdc/renders/review/multi.py -- <outdir> [cull] [view ...]
    node scripts/render-lock.mjs release utdc
Plan coordinates (u, v) are grid G (+5.49 deg, NOTES.md). Eye-level headings are in grid G (0 = +v N, 90 = +u E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
CULL = "cull" in which; which = [w for w in which if w != "cull"]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.49); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/utdc/ref.json"))["dem"]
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
sh.show_backface_culling = CULL
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = -333.0, 148.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 120), (cx, cy, 10), 35, (1000, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 60), (cx, cy, 14), 30, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_front", -333.1, 108.0, 0, 20, 14)      # Winthrop St, square-on to the S face
eyelvl("s_doors", -336.5, 117.0, 0, 8, 18)       # close on the S ground storey doors / louvre
eyelvl("sw", -352.0, 110.0, 40, 16, 16)          # SW corner, S + W faces
eyelvl("se", -316.0, 112.0, 320, 16, 16)         # SE, S + E faces
eyelvl("e_gap", -321.5, 118.0, 355, 18, 14)      # E gap looking N along the E face
eyelvl("n_front", -333.1, 186.0, 180, 18, 14)    # Henry St, square-on to the N face
eyelvl("entrance", -328.0, 178.5, 185, 8, 18)    # close on the arch and loading door
eyelvl("ne", -318.0, 186.0, 220, 16, 16)         # NE
eyelvl("nw", -348.0, 186.0, 140, 16, 16)         # NW, N + W faces
eyelvl("w_side", -341.9, 114.0, 2, 22, 14)       # along the W wall from the S
eyelvl("pano", -315.8, 179.6, 240, 14, 14)     # the Nov 2024 Henry St pano spot
eyelvl("portal", -332.4, 177.0, 180, 10, 16)     # into the Henry St portal
V["roof"] = (W(-352.0, 118.0) + (42.0,), W(-333.0, 148.0) + (26.5,), 24, (1280, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{('cull_' if CULL else '') + n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
