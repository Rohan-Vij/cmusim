"""Facade-pass renders for roselawn_houses_11 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire roselawn_houses_11
    blender -b blender/roselawn_houses_11.blend --python blender/reference/roselawn_houses_11/renders/review/views.py -- <outdir> [WORKBENCH|EEVEE] [view ...]
    node scripts/render-lock.mjs release roselawn_houses_11
sv*: Street View Jul 2007 pano "6 Roselawn Terrace" (40.442063, -79.938224) = local (617.30, -326.11) = grid (386.38,
-581.48); compass heading / pitch / horizontal fov as in the pano URL, eye 1.6 m over the DEM.
Other views: (u, v) grid G, heading = compass heading.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ENGINE = argv[1] if len(argv) > 1 else "WORKBENCH"
which = argv[2:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_11/ref.json"))["dem"]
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
if ENGINE == "WORKBENCH":
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
else:
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
    world = bpy.data.worlds.new("RV_World"); world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1.0); bg.inputs["Strength"].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("RV_Sun", bpy.data.lights.new("RV_Sun", "SUN"))
    sun.data.energy = 3.2; sun.data.angle = 0.03
    sun.rotation_euler = (math.radians(50), 0, math.radians(215)); scene.collection.objects.link(sun)
    scene.view_settings.exposure = -0.9
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"

PANO = (617.30, -326.11)
V = {}
def sv(name, hdg, pitch, fov, xy=PANO, dz=1.6, size=(1536, 640)):
    x, y = xy
    z = gz(x, y) + dz
    dx, dy = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    t = (x + dx * 10 * math.cos(math.radians(pitch)), y + dy * 10 * math.cos(math.radians(pitch)),
         z + 10 * math.sin(math.radians(pitch)))
    lens = 18.0 / math.tan(math.radians(fov) / 2)
    V[name] = ((x, y, z), t, lens, size)
def hf(vf, aspect=1536 / 640):
    """Google's pano-URL fov is vertical in the 1536 x 640 viewer; horizontal fov for the camera"""
    return math.degrees(2 * math.atan(math.tan(math.radians(vf) / 2) * aspect))
sv("sv62", 62, 8, hf(90))      # whole W front (pano heading 62)
sv("sv40", 40, 10, hf(50))     # N porch
sv("sv58", 58, 5, hf(35))      # porch gap
sv("sv82", 82, 10, hf(50))     # S porch + gable
def gv(name, u, v, tu, tv, pitch, fov, dz=1.6):
    """eye at grid (u, v), looking at grid (tu, tv)"""
    x, y = W(u, v); tx, ty = W(tu, tv)
    sv(name, math.degrees(math.atan2(tx - x, ty - y)), pitch, fov, xy=(x, y), dz=dz, size=(1280, 800))
gv("n_end", 401.6, -552.0, 401.6, -566.8, 10, 70)      # N end square on: breast, windows
gv("e_back", 418.0, -579.1, 406.2, -579.1, 8, 85)      # E back square on (assumed)
gv("se", 414.0, -600.0, 401.6, -585.0, 8, 75)         # SE corner: S end + back
gv("nw", 386.0, -560.0, 397.0, -572.0, 6, 75)         # NW: N end + front, N porch steps
gv("roof_w", 380.0, -579.1, 401.0, -579.1, -15, 60, dz=13.0)   # raised over the street: skirt, gable, stacks
for n, (eye, tgt, lens, (w, h)) in V.items():
    if which and n not in which:
        continue
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", n)
