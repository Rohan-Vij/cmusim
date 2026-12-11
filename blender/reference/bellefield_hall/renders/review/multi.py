"""Review renders for bellefield_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire bellefield_hall
    blender -b blender/bellefield_hall.blend --python blender/reference/bellefield_hall/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release bellefield_hall
Plan (u, v): TH 5.7 deg (NOTES.md), u E along Filmore St, v N. Eye-level headings in the plan frame (0 = +v north, 90 = +u east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/bellefield_hall/ref.json"))["dem"]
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
CU, CV = -450.0, 88.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 200), (cx, cy, 0), 40, (1200, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 110 * math.sin(math.radians(h + 180)), cy + 110 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 12), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1400, 900))
eyelvl("w_front", -512.0, 88.0, 90, 14, 14)       # across S Bellefield Ave, head-on to the portal
eyelvl("sw_corner", -500.0, 50.0, 45, 14, 14)     # Bellefield / Filmore corner
eyelvl("s_front", -450.0, 50.0, 0, 16, 12)        # across Filmore St
eyelvl("se_corner", -402.0, 52.0, 315, 14, 14)    # Filmore / Dithridge corner
eyelvl("e_front", -398.0, 88.0, 270, 16, 12)      # across S Dithridge St
eyelvl("ne_corner", -405.0, 124.0, 225, 14, 14)   # Dithridge / Winthrop corner
eyelvl("n_front", -450.0, 122.0, 180, 18, 12)     # Winthrop St
eyelvl("nw_corner", -500.0, 122.0, 135, 14, 14)   # Bellefield / Winthrop corner
eyelvl("portal", -492.0, 85.0, 77, 22, 18)        # portal from the curb
eyelvl("steps", -486.5, 82.5, 60, -4, 20)         # landing, steps and walk, low
eyelvl("walk_n", -485.0, 101.0, 150, 0, 18)       # approach walk from the north end
eyelvl("svc_door", -437.0, 59.0, 0, 8, 18)        # Filmore St service door
eyelvl("e_arch", -410.0, 84.0, 270, 25, 18)       # Dithridge St arched windows close
V["roof"] = (W(-505.0, 40.0) + (60.0,), W(-445.0, 90.0) + (20.0,), 22, (1400, 900))
V["eave"] = (W(-500.0, 64.0) + (24.0,), W(-470.0, 66.0) + (21.0,), 20, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
