"""Facade-pass renders for roselawn_houses_28 (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire roselawn_houses_28
    blender -b blender/roselawn_houses_28.blend --python blender/reference/roselawn_houses_28/renders/review/views.py -- <outdir> [WORKBENCH|EEVEE] [view ...]
    node scripts/render-lock.mjs release roselawn_houses_28
sv*: Street View pano "12 Roselawn Terrace" (40.4419085, -79.93811; 2019 imagery) = local (626.97, -343.26) = grid
(386.68, -601.17); compass heading / pitch as in the pano URL (pitch = t - 90), eye 1.6 m over the DEM. The URL
`y` fov is the viewer's vertical fov in a 1536 x 695 window; hf() converts it to the camera's horizontal fov.
Other views: (u, v) grid G, heading = compass heading.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ENGINE = argv[1] if len(argv) > 1 else "WORKBENCH"
which = argv[2:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_28/ref.json"))["dem"]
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

PANO = (626.97, -343.26)
V = {}
def sv(name, hdg, pitch, fov, xy=PANO, dz=1.6, size=(1536, 695)):
    x, y = xy
    z = gz(x, y) + dz
    dx, dy = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    t = (x + dx * 10 * math.cos(math.radians(pitch)), y + dy * 10 * math.cos(math.radians(pitch)),
         z + 10 * math.sin(math.radians(pitch)))
    lens = 18.0 / math.tan(math.radians(fov) / 2)
    V[name] = ((x, y, z), t, lens, size)
def hf(vf, aspect=1536 / 695):
    return math.degrees(2 * math.atan(math.tan(math.radians(vf) / 2) * aspect))
sv("sv245", 245, 5, hf(90))     # N porch square on, the bank flight
sv("sv242", 242, 14, hf(35))    # N porch: doors, panels, the framed upper pair
sv("sv236", 236, 22, hf(25))    # upper floor + raised eave segment
sv("sv272", 272, 5, hf(45))     # N half of the N porch, 10 Roselawn beyond
sv("sv212", 212, 8, hf(70))     # porch gap / S porch (tree in reality)
def gv(name, u, v, tu, tv, pitch, fov, dz=1.6):
    """eye at grid (u, v), looking at grid (tu, tv)"""
    x, y = W(u, v); tx, ty = W(tu, tv)
    sv(name, math.degrees(math.atan2(tx - x, ty - y)), pitch, fov, xy=(x, y), dz=dz, size=(1280, 800))
gv("front", 392.0, -606.4, 375.8, -606.4, 8, 80)       # whole E front square on
gv("se", 388.0, -626.0, 371.0, -612.0, 8, 75)          # SE: S porch, S end
gv("w_back", 360.5, -606.4, 366.45, -606.4, 14, 100)   # W back from the walk by Margaret Morrison Apts
gv("ne", 384.0, -590.5, 371.0, -600.0, 6, 80)          # NE: N end in the gap, N porch
gv("roof_e", 395.0, -606.4, 371.0, -606.4, -18, 60, dz=13.0)   # raised over the street: gables, rise, stacks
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
