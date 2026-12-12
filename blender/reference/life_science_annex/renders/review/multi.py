"""Review renders for life_science_annex (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire life_science_annex
    blender -b blender/life_science_annex.blend --python blender/reference/life_science_annex/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release life_science_annex
Plan (u, v): TH 43.35 deg (NOTES.md), u NE (toward Langley's E wing), v NW (toward Langley's S wing).
Eye-level headings in the plan frame (0 = +v NW, 90 = +u NE, 180 = -v SE toward Clapp, 270 = -u SW toward Tennyson Ave).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.35); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/life_science_annex/ref.json"))["dem"]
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
CU, CV = -397.0, 587.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy - 0.01, 160), (cx, cy, 0), 40, (1200, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 90 * math.sin(math.radians(h + 180)), cy + 90 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 80), (cx, cy, 20), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1400, 900))
eyelvl("sw_end", -436.0, 583.0, 90, 22, 14)       # Tennyson Ave, head-on to the SW end
eyelvl("s_corner", -430.0, 566.0, 50, 20, 14)     # S corner, Tennyson Ave
eyelvl("court", -397.0, 563.0, 0, 26, 12)         # service court, head-on to the SE face
eyelvl("court_ne", -374.0, 568.0, 250, 18, 14)    # court looking back SW along the SE face
eyelvl("w_corner", -432.0, 607.0, 120, 18, 14)    # W corner: blank SW wall and the stair
eyelvl("stair", -425.0, 602.0, 92, 4, 18)         # stair foot, along the NW face
eyelvl("door", -405.4, 605.5, 180, 8, 18)         # NW egress door from the passage
eyelvl("kiosk", -383.0, 562.0, 300, 6, 18)        # intake kiosk in the court
eyelvl("se_ne_end", -381.0, 565.5, 330, 12, 22)  # NE end of the SE face, base
eyelvl("se_mid", -405.0, 566.0, 0, 35, 16)       # SE face mid, looking up the strips
V["roof_s"] = (W(-430.0, 560.0) + (58.0,), W(-397.0, 587.0) + (34.0,), 22, (1400, 900))
V["roof_n"] = (W(-365.0, 615.0) + (58.0,), W(-397.0, 587.0) + (34.0,), 22, (1400, 900))
V["well"] = (W(-425.0, 571.0) + (40.0,), W(-395.0, 580.0) + (33.0,), 20, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
