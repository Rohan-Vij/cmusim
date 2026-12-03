"""Review renders for margaret_morrison_apts (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire margaret_morrison_apts
    blender -b blender/margaret_morrison_apts.blend --python blender/reference/margaret_morrison_apts/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release margaret_morrison_apts
Plan coordinates (u, v) are grid G (+28.5 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the row,
90 = +u ENE, the E lane side). Set NB=1 in the view name suffix "_nb" to keep the REF neighbour buildings visible.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/margaret_morrison_apts/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
REFO = list(bpy.data.collections["REF"].all_objects)
print("REF objects", [o.name for o in REFO])
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 350.0, -600.8
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 30, (1000, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 60 * math.sin(math.radians(h + 180)), cy + 60 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 27), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("w_far", 322.0, -600.8, 90, 6, 22)        # W face square on, from inside the W building (REF hidden)
eyelvl("w_gap_n", 338.5, -578.0, 170, 8, 16)      # W court, N end looking S along the W faces
eyelvl("w_gap_s", 338.5, -620.0, 350, 10, 16)     # W court, S end looking N
eyelvl("w_b_door", 336.5, -592.0, 80, 8, 18)      # W door of B close
eyelvl("e_far", 378.0, -600.8, 270, 6, 22)        # E face square on, from inside the Roselawn row (REF hidden)
eyelvl("e_lane_n", 361.0, -578.0, 190, 8, 16)     # E lane, N end looking S
eyelvl("e_lane_s", 361.5, -621.0, 10, 10, 16)     # E lane, S end looking N
eyelvl("e_c_door", 362.5, -598.0, 280, 6, 18)     # E door of C close
eyelvl("n_alley", 350.0, -579.5, 180, 25, 14)     # N alley looking up the N face of A
eyelvl("s_hill", 350.0, -626.0, 0, 8, 18)         # S hillside looking at E's S face
eyelvl("step_w", 339.0, -596.0, 30, 30, 16)       # W stagger step B/C from below
for n in (which or list(V)):
    base = n[:-3] if n.endswith("_nb") else n
    for o in REFO:
        o.hide_render = not (o.name == "REF_terrain" or n.endswith("_nb"))
    eye, tgt, lens, (w, h) = V[base]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
