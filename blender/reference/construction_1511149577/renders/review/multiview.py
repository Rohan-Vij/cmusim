# review renders: one Blender load, many cameras; never saves
import bpy, math, sys, json, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
outdir = argv[0]; which = argv[1] if len(argv) > 1 else "all"
ref = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/construction_1511149577/ref.json"))
D = ref["dem"]
def g(x, y):
    i = int(round((x - D["x0"]) / D["cell"])); j = int(round((y - D["y0"]) / D["cell"]))
    i = min(max(i, 0), D["nx"] - 1); j = min(max(j, 0), D["ny"] - 1)
    return D["z"][j * D["nx"] + i]
V = mathutils.Vector
sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("RVCAM", bpy.data.cameras.new("RVCAM")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 3000
def setup(engine):
    if engine == "W":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
    else:
        if not bpy.data.objects.get("RV_Sun"):
            world = bpy.data.worlds.new("RV_World"); world.use_nodes = True
            bg = world.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1); bg.inputs["Strength"].default_value = 0.6
            sc.world = world
            sun = bpy.data.objects.new("RV_Sun", bpy.data.lights.new("RV_Sun", "SUN")); sun.data.energy = 3.2; sun.data.angle = 0.03
            sun.rotation_euler = (math.radians(50), 0, math.radians(215)); sc.collection.objects.link(sun)
            sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = -0.9
        sc.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
def shot(name, eye, tgt, lens=24, eng="W", size=(1280, 720)):
    if which != "all" and not name.startswith(which): return
    setup(eng)
    cam.location = V(eye); cam.rotation_euler = (V(tgt) - V(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100
    sc.render.filepath = f"{outdir}/{name}.png"; sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True); print("rendered", name, flush=True)
C = (-192.0, -114.0, 14.0)
shot("top", (C[0], C[1] - 0.01, 330), (C[0], C[1], 0), lens=50, size=(1000, 1000))
for h in range(0, 360, 45):
    d, t = 230, math.radians(40)
    ex = C[0] - math.sin(math.radians(h)) * d * math.cos(t); ey = C[1] - math.cos(math.radians(h)) * d * math.cos(t)
    shot(f"obl{h:03d}", (ex, ey, C[2] + d * math.sin(t)), C, lens=35)
eye = lambda x, y: (x, y, g(x, y) + 1.6)
shot("m_r06_bridge", (-110, -61, 1.9 + 1.6), (-200, -84, 16), lens=26, eng="E")
shot("m_r05_hollow", (-62, -178, 14), (-158, -128, 12), lens=30, eng="E")
shot("m_corner_aerial", (-310, -10, 95), (-185, -118, 12), lens=30, eng="E")
shot("m_r03_plaza", eye(-266, -78), (-205, -108, 13), lens=24, eng="E")
shot("e_entrance", eye(-252, -80), (-236, -92, 5), lens=24)
shot("e_forbes_mid", eye(-205, -64), (-208, -85, 7), lens=24)
shot("e_plaza_s", eye(-250, -125), (-228, -112, 6), lens=24)
shot("e_hollow", eye(-140, -135), (-158, -118, -4), lens=24)
shot("e_dock", eye(-140, -108), (-152, -112, -11), lens=24)
shot("e_museum_drive", eye(-200, -165), (-190, -140, 4), lens=24)
shot("e_ne_bridge_end", eye(-150, -62), (-165, -85, 10), lens=24)
