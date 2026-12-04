"""Review renders for bellefield_boiler_plant (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire bellefield_boiler_plant
    blender -b blender/bellefield_boiler_plant.blend --python blender/reference/bellefield_boiler_plant/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release bellefield_boiler_plant
Plan (u, v) is frame P (TH 68.95 deg, NOTES.md): u NNE along the hall, v WNW across. Eye-level headings are in
frame P (0 = +v, toward the west wall; 90 = +u, toward the north block).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(68.95); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/bellefield_boiler_plant/ref.json"))["dem"]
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
CU, CV = -400.0, 176.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 170), (cx, cy, -10), 40, (1400, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 120 * math.sin(math.radians(h + 180)), cy + 120 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 0), 32, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e_yard", -398.0, 135.0, 0, 18, 14)        # SV east yard gate, looking WNW
eyelvl("se", -458.0, 144.0, 60, 15, 14)           # S Neville St south end, looking NNW at the SE corner
eyelvl("ne", -361.0, 126.0, 340, 25, 14)          # Boundary St, north block and the stack
eyelvl("s_gable", -475.0, 175.0, 90, 15, 16)      # south gable from the Schenley Drive side
eyelvl("annex", -406.0, 138.0, 0, 8, 18)          # annex, sign and stair close
eyelvl("e_base", -425.0, 150.0, 20, 6, 18)        # east wall base: lower windows and grade
eyelvl("w_slope", -410.0, 212.0, 180, 10, 14)     # west side from the slope
eyelvl("stack_base", -360.0, 200.0, 225, 30, 14)  # stack base from the north-west
V["stack_top"] = (W(-379.5, 160.0) + (58.0,), W(-379.5, 184.4) + (52.0,), 40, (1280, 720))
V["stack_mouth"] = (W(-379.5, 176.0) + (60.0,), W(-379.5, 184.4) + (54.0,), 50, (1280, 720))
V["breeching"] = (W(-392.0, 200.0) + (2.0,), W(-384.0, 184.0) + (-10.0,), 24, (1280, 720))
V["roof"] = (W(-445.0, 150.0) + (25.0,), W(-405.0, 176.0) + (-2.0,), 20, (1400, 900))
eyelvl("eave_close", -400.0, 150.0, 0, 38, 50)    # round 2: arched corbel table under the east eave
eyelvl("gable_rake", -452.0, 175.0, 90, 22, 35)  # round 2: arched corbels up the south rakes
V["bridge"] = (W(-395.0, 215.0) + (12.0,), W(-376.0, 186.0) + (-3.0,), 22, (1280, 720))   # round 2: pipe bridge
V["mon_end"] = (W(-372.0, 196.0) + (14.0,), W(-380.0, 175.0) + (1.0,), 22, (1280, 720))   # round 2: monitor end / fans
V["eave_close2"] = (W(-430.0, 140.0) + (-10.0,), W(-420.0, 164.6) + (-2.8,), 70, (1280, 720))
V["gable_rake2"] = (W(-470.0, 168.0) + (-8.0,), W(-435.6, 174.85) + (-0.5,), 55, (1280, 720))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
