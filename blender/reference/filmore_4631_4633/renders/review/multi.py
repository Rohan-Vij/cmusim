"""Review renders for filmore_4631_4633 (read-only: never saves the .blend). Adapted from the henry_4612 review.

    node scripts/render-lock.mjs acquire filmore_4631_4633
    blender -b blender/filmore_4631_4633.blend --python blender/reference/filmore_4631_4633/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release filmore_4631_4633
Plan coordinates (u, v) are grid G (NOTES.md: origin (0, 0), +6.08 deg). Eye-level headings are in grid G
(0 = +v, N / away from Filmore St; 90 = +u, E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(6.08); C, S = math.cos(TH), math.sin(TH); OX, OY = 0.0, 0.0
d = json.load(open(ROOT + "/blender/reference/filmore_4631_4633/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-150.0, 74.5)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 5), 35, (1000, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 28), (cx, cy, 4), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_street", -150.5, 56.0, 0, 12, 16)      # across Filmore St, both fronts square on
eyelvl("s_4631", -154.6, 58.5, 355, 12, 18)      # 4631 head-on (NOTES pano V3QE..., heading 355)
eyelvl("s_4633", -147.0, 60.5, 0, 12, 20)        # 4633 head-on
eyelvl("entry_w", -155.0, 63.0, 0, 10, 24)       # 4631 stair, door, SIGN_1
eyelvl("entry_e", -149.0, 65.5, 5, 8, 24)        # 4633 stair, door, SIGN_2
eyelvl("sw", -163.0, 60.0, 35, 10, 18)           # SW: 4631 front + W wall
eyelvl("se", -137.0, 62.0, 320, 10, 18)          # SE: 4633 front + E wall (NOTES pano CaiF..., heading 315)
eyelvl("e_side", -136.0, 76.0, 270, 12, 18)      # E wall square on from the lawn
eyelvl("w_side", -164.0, 74.5, 90, 12, 16)       # W wall, lean-to, chase
eyelvl("ne", -138.0, 88.0, 225, 12, 18)          # rear of 4633 from the NE
eyelvl("rear", -148.0, 90.0, 190, 18, 16)        # rear of both (behind the neighbour's E end)
eyelvl("rear_w", -153.5, 84.5, 180, 25, 14)      # 4631 rear decks close
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
