"""Review renders for east_campus_garage (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire east_campus_garage
    blender -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release east_campus_garage
Appends GESLING_STADIUM from blender/gesling_stadium.blend (in memory only) so the shared edge can be judged.
Plan coordinates (u, v) are frame G (NOTES.md). Eye-level headings are WORLD headings (0 = north, 90 = east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93); CG, SG = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/east_campus_garage/ref.json"))["dem"]
def W(u, v): return (OX + u * CG - v * SG, OY + u * SG + v * CG)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
WITH_STADIUM = "--solo" not in which
which = [w for w in which if w != "--solo"]
if WITH_STADIUM:
    with bpy.data.libraries.load(ROOT + "/blender/gesling_stadium.blend", link=False) as (src, dst):
        dst.collections = ["GESLING_STADIUM"]
    for c in dst.collections:
        scene.collection.children.link(c)
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
V = {}
cx, cy = W(50, 14)                   # garage centre
V["top"] = ((cx, cy - 0.01, 300), (cx, cy, 20), 35, (1600, 800))
for k in range(8):
    h = k * 45
    ex, ey = cx + 140 * math.sin(math.radians(h + 180)), cy + 140 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 95), (cx, cy, 22), 35, (1400, 860))
def eye(name, x, y, hdg, pitch, lens, dz=1.6, z=None, size=(1280, 720)):
    ze = (gz(x, y) if z is None else z) + dz
    dx, dy = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    c = math.cos(math.radians(pitch))
    V[name] = ((x, y, ze), (x + 30 * dx * c, y + 30 * dy * c, ze + 30 * math.sin(math.radians(pitch))), lens, size)
H_N = math.degrees(math.atan2(-SG, CG)) % 360       # world heading of +v (NNE)
H_U = (H_N + 90) % 360                              # world heading of +u (ESE)
# Forbes (north) side, from the far sidewalk (v ~ 50)
eye("e_forbes_mid", *W(50, 52), (H_N + 180) % 360, 6, 20)
eye("e_forbes_w", *W(-25, 50), (H_N + 180 + 25) % 360, 6, 20)
eye("e_forbes_e", *W(125, 48), (H_N + 180 - 25) % 360, 6, 20)
eye("e_forbes_close", *W(20, 40), (H_N + 180 + 35) % 360, 10, 22)
eye("e_ne_corner", *W(155, 42), (H_N + 180 + 50) % 360, 8, 18)
eye("e_west_drive", *W(-55, 20), (H_U - 15) % 360, 8, 18)
eye("e_west_sw", *W(-58, -12), (H_U + 30) % 360, 8, 18)
eye("e_sw_lawn", *W(-25, -25), H_N, 12, 18)
eye("e_se_trees", *W(126, -25), H_N, 12, 18)
eye("e_east_beeler", *W(160, 10), (H_U + 180) % 360, 8, 18)
# roof deck and the shared edge with the stands
eye("e_deck_w", *W(-30, 10), H_U, -4, 18, z=27.55)
eye("e_deck_ramp", *W(40, 8), H_U, -6, 18, z=27.6)
eye("e_ramp_up", *W(60, 7), H_U, 3, 18, z=24.8)
eye("e_ramp_down", *W(97, 7), (H_U + 180) % 360, -3, 18, z=27.3)
eye("e_deck_stands", *W(30, 12), (H_N + 180) % 360, -8, 18, z=27.4)
eye("e_field_garage", *W(50, -45), H_N, 12, 18, z=15.2)
eye("e_tower_w_field", *W(-6, -20), H_N, 18, 22)
eye("e_tower_e_field", *W(106, -20), H_N, 18, 22)
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
