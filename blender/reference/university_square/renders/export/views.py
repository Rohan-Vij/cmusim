"""Export-pass check renders (copy of the review multi.py plus the new entrance views) for university_square (read-only: never saves the .blend). Adapted from the fairfax_apartments review.

    node scripts/render-lock.mjs acquire university_square
    blender -b blender/university_square.blend --python blender/reference/university_square/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release university_square
Plan (u, v) is the NOTES.md frame (TH 5.51 deg; +v away from Fifth Ave). Eye-level headings are in that frame
(0 = +v, 90 = +u); world compass bearing B = heading - 5.51.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/university_square/ref.json"))["dem"]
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
CU, CV = -214.0, 295.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 200), (cx, cy, 20), 35, (1400, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 130 * math.sin(math.radians(h + 180)), cy + 130 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 100), (cx, cy, 18), 38, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("sv_mid", -209.0, 243.8, 0, 20, 12)        # pano g5rL1 (Fifth Ave) middle courtyard
eyelvl("sv_east", -199.4, 244.6, 30, 15, 12)       # pano GXSru: E leg end + E courtyard
eyelvl("sv_west", -250.1, 241.4, 350, 18, 12)      # pano 9fhoi: W courtyard + W leg end
eyelvl("entrance", -201.0, 268.0, 15, 6, 20)       # main entrance in the middle courtyard corner
eyelvl("service", -186.0, 252.0, 20, 5, 20)        # E leg end, steel door
eyelvl("craig", -290.0, 285.0, 90, 20, 12)         # W block W face from N Craig St
eyelvl("neville", -142.0, 280.0, 285, 15, 12)      # E block E face from N Neville St
eyelvl("delivery", -147.0, 279.5, 270, 10, 20)     # delivery door, lettering, lamp
eyelvl("north", -214.0, 345.0, 180, 20, 12)        # rear / north yard
eyelvl("ne_arm", -140.0, 345.0, 225, 15, 12)       # NE arm + podium from the NE
eyelvl("nw", -285.0, 320.0, 135, 18, 12)           # NW: W block N face, N leg W
eyelvl("se", -140.0, 250.0, 300, 15, 12)           # SE corner: E block S + E faces
eyelvl("main_w", -248.0, 266.0, 0, 8, 20)           # new main entrance, W courtyard (review defect 1)
eyelvl("main_w_wide", -252.0, 250.0, 5, 16, 13)     # W courtyard from the walk
eyelvl("leg4615", -206.0, 270.0, 75, 6, 18)         # E leg W face: door + glazed panels (review defect 2)
eyelvl("loggia_e", -175.0, 262.0, 330, 30, 16)      # E court loggias + E fin
V["roof"] = (W(-214.0, 255.0) + (75.0,), W(-214.0, 292.0) + (33.0,), 20, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
