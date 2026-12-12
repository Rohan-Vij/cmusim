"""Review renders for schenley_place (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire schenley_place
    blender -b blender/schenley_place.blend --python blender/reference/schenley_place/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release schenley_place
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/schenley_place/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-305, 655)
V = {}
V["top"] = ((cx, cy - 0.01, 170), (cx, cy, 0), 35, (1200, 1200))
for k in range(8):
    h = k * 45   # camera heading (looking toward h)
    ex, ey = cx + 110 * math.sin(math.radians(h + 180)), cy + 110 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 90), (cx, cy, 28), 30, (1200, 1000))
def eye(name, u, v, tu, tv, tz, lens, size=(1280, 900)):
    x, y = W(u, v); tx, ty = W(tu, tv)
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("sv_bayard", -305, 697, -305, 670, 27, 16)
eye("sv_bayard_w", -340, 692, -305, 672, 24, 18)
eye("sv_bayard_e", -268, 692, -305, 672, 24, 18)
eye("entrance", -305.15, 688, -305.15, 677, 18.2, 22)
eye("entrance_obl", -298, 684, -306, 677, 18.0, 22)
eye("ruskin_n", -338, 690, -326, 660, 26, 16)
eye("ruskin", -342, 655, -326, 652, 28, 16)
eye("garage", -334, 640, -325.8, 637.5, 15.5, 22)
eye("ruskin_s", -336, 622, -326, 645, 24, 16)
eye("ne_church", -270, 672, -284, 655, 28, 16)
eye("se_isb", -300, 620, -305, 631, 28, 16)
def air(name, eu, ev, ez, tu, tv, tz, lens=28):
    e = W(eu, ev); t = W(tu, tv); V[name] = ((e[0], e[1], ez), (t[0], t[1], tz), lens, (1280, 900))
air("air_nw", -300, 725, 60, -305, 665, 30)
air("air_sw", -370, 650, 65, -310, 652, 32)
air("air_roof", -360, 700, 85, -305, 648, 45)
air("air_ne", -240, 690, 70, -300, 655, 32)
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a,2) for a in e])
