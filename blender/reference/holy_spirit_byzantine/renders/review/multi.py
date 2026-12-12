"""Review renders for holy_spirit_byzantine (read-only: never saves the .blend). Adapted from the beeler_5111 review.

    node scripts/render-lock.mjs acquire holy_spirit_byzantine
    blender -b blender/holy_spirit_byzantine.blend --python blender/reference/holy_spirit_byzantine/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release holy_spirit_byzantine
Plan coordinates (u, v) are the NOTES.md frame (TH 35.2 deg CCW from east, no origin offset): +u along the nave from the
mosaic (west) front to the east end, +v from the Fifth Ave (south) transept to the north lot. Eye-level headings are in
that frame (0 = +v, 90 = +u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(35.2); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/holy_spirit_byzantine/ref.json"))["dem"]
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
cx, cy = W(214.0, 194.0)
V = {}
V["top"] = ((cx, cy + 0.01, 120), (cx, cy, 10), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 50), (cx, cy, 9), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, dist=30):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + dist * du * math.cos(math.radians(pitch)), v + dist * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + dist * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("sv_s_front", 216.0, 160.0, 0, 12, 20)      # Fifth Ave sidewalk in front of the south transept
eyelvl("sv_s_mid", 198.0, 163.0, 20, 12, 20)       # Fifth Ave, mid-nave
eyelvl("sv_dev", 245.0, 163.0, 320, 10, 20)        # Fifth Ave toward Devonshire: rectory + east end
eyelvl("sv_corner", 166.0, 196.0, 85, 14, 20)      # Fifth / Clyde corner: mosaic front
eyelvl("sv_clyde", 172.0, 218.0, 125, 12, 20)      # Clyde St, NW: nave north side
eyelvl("n_lot", 215.0, 232.0, 180, 12, 20)         # parking lot: north transept front
eyelvl("n_lot_e", 238.0, 222.0, 225, 10, 20)       # lot NE: north sacristy, east end, rectory back
eyelvl("e_side", 252.0, 200.0, 270, 12, 20)        # east of the rectory
eyelvl("s_entry", 216.0, 174.0, 0, 18, 18)         # walk up to the south steps
eyelvl("s_ramp", 232.0, 168.0, 300, 8, 18)         # ramp from the SE
eyelvl("w_entry", 175.0, 199.6, 90, 14, 18)        # west steps, canopy, doors, mosaic
eyelvl("domes", 216.0, 176.0, 0, 30, 40)           # tray, three domes, great window
eyelvl("n_entry", 216.0, 222.0, 180, 10, 20)       # north doors close
eyelvl("rect_front", 236.0, 170.0, 20, 10, 20)     # rectory front door
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
