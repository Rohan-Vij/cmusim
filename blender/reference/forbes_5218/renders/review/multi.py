"""Review renders for forbes_5218 (read-only: never saves the .blend). Adapted from the beeler_5126 review.

    node scripts/render-lock.mjs acquire forbes_5218
    blender -b blender/forbes_5218.blend --python blender/reference/forbes_5218/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release forbes_5218
Plan coordinates (u, v) are grid G (origin (672.438, -317.176), -60.9 deg, NOTES.md). Eye-level headings are in grid G
(0 = +v NE toward Forbes Ave, 90 = +u SE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-60.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 672.438, -317.176
d = json.load(open(ROOT + "/blender/reference/forbes_5218/ref.json"))["dem"]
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
cx, cy = W(3.8, 7.5)
V = {}
V["top"] = ((cx, cy + 0.01, 62), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 47), (cx, cy, 25), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("front", 3.0, 30.7, 180, 9, 24)          # the head-on Street View pano across Forbes Ave
eyelvl("front_nw", -12.0, 26.0, 150, 9, 22)     # up the street (NW): front + NW gable
eyelvl("front_se", 18.0, 27.0, 215, 9, 22)      # down the street (SE): front + SE gable
eyelvl("porch", 2.0, 22.5, 180, 8, 18)          # foot of the wooden stair: doors, posts, signs
eyelvl("porch_close", 4.6, 18.6, 215, 6, 14)    # by the porch: doors, lamp, rails
eyelvl("stair_se", 6.5, 19.5, 245, 2, 16)       # stair side from the SE (skirt / treads)
eyelvl("se_side", 9.0, 17.5, 183, 10, 16)       # down the SE gap
eyelvl("nw_side", -1.8, 17.5, 177, 10, 16)      # down the NW gap: side door, stoop
eyelvl("rear", 3.8, -14.0, 0, 13, 20)           # back yard
eyelvl("rear_se", 12.0, -9.0, 318, 13, 20)      # back yard from the SE
eyelvl("rear_nw", -6.0, -9.0, 35, 13, 20)       # back yard from the NW: stair
eyelvl("rear_close", 0.5, -6.0, 25, 18, 16)     # rear porch, stair and deck
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
