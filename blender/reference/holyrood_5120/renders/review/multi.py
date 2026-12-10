"""Review renders for holyrood_5120 (read-only: never saves the .blend). Adapted from the Spirit House review.

    node scripts/render-lock.mjs acquire holyrood_5120
    blender -b blender/holyrood_5120.blend --python blender/reference/holyrood_5120/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release holyrood_5120
Grid G (NOTES.md): origin (562, 40), TH -13.2; +u ESE, +v NNE (Holyrood Rd). Eye-level headings are in grid G
(0 = +v toward Holyrood Rd, 90 = +u ESE). Oblique names give the world heading the camera looks toward.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = [a for a in argv[1:] if not a.startswith("--")]
EEVEE = "--eevee" in argv
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY = 562.0, 40.0
TH = math.radians(-13.2); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/holyrood_5120/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in [o for o in bpy.data.collections["REF"].all_objects if o is not None]:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
if EEVEE:
    world = bpy.data.worlds.new("RV_World"); world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1.0); bg.inputs["Strength"].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("RV_Sun", bpy.data.lights.new("RV_Sun", "SUN"))
    sun.data.energy = 3.2; sun.data.angle = 0.03
    sun.rotation_euler = (math.radians(50), 0, math.radians(215)); scene.collection.objects.link(sun)
    scene.view_settings.view_transform = "AgX"; scene.view_settings.exposure = -0.9
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
else:
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(0.5, -0.5)
V = {}
V["top"] = ((cx, cy + 0.01, 125), (cx, cy, 40), 35, (1400, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 52 + 40), (cx, cy, 50), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720)):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("n", -7.9, 26.0, 180, 10, 16)
eyelvl("nw", -30.0, 16.0, 125, 10, 16)
eyelvl("w", -38.0, -2.5, 90, 8, 16)
eyelvl("sw", -30.0, -28.0, 45, 8, 16)
eyelvl("s", -6.0, -34.0, 0, 6, 16)
eyelvl("se", 24.0, -24.0, 315, 6, 16)
eyelvl("e", 38.0, -1.0, 270, 6, 16)
eyelvl("ne", 30.0, 22.0, 225, 8, 16)
eyelvl("garage", 18.5, 16.0, 190, 6, 18)
eyelvl("terrace", 13.0, -4.0, 270, 12, 14)
eyelvl("portico", -8.35, 13.5, 180, 10, 18)
eyelvl("cons", -7.75, -24.0, 0, 8, 18)
eyelvl("pav", 9.0, -12.0, 60, 10, 16)
# close-ups from above
x, y = W(-8.0, 4.0); ex, ey = W(-8.0, 18.0); V["roof_n"] = ((ex, ey, 64.0), (x, y, 56.0), 28, (1280, 800))
x, y = W(-8.0, -6.0); ex, ey = W(-8.0, -22.0); V["roof_s"] = ((ex, ey, 64.0), (x, y, 55.0), 28, (1280, 800))
x, y = W(-6.0, -1.9); ex, ey = W(6.0, 8.0); V["deck"] = ((ex, ey, 66.0), (x, y, 58.0), 30, (1280, 800))
x, y = W(13.0, 13.6); ex, ey = W(22.0, 22.0); V["carport"] = ((ex, ey, 52.5), (x, y, 47.5), 30, (1200, 800))
x, y = W(16.0, 0.0); ex, ey = W(30.0, 18.0); V["wing_ne"] = ((ex, ey, 60.0), (x, y, 50.0), 26, (1280, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}{'_ev' if EEVEE else ''}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
