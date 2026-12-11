"""Review renders for ruskin_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire ruskin_hall
    blender -b blender/ruskin_hall.blend --python blender/reference/ruskin_hall/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release ruskin_hall
Plan (u, v): TH 43.6 deg (NOTES.md), u NE along the S wing, v NW. Annex grid (s, t): PH -24.5 deg from (u, v).
Eye-level headings in the plan frame (0 = +v, 90 = +u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.6); C, S = math.cos(TH), math.sin(TH)
PH = math.radians(-24.5); CP, SP = math.cos(PH), math.sin(PH)
d = json.load(open(ROOT + "/blender/reference/ruskin_hall/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def ST(s, t): return (s * CP - t * SP, s * SP + t * CP)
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
CU, CV = -290.0, 596.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy - 0.01, 220), (cx, cy, 0), 40, (1200, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 130 * math.sin(math.radians(h + 180)), cy + 130 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 110), (cx, cy, 25), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1400, 900))
AF = math.degrees(math.atan2(-CP, -SP)) % 360     # plan heading looking at the annex front (toward -s)
eyelvl("w_court", -340.0, 596.4, 90, 16, 12)       # Ruskin Ave, into the W court
eyelvl("main_ent", -326.0, 596.4, 90, 14, 18)      # court walk, the main entrance
eyelvl("steps", -319.5, 592.0, 60, -4, 20)         # landing + steps, low
eyelvl("sw_corner", -338.0, 556.0, 45, 16, 12)     # Ruskin Ave / drive corner
eyelvl("s_wing", -290.0, 552.0, 0, 18, 12)         # from the Music lot, head-on to the S wing
eyelvl("drive_east", -262.0, 566.0, 270, 8, 14)    # along the drive from N Bellefield
eyelvl("service", -273.1, 563.0, 0, 6, 20)         # the service opening
a = ST(-445.0, 420.15); eyelvl("annex_front", a[0], a[1], AF, 20, 12)
a = ST(-465.0, 421.0); eyelvl("annex_door", a[0], a[1], AF, 6, 20)
a = ST(-450.0, 400.0); eyelvl("annex_se", a[0], a[1], AF - 30, 18, 14)
eyelvl("e_court", -262.0, 612.0, 245, 16, 12)      # ISB side, into the E court
eyelvl("n_face", -308.0, 645.0, 180, 18, 12)       # north of the N wing
eyelvl("nw_corner", -340.0, 638.0, 135, 16, 12)
V["roof"] = (W(-335.0, 560.0) + (75.0,), W(-290.0, 600.0) + (41.0,), 22, (1400, 900))
V["sw_close"] = (W(-330.0, 566.0) + (20.0,), W(-318.0, 575.0) + (16.0,), 18, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
