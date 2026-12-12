"""Review renders for pitt_alumni_hall (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire pitt_alumni_hall
    blender -b blender/pitt_alumni_hall.blend --python blender/reference/pitt_alumni_hall/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release pitt_alumni_hall
Plan coordinates (u, v) are grid G (+43.45 deg, NOTES.md). Eye-level headings are in grid G (0 = +v, from Fifth Ave into
the block; 90 = +u toward Lytton Ave; 270 = toward Bigelow Blvd). Backface culling is on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/pitt_alumni_hall/ref.json"))["dem"]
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False  # Workbench stencil shadows streak on the open detail meshes; sh.show_cavity = True
sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = -472.1, 536.9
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
eyelvl("fifth_far", -472.0, 490.0, 0, 20, 14)      # across Fifth Ave, square on
eyelvl("fifth", -472.0, 505.5, 0, 30, 14)          # Fifth sidewalk at the stair foot
eyelvl("door", -472.0, 511.0, 0, 10, 24)           # main portal from the terrace walk
eyelvl("stair", -467.5, 513.5, 315, 2, 20)         # upper flight and cheek blocks, oblique
eyelvl("corner_s", -518.0, 503.0, 45, 16, 16)      # Fifth x Lytton corner
eyelvl("lytton", -528.0, 537.0, 90, 22, 14)        # Lytton head-on
eyelvl("lytton_door", -513.0, 527.8, 90, 8, 22)    # Lytton door and stair
eyelvl("lytton_n", -510.0, 540.0, 146, 6, 20)      # Lytton stair from the north
eyelvl("tennyson", -416.0, 537.0, 270, 22, 14)     # Tennyson head-on
eyelvl("tennyson_door", -432.0, 527.8, 270, 6, 22) # Tennyson door and stair
eyelvl("corner_e", -428.0, 503.0, 315, 16, 16)     # Fifth x Tennyson corner
eyelvl("rear", -472.0, 590.0, 180, 18, 14)         # rear lot
eyelvl("rear_dock", -472.8, 574.0, 180, 6, 22)     # annex dock and doors
eyelvl("gable", -522.0, 537.0, 90, 38, 40)         # Lytton pediment close
eyelvl("order", -478.0, 508.0, 0, 45, 30)          # Fifth giant order, capitals and frieze
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
