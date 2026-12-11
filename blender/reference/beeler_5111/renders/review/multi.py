"""Review renders for beeler_5111 (read-only: never saves the .blend). Adapted from the beeler_5126 review.

    node scripts/render-lock.mjs acquire beeler_5111
    blender -b blender/beeler_5111.blend --python blender/reference/beeler_5111/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release beeler_5111
Plan coordinates (u, v) are grid G (origin (597.25, -79.822), +30.5 deg, NOTES.md). Eye-level headings are in grid G
(0 = +v NW away from Beeler St, 90 = +u NE); grid heading = Street View heading + 30.5.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(30.5); C, S = math.cos(TH), math.sin(TH); OX, OY = 597.25, -79.822
d = json.load(open(ROOT + "/blender/reference/beeler_5111/ref.json"))["dem"]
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
cx, cy = W(-0.9, 0.2)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 46), (cx, cy, 24), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("svA", 3.9, -20.4, 355.5, 9, 24)        # Street View pano A (heading 325): bay, garage
eyelvl("svB", -6.3, -23.2, 14.5, 7, 24)        # pano B (heading 341-347): front door, stoop, numerals
eyelvl("svC", -14.0, -21.0, 35.5, 7, 22)       # pano C (heading 5): picture window, wing SW wall, chimney
eyelvl("door", -4.0, -9.5, 0, 7, 18)           # walk up to the stoop: door, quoins, rail, sign
eyelvl("garage", 2.1, -10.0, 0, 9, 18)         # drive: garage door, block base, bay
eyelvl("ne_drive", 7.0, -8.0, 340, 8, 18)      # up the NE drive
eyelvl("ne_side", 10.0, 0.3, 270, 9, 18)       # NE gable square-on
eyelvl("sw_side", -13.0, -0.5, 90, 9, 18)      # SW: wing wall, rear-half wall, chimney
eyelvl("rear", 0.0, 14.0, 180, 10, 20)         # rear yard
eyelvl("rear_sw", -11.0, 11.0, 135, 10, 20)    # rear SW corner, chimney
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
