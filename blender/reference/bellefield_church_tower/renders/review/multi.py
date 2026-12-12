"""Review renders for bellefield_church_tower (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire bellefield_church_tower
    blender -b blender/bellefield_church_tower.blend --python blender/reference/bellefield_church_tower/renders/review/multi.py -- <outdir> [--cull] [--bt] [view ...]
    node scripts/render-lock.mjs release bellefield_church_tower
--cull renders with backface culling (what a single-sided glTF material shows); --bt imports bellefield_towers.glb.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(20.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -539.40, 203.00
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/bellefield_church_tower/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
if "--bt" in flags:
    bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/bellefield_towers.glb")
    for o in bpy.data.objects:
        if o.name.startswith(("COLLIDER_", "SHADOW_")) and "BELLEFIELD_TOWERS" in o.name: o.hide_render = True
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sh.show_backface_culling = "--cull" in flags
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(0.0, -0.4)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 0), 50, (1200, 1200))
for k in range(8):
    h = k * 45
    ex, ey = cx + 40 * math.sin(math.radians(h + 180)), cy + 40 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 52), (cx, cy, 26), 30, (1000, 1200))
def eye(name, x, y, tx, ty, tz, lens, size=(1280, 900)):
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("sv_sw_corner", -549.1, 187.6, -540.5, 200.5, 24, 18)       # pano bzzuajGf, the SW turret corner
eye("sv_portal", -536.6, 191.0, -538.9, 199.6, 12.5, 18)          # pano rh7RWkwe, straight at the portal
eye("sv_fifth_east", -516.1, 181.4, -539.4, 203, 26, 20)          # pano 31H568cj, Fifth Ave E
eye("sv_bellefield", -556.2, 206.9, -541.5, 202, 24, 18)          # pano 3JJnbQdb, N Bellefield Ave
eye("portal_close", -538.6, 195.2, -538.1, 199.9, 11.6, 24)      # steps, landing, door
eye("steps_side", -532.5, 197.0, -538.0, 199.0, 10.6, 22)        # the flight from the east end
eye("ne_gap", -531.0, 205.0, -538.5, 205.5, 25, 16)               # the NE corner and the Bellefield Towers curve
V["top_gap"] = ((-536.8, 206.5, 70), (-536.8, 206.4, 30), 40, (1000, 1000))
V["crown"] = (W(-8.0, -12.0) + (50.0,), W(-1.0, -1.0) + (43.5,), 35, (1280, 900))
V["belfry_s"] = (W(0.2, -16.0) + (31.0,), W(0.2, -3.4) + (31.0,), 45, (1000, 1200))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
