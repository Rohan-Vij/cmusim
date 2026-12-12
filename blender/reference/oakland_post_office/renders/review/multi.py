"""Review renders for oakland_post_office (read-only: never saves the .blend). Adapted from the beeler_5126 review.

    node scripts/render-lock.mjs acquire oakland_post_office
    blender -b blender/oakland_post_office.blend --python blender/reference/oakland_post_office/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release oakland_post_office
Plan coordinates (u, v) are grid G (+53.4 deg about the world origin, NOTES.md). Eye-level headings are in grid G
(0 = +v NW toward Joncaire, 90 = +u NE toward Yarrow Way).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(53.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/oakland_post_office/ref.json"))["dem"]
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
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-791.0, 163.0)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 0), 30, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 45), (cx, cy, -4), 30, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("front", -830.0, 164.0, 90, 8, 20)        # across S Bouquet St, head-on
eyelvl("front_se", -824.0, 140.0, 45, 8, 22)     # Bouquet x Bates corner: SE end, canopy, flagpole
eyelvl("front_nw", -824.0, 190.0, 125, 6, 22)    # up Bouquet from the NW
eyelvl("entrance", -818.5, 155.0, 90, 4, 18)     # sidewalk in front of the public door
eyelvl("nw_doors", -818.5, 175.0, 90, 4, 18)     # sidewalk at the blue doors (NW end)
eyelvl("dock", -799.0, 134.0, 0, 6, 18)          # truck lot, looking at the dock under the canopy
eyelvl("dock_close", -797.0, 145.0, 0, 8, 16)    # under the canopy edge
eyelvl("lot_ne", -786.0, 138.0, 315, 6, 18)      # NE end of the lot: canopy NE edge, post 5, door 3
eyelvl("tip", -757.0, 184.6, 233, 14, 20)        # Joncaire St, garage door at the tip
eyelvl("ne_side", -764.0, 152.0, 300, 18, 18)    # Yarrow Way: NE face
eyelvl("nw_side", -786.0, 194.0, 180, 16, 18)    # lot behind the Joncaire row: NW face
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
