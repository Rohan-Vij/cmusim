"""Review renders for fifth_4721 (read-only: never saves the .blend). Adapted from the fifth_clyde review.

    node scripts/render-lock.mjs acquire fifth_4721
    blender -b blender/fifth_4721.blend --python blender/reference/fifth_4721/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release fifth_4721
Plan coordinates (u, v) are grid G (+5.49 deg, NOTES.md). Eye-level headings are in grid G (0 = +v N, 90 = +u E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.49); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/fifth_4721/ref.json"))["dem"]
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
CU, CV = -40.0, 298.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 10), 40, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 55), (cx, cy, 10), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_front", -40.45, 258.0, 0, 14, 16)      # Fifth Ave sidewalk, square-on to the S face
eyelvl("entrance", -40.45, 272.0, 0, 12, 18)     # front walk at the steps
eyelvl("porch", -38.0, 276.5, 330, 22, 16)       # close on the portico, columns, balustrade
eyelvl("sw", -64.0, 268.0, 40, 14, 16)           # SW, front + W face
eyelvl("se", -14.0, 268.0, 320, 14, 16)          # SE, front + E face, SIGN_1, oriel
eyelvl("e_gap", -21.0, 281.0, 350, 14, 14)       # E gap toward Fifth and Clyde, E face + bay window
eyelvl("w_gap", -57.0, 281.0, 8, 14, 14)         # W gap toward Fifth Neville, W face
eyelvl("w_stair", -58.0, 298.0, 40, 18, 16)      # W wall at v 304-311 (lidar landing at 11.2)
eyelvl("nw", -62.0, 326.0, 140, 14, 16)          # NW, rear shed, W-rear block
eyelvl("ne", -16.0, 326.0, 220, 14, 16)          # NE, wing, rear
eyelvl("n_rear", -38.0, 332.0, 180, 12, 16)      # square-on rear
V["roof"] = (W(-60.0, 275.0) + (32.0,), W(-38.0, 298.0) + (17.0,), 24, (1280, 900))   # roof terrace, RTUs, chimney
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/cull_{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
