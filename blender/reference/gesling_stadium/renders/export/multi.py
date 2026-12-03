"""Export-pass check renders (copy of review/multi.py + gateway views). Review renders for gesling_stadium (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire gesling_stadium
    blender -b blender/gesling_stadium.blend --python blender/reference/gesling_stadium/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release gesling_stadium
Plan coordinates (u, v) are frame G (NOTES.md). Eye-level headings are WORLD headings (0 = north, 90 = east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93); CG, SG = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/gesling_stadium/ref_site.json"))["dem"]
def W(u, v): return (OX + u * CG - v * SG, OY + u * SG + v * CG)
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
V = {}
sx, sy = W(50, -7)                   # grandstand centre
fx, fy = 452.0, -205.0               # stadium centre (field + scoreboard)
V["top_site"] = ((fx, fy - 0.01, 260), (fx, fy, 15), 35, (1100, 1100))
V["top_stand"] = ((sx, sy - 0.01, 120), (sx, sy, 20), 35, (1400, 700))
for k in range(8):
    h = k * 45
    ex, ey = sx + 85 * math.sin(math.radians(h + 180)), sy + 85 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (sx, sy, 22), 35, (1280, 860))
for h in (20, 200):
    ex, ey = fx + 170 * math.sin(math.radians(h + 180)), fy + 170 * math.cos(math.radians(h + 180))
    V[f"site{h:03d}"] = ((ex, ey, 110), (fx, fy, 18), 30, (1400, 860))
def eye(name, x, y, hdg, pitch, lens, dz=1.6, z=None, size=(1280, 720)):
    ze = (gz(x, y) if z is None else z) + dz
    dx, dy = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    c = math.cos(math.radians(pitch))
    V[name] = ((x, y, ze), (x + 30 * dx * c, y + 30 * dy * c, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eye("e_sv2015_h45", 440.0, -246.2, 45, 8, 18)
eye("e_sv2015_h315", 440.0, -246.2, 315, 8, 18)
eye("e_field_stands", *W(50, -40), 16.2, 12, 16)
eye("e_pressbox", *W(50, -22), 16.2, 20, 26)
eye("e_west_end", *W(-14, -16), 70, 8, 18)
eye("e_east_end", *W(112, -16), 250, 10, 18)
eye("e_top_aisle", *W(30, -1.8), 106, -4, 18, z=23.03)
eye("e_rows_close", *W(66, -13), 30, 10, 20)
eye("e_garage_deck", *W(50, 8), 196, -6, 18, z=27.6)
eye("e_scoreboard", 500.0, -215.0, 106, 6, 22)
eye("e_scoreboard_far", *W(50, -12), 120, 4, 30, z=17.6)
eye("e_south_masts", fx, fy + 10, 196, 18, 18)
eye("e_goal_w", 398.0, -183.0, 250, 8, 20)
eye("e_gate_from_track", *W(50.2, -94.5), 196, 6, 22)
eye("e_gate_from_plaza", *W(51.2, -107.5), 16, -4, 22)
eye("e_gate_side", *W(44.0, -99.0), 120, 0, 22)
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
