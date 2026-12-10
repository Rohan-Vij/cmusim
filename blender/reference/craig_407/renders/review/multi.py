"""Review renders for craig_407 (read-only: never saves the .blend). Adapted from the beeler_5126 review.

    node scripts/render-lock.mjs acquire craig_407
    blender -b blender/craig_407.blend --python blender/reference/craig_407/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release craig_407
Plan coordinates (u, v) are grid G (origin (-266.0, -8.75), +5.0 deg, NOTES.md). Eye-level headings are in grid G
(0 = +v north, 90 = +u east, away from S Craig St).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -266.0, -8.75
d = json.load(open(ROOT + "/blender/reference/craig_407/ref.json"))["dem"]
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
cx, cy = W(20.3, 6.6)
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 10), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 40 * math.sin(math.radians(h + 180)), cy + 40 * math.cos(math.radians(h + 180))
    V[f"obl_{h:03d}"] = ((ex, ey, 42), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("st_front", -13.0, 6.6, 90, 10, 20)       # across S Craig St (404 S Craig pano spot)
eyelvl("st_front_n", -10.0, 26.0, 130, 8, 20)    # from up the street (N)
eyelvl("st_front_s", -10.0, -14.0, 55, 8, 20)    # from down the street (S), Grapow side
eyelvl("st_door", -4.0, 12.0, 95, 12, 22)        # the entrance bay close
eyelvl("st_ribbon", -3.0, 3.0, 80, 2, 18)        # ribbon window, sign, rail
eyelvl("st_rear", 60.0, 6.6, 270, 8, 20)         # from the Flossie Way lot (E)
eyelvl("st_rear_ne", 55.0, 22.0, 240, 8, 20)
eyelvl("st_passage", 22.0, 15.6, 95, 15, 14)     # N passage looking east
V["air_sw"] = ((W(-30, -35)[0], W(-30, -35)[1], 40), (cx, cy, 10), 28, (1280, 900))
V["air_ne"] = ((W(60, 45)[0], W(60, 45)[1], 40), (cx, cy, 10), 28, (1280, 900))
V["cu_canopy"] = ((W(-1.5, 12.2)[0], W(-1.5, 12.2)[1], 6.4), (W(1, 12.2)[0], W(1, 12.2)[1], 8.3), 20, (1280, 720))
V["cu_roof_sw"] = ((W(-3, -6)[0], W(-3, -6)[1], 20), (W(12, 4)[0], W(12, 4)[1], 14), 24, (1280, 720))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
