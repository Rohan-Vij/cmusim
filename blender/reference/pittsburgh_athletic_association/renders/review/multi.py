"""Review renders for pittsburgh_athletic_association (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire pittsburgh_athletic_association
    blender -b blender/pittsburgh_athletic_association.blend --python blender/reference/pittsburgh_athletic_association/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release pittsburgh_athletic_association
Plan coordinates (u, v) are grid G (+43.45 deg, NOTES.md). Eye-level headings are in grid G (0 = +v, from Fifth Ave into
the block; 90 = +u toward Lytton Ave; 270 = toward Bigelow Blvd). Backface culling is on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.45); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/pittsburgh_athletic_association/ref.json"))["dem"]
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
sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = -563.8, 525.2
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 150), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 90 * math.sin(math.radians(h + 180)), cy + 90 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 25), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("fifth_far", -563.8, 488.0, 0, 18, 16)      # across Fifth Ave, square on
eyelvl("fifth", -563.8, 503.5, 0, 28, 16)          # Fifth sidewalk at the door
eyelvl("door", -563.8, 504.5, 0, 8, 24)            # main door close
eyelvl("stair", -560.0, 505.0, 330, -5, 20)        # stair and cheek blocks, oblique
eyelvl("fifth_ne", -528.0, 499.0, 300, 12, 18)     # from the Lytton end along Fifth
eyelvl("corner_s", -604.0, 500.0, 45, 14, 18)      # Fifth x Bigelow corner
eyelvl("bigelow", -612.0, 525.0, 90, 18, 16)       # Bigelow head-on
eyelvl("bigelow_door", -601.0, 530.3, 90, 8, 20)   # Bigelow side door
eyelvl("lytton", -518.0, 525.0, 270, 18, 16)       # Lytton head-on
eyelvl("lytton_door", -529.0, 519.0, 280, 6, 20)   # Lytton side door + balustrade
eyelvl("lytton_n", -530.0, 532.0, 210, 6, 20)      # Lytton landing from the north (the open end)
eyelvl("corner_e", -525.0, 503.0, 315, 14, 18)     # Fifth x Lytton corner
eyelvl("back", -540.0, 548.0, 240, 20, 16)         # NW back, from the Oaklander side
eyelvl("frieze", -540.0, 506.0, 290, 25, 35)       # inscription at the NE end of the belt
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
