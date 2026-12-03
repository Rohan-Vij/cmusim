"""Review renders for hamerschlag_house (read-only: never saves the .blend). Adapted from the Welch House review.

    node scripts/render-lock.mjs acquire hamerschlag_house
    blender -b blender/hamerschlag_house.blend --python blender/reference/hamerschlag_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release hamerschlag_house
Plan coordinates (u, v) are grid G (+29.4 deg, NOTES.md): u across the wings (ENE), v along them (NNW).
Eye-level headings are in grid G (0 = +v NNW, 90 = +u ENE). Oblique names give the world heading the camera looks toward.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/hamerschlag_house/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def G(x, y): return (x * C + y * S, -x * S + y * C)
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
if "--eevee" in which:
    # daylight as in render_view.py --engine EEVEE (temporary; the .blend is never saved)
    which = [w for w in which if w != "--eevee"]
    world = bpy.data.worlds.new("RV_World"); world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1.0); bg.inputs["Strength"].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("RV_Sun", bpy.data.lights.new("RV_Sun", "SUN"))
    sun.data.energy = 3.2; sun.data.angle = 0.03; sun.rotation_euler = (math.radians(50), 0, math.radians(215))
    scene.collection.objects.link(sun)
    scene.view_settings.view_transform = "AgX"; scene.view_settings.exposure = -0.9
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
else:
    sh.use_world_space_lighting = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 285.5, -631.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 120), (cx, cy, 30), 35, (1200, 900))
for k in range(8):
    h = k * 45
    ex, ey = cx + 75 * math.sin(math.radians(h + 180)), cy + 75 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 33), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
ua, va = G(516.7, -405.8); ub, vb = G(523.7, -410.4)
eyelvl("panoA", ua, va, 120 + 29.4, 12, 18)      # Street View pano A (world heading 120; G heading = world + 29.4)
eyelvl("panoB", ub, vb, 20 + 29.4, 12, 18)       # Street View pano B (world heading 20)
eyelvl("w_face", 255.0, -631.0, 90, 14, 16)       # whole W face (sawtooth)
eyelvl("w_close", 258.0, -616.0, 150, 10, 20)     # NW corner close: column storey, deck, rail
eyelvl("n_deck", 285.5, -603.5, 180, 12, 16)      # from the gap to McGill: deck, link front, wing N ends
eyelvl("ne", 314.0, -603.0, 225, 12, 18)          # NE corner
eyelvl("e_face", 317.0, -628.0, 270, 14, 16)      # E face
eyelvl("court", 285.5, -646.0, 0, 18, 16)         # courtyard S of the link
eyelvl("s_end", 285.0, -666.0, 0, 16, 16)         # S ends
eyelvl("sw", 256.0, -662.0, 45, 14, 18)
eyelvl("se", 314.0, -662.0, 315, 14, 18)
eyelvl("deck", 285.5, -612.0, 180, 8, 16, dz=4.4 + 1.6)   # on the deck, looking at the link front
eyelvl("col_w", 262.5, -628.0, 160, 6, 18)        # under the W wing's slab edge, looking S along the column storey
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
